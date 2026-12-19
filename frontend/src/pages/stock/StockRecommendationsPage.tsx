import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  InputNumber,
  Row,
  Select,
  Space,
  Statistic,
  Table,
  Tag,
  theme,
  Typography,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { ApiError } from '@/api/client';
import {
  type AcceptanceMetrics,
  type GenerateResponse,
  recommendationsApi,
  type StockRecommendationItem,
} from '@/api/recommendations';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatDate, formatDecimal, formatNumber } from '@/utils/format';
import { ProductThumb } from '@/components/ProductThumb';
const { Title, Text } = Typography;
const STATUS_MAP: Record<string, { label: string; color: string }> = {
  pending: { label: 'Beklemede', color: 'gold' },
  approved: { label: 'Onaylandı', color: 'green' },
  adjusted: { label: 'Düzeltildi', color: 'blue' },
  rejected: { label: 'Reddedildi', color: 'red' },
};
const SKIP_REASONS: [keyof GenerateResponse, string][] = [
  ['skipped_pending', 'bekleyen önerisi var'],
  ['skipped_open_order', 'açık satın alma siparişi var'],
  ['skipped_recently_rejected', 'önerisi son 7 günde reddedildi'],
];
function generateMessage(result: GenerateResponse): string {
  const { created, skipped } = result;
  const head = created > 0 ? `${formatNumber(created)} yeni öneri oluşturuldu` : 'Yeni öneri oluşturulmadı';
  if (skipped > 0) {
    const reasons = SKIP_REASONS.filter(([key]) => result[key] > 0)
      .map(([key, label]) => `${label}: ${formatNumber(result[key])}`)
      .join(', ');
    return `${head}; ${formatNumber(skipped)} ürün atlandı (${reasons}).`;
  }
  return created > 0 ? `${head}.` : `${head}: stoğu kritik eşiğin altında olan ürün yok.`;
}
export function StockRecommendationsPage() {
  usePageTitle('Stok Önerileri');
  const { token } = theme.useToken();
  const [items, setItems] = useState<StockRecommendationItem[]>([]);
  const [metrics, setMetrics] = useState<AcceptanceMetrics>({
    total_decided: 0,
    approved_count: 0,
    adjusted_count: 0,
    rejected_count: 0,
    accepted_count: 0,
    acceptance_rate: 0,
  });
  const [statusFilter, setStatusFilter] = useState('all');
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [adjustQty, setAdjustQty] = useState<Record<number, number>>({});
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<{ type: 'success' | 'info' | 'warning' | 'error'; text: string } | null>(null);
  // Yalnızca en son başlatılan yüklemenin sonucu yazılır; filtre hızlı değişirse eski yanıt yok sayılır.
  const loadSeq = useRef(0);
  const load = useCallback(async () => {
    const id = ++loadSeq.current;
    setLoading(true);
    try {
      const res = await recommendationsApi.list({ status: statusFilter === 'all' ? undefined : statusFilter });
      if (id !== loadSeq.current) return;
      setItems(res.items ?? []);
      setMetrics(res.metrics);
      setSelectedId((p) => p ?? res.items?.[0]?.id ?? null);
    } catch {
      if (id === loadSeq.current) setMsg({ type: 'error', text: 'Öneriler yüklenemedi.' });
    } finally {
      if (id === loadSeq.current) setLoading(false);
    }
  }, [statusFilter]);
  // Yükleme bir sonraki adımda başlatılır; etki içinde eşzamanlı state güncellemesi yapılmaz.
  useEffect(() => {
    void Promise.resolve().then(load);
  }, [load]);
  const onGenerate = async () => {
    setLoading(true);
    try {
      const res = await recommendationsApi.generate();
      await load();
      setMsg({ type: res.created > 0 ? 'success' : 'info', text: generateMessage(res) });
    } catch (err) {
      setMsg({ type: 'error', text: err instanceof ApiError ? err.message : 'Üretim başarısız.' });
    } finally {
      setLoading(false);
    }
  };
  const onDecide = async (row: StockRecommendationItem, action: 'approve' | 'adjust' | 'reject') => {
    try {
      const res = await recommendationsApi.decide(row.id, {
        action,
        quantity: action === 'adjust' ? (adjustQty[row.id] ?? row.recommended_quantity) : undefined,
      });
      setMetrics(res.metrics);
      setItems((prev) => prev.map((x) => (x.id === row.id ? res.recommendation : x)));
      setMsg({
        type: res.skipped?.length ? 'warning' : 'success',
        text: `Karar kaydedildi (Taslak: ${res.drafts_created}, Atlanan: ${res.skipped?.length ?? 0}).`,
      });
    } catch (err) {
      setMsg({ type: 'error', text: err instanceof ApiError ? err.message : 'Karar kaydedilemedi.' });
      // Öneriye başka bir oturumda karar verilmişse listedeki güncel durum gösterilir.
      if (err instanceof ApiError && err.code === 'RECOMMENDATION_ALREADY_DECIDED') await load();
    }
  };
  const active = useMemo(() => items.find((i) => i.id === selectedId) ?? items[0] ?? null, [items, selectedId]);
  const band = active?.forecast_band ?? [];
  const topFeatures = (active?.top_features ?? []).slice(0, 3);
  const maxVal = Math.max(1, ...band.flatMap((p) => [p.q10, p.q50, p.q90]));
  const cols: ColumnsType<StockRecommendationItem> = [
    {
      title: 'Ürün',
      key: 'p',
      render: (_, r) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <ProductThumb
            product={{ name: r.product_name, image_url: r.image_url, category_name: r.category_name }}
            size={32}
          />
          <div>
            <Text strong>{r.product_name}</Text>
            <div>
              <Text type="secondary">
                {r.product_sku} {r.category_name ? `· ${r.category_name}` : ''}
              </Text>
            </div>
          </div>
        </div>
      ),
    },
    { title: 'Önerilen Miktar', dataIndex: 'recommended_quantity', key: 'q' },
    { title: 'Gerekçe', dataIndex: 'reason', key: 'r' },
    {
      title: 'Durum',
      dataIndex: 'status',
      key: 's',
      render: (s: string) => <Tag color={STATUS_MAP[s]?.color ?? 'default'}>{STATUS_MAP[s]?.label ?? s}</Tag>,
    },
    {
      title: 'Karar',
      key: 'a',
      render: (_, r) =>
        r.status !== 'pending' ? (
          <Text type="secondary">-</Text>
        ) : (
          <Space wrap>
            <Button type="primary" size="small" onClick={() => void onDecide(r, 'approve')}>
              Onayla
            </Button>
            <InputNumber
              size="small"
              min={1}
              value={adjustQty[r.id] ?? r.recommended_quantity}
              onChange={(v) => typeof v === 'number' && setAdjustQty((p) => ({ ...p, [r.id]: v }))}
            />
            <Button size="small" onClick={() => void onDecide(r, 'adjust')}>
              Düzelt
            </Button>
            <Button danger size="small" onClick={() => void onDecide(r, 'reject')}>
              Reddet
            </Button>
          </Space>
        ),
    },
  ];
  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Row justify="space-between" align="middle">
        <Col>
          <Title level={3} style={{ margin: 0 }}>
            Stok Önerileri
          </Title>
        </Col>
        <Col>
          <Space>
            <Select
              aria-label="Durum filtresi"
              value={statusFilter}
              onChange={setStatusFilter}
              options={[
                { value: 'all', label: 'Tümü' },
                { value: 'pending', label: 'Beklemede' },
                { value: 'approved', label: 'Onaylandı' },
                { value: 'adjusted', label: 'Düzeltildi' },
                { value: 'rejected', label: 'Reddedildi' },
              ]}
            />
            <Button type="primary" loading={loading} onClick={() => void onGenerate()}>
              Öneri Üret
            </Button>
          </Space>
        </Col>
      </Row>
      {msg ? <Alert type={msg.type} message={msg.text} showIcon closable onClose={() => setMsg(null)} /> : null}
      <Row gutter={16}>
        <Col span={8}>
          <Card>
            <Statistic title="Kabul Oranı" value={metrics.acceptance_rate} suffix="%" />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Statistic title="Kabul Edilen" value={metrics.accepted_count} />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Statistic title="Reddedilen" value={metrics.rejected_count} />
          </Card>
        </Col>
      </Row>
      <Card title={active ? `Tahmin Bandı · ${active.category_name ?? active.product_name}` : 'Tahmin Bandı'}>
        {band.length === 0 ? (
          <Text type="secondary">Tahmin bandı verisi yok.</Text>
        ) : (
          <div
            role="img"
            aria-label="Tahmin bandı grafiği"
            style={{ display: 'flex', gap: 16, alignItems: 'flex-end', minHeight: 110 }}
          >
            {band.map((pt) => (
              <div key={pt.forecast_week} style={{ flex: 1, textAlign: 'center' }}>
                <div style={{ fontSize: 12 }}>
                  {formatDecimal(pt.q10)} / <strong>{formatDecimal(pt.q50)}</strong> / {formatDecimal(pt.q90)}
                </div>
                <div style={{ display: 'flex', justifyContent: 'center', gap: 4, alignItems: 'flex-end', height: 80 }}>
                  <div
                    style={{
                      width: 10,
                      height: Math.max(6, Math.round((pt.q10 / maxVal) * 75)),
                      background: token.colorTextQuaternary,
                    }}
                  />
                  <div
                    style={{
                      width: 10,
                      height: Math.max(8, Math.round((pt.q50 / maxVal) * 75)),
                      background: token.colorPrimary,
                    }}
                  />
                  <div
                    style={{
                      width: 10,
                      height: Math.max(10, Math.round((pt.q90 / maxVal) * 75)),
                      background: token.colorTextQuaternary,
                    }}
                  />
                </div>
                <Text type="secondary" style={{ fontSize: 11 }}>
                  {formatDate(pt.forecast_week)}
                </Text>
              </div>
            ))}
          </div>
        )}
        {topFeatures.length > 0 ? (
          <div
            data-testid="top-features"
            style={{
              marginTop: 16,
              paddingTop: 12,
              borderTop: `1px solid ${token.colorBorderSecondary}`,
            }}
          >
            <Text strong style={{ display: 'block', marginBottom: 8 }}>
              Tahmin Açıklaması (En Etkili 3 Özellik)
            </Text>
            <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
              {topFeatures.map((feat) => {
                const isUp = feat.direction === 'up';
                const isDown = feat.direction === 'down';
                const badgeColor = isUp ? token.colorSuccess : isDown ? token.colorError : token.colorTextSecondary;
                const dirLabel = isUp ? 'Artırıcı' : isDown ? 'Azaltıcı' : 'Nötr';
                const sign = feat.contribution > 0 ? '+' : '';
                return (
                  <div
                    key={feat.feature}
                    style={{
                      flex: '1 1 180px',
                      padding: '8px 12px',
                      borderRadius: token.borderRadius,
                      border: `1px solid ${token.colorBorderSecondary}`,
                      background: token.colorFillAlter,
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                      <Text strong>{feat.label}</Text>
                      <span style={{ fontSize: 12, fontWeight: 600, color: badgeColor }}>{dirLabel}</span>
                    </div>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      Etki: {sign}
                      {formatDecimal(feat.contribution)}
                    </Text>
                  </div>
                );
              })}
            </div>
          </div>
        ) : null}
      </Card>
      <Card>
        <Table
          rowKey="id"
          loading={loading}
          columns={cols}
          dataSource={items}
          locale={{ emptyText: 'Öneri yok. Yeni öneri için "Öneri Üret" düğmesini kullanın.' }}
          pagination={{ pageSize: 20, showSizeChanger: false }}
          onRow={(rec) => ({ onClick: () => setSelectedId(rec.id) })}
        />
      </Card>
    </Space>
  );
}
