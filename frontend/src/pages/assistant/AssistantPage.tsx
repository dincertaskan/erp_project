import { RobotOutlined, SendOutlined, WarningOutlined } from '@ant-design/icons';
import { FieldLabel } from '@/components/FieldLabel';
import { Alert, Button, Card, Col, Input, Row, Space, Statistic, Table, Tag, Typography } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { useEffect, useState } from 'react';
import {
  confirmAssistantQuery,
  fetchAssistantSampleQueries,
  sendAssistantQuery,
  validateAssistantSuite,
  type AssistantQueryResponse,
  type AssistantValidationReport,
} from '@/api/assistant';
import { ApiError } from '@/api/client';
import { useAuth } from '@/auth/useAuth';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatCurrency, formatDate, formatDateTime, formatNumber } from '@/utils/format';
import {
  assistantStatusLabels,
  assistantToolLabels,
  movementTypeLabels,
  stockStatusLabels,
  type StockMovementType,
  type StockStatus,
} from '@/utils/labels';

function extractScalarMetrics(data: Record<string, unknown>): Array<[string, string | number]> {
  return Object.entries(data)
    .filter(([, v]) => typeof v === 'string' || typeof v === 'number')
    .map(([k, v]) => [k, v as string | number]);
}

function extractFirstRowArray(data: Record<string, unknown>): Array<Record<string, unknown>> | null {
  for (const val of Object.values(data)) {
    if (Array.isArray(val) && val.length > 0 && typeof val[0] === 'object' && val[0] !== null) {
      return val as Array<Record<string, unknown>>;
    }
  }
  return null;
}

const TR_ASSISTANT_LABELS: Record<string, string> = {
  total: 'Toplam Kayıt',
  confirmed_by: 'Onaylayan Kullanıcı',
  role: 'Rol',
  action: 'Aksiyon',
  create_purchase_draft: 'Sipariş Taslağı Oluştur',
  record_stock_movement: 'Stok Hareketi Kaydet',
  generate_forecasts: 'Tahmin Üret',
  date_from: 'Başlangıç Tarihi',
  date_to: 'Bitiş Tarihi',
  group_by: 'Gruplama',
  period: 'Dönem',
  label: 'Etiket',
  order_count: 'Sipariş Adedi',
  revenue: 'Ciro / Gelir',
  cost: 'Maliyet',
  profit: 'Kâr',
  active_products: 'Aktif Ürün',
  critical_count: 'Kritik Stok Adedi',
  today_movements: 'Bugünkü Hareket',
  day: 'Gün',
  week: 'Hafta',
  month: 'Ay',
  page: 'Sayfa',
  page_size: 'Sayfa Boyutu',
  id: 'ID',
  sku: 'Stok Kodu',
  name: 'Ürün Adı',
  description: 'Açıklama',
  category: 'Kategori',
  category_id: 'Kategori ID',
  category_name: 'Kategori Adı',
  product_id: 'Ürün ID',
  product_name: 'Ürün Adı',
  stock: 'Stok',
  current_stock: 'Mevcut Stok',
  critical_threshold: 'Kritik eşik',
  lead_time_days: 'Tedarik Sıresi (Gün)',
  sale_price: 'Satış Fiyatı',
  unit_price: 'Birim Fiyat',
  cost_price: 'Maliyet Fiyatı',
  forecast_week: 'Tahmin Haftası',
  week_start: 'Hafta Başlangıcı',
  horizon: 'Ufuk (Hafta)',
  model_name: 'Model Adı',
  predicted_quantity: 'Tahmini Miktar',
  forecast_qty: 'Tahmin Miktarı',
  quantity: 'Miktar',
  total_amount: 'Toplam Tutar',
  order_code: 'Sipariş Kodu',
  status: 'Durum',
  source: 'Kaynak',
  created_at: 'Oluşturulma Tarihi',
  updated_at: 'Güncellenme Tarihi',
};

function formatAssistantLabel(rawKey: string): string {
  const normalized = rawKey.trim().toLowerCase();
  if (TR_ASSISTANT_LABELS[normalized]) {
    return TR_ASSISTANT_LABELS[normalized];
  }
  return rawKey
    .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
    .replace(/[_-]+/g, ' ')
    .trim()
    .replace(/\b\w/g, (ch) => ch.toLocaleUpperCase('tr-TR'));
}

function formatAssistantValue(val: unknown): unknown {
  if (typeof val === 'string') {
    const k = val.trim().toLowerCase();
    if (TR_ASSISTANT_LABELS[k]) return TR_ASSISTANT_LABELS[k];
  }
  return val;
}

// Tutar alanları API'den ondalık metin olarak gelir; para birimiyle gösterilir.
const MONEY_KEYS = new Set([
  'revenue',
  'cost',
  'gross_profit',
  'profit',
  'sale_price',
  'cost_price',
  'unit_price',
  'total_amount',
  'stock_value',
]);
// Tabloda yer kaplayan ama soruyu yanıtlamayan alanlar gösterilmez. Ürünün kritik eşiği tek sütunda
// (critical_threshold) gösterilir; aynı eşiğin kaynağı olan min_stock ve reorder_point ayrıca gösterilmez.
const HIDDEN_COLUMNS = new Set([
  'id',
  'description',
  'image_url',
  'is_active',
  'created_at',
  'updated_at',
  'min_stock',
  'reorder_point',
]);
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const DATETIME_RE = /^\d{4}-\d{2}-\d{2}T/;

function isIdKey(key: string): boolean {
  return key === 'id' || key.endsWith('_id') || key === 'page' || key === 'page_size';
}

/** Yanıttaki bir değeri Türkçe biçimde metne çevirir: iç içe kayıtlar adıyla, sayılar ve tutarlar tr-TR. */
function formatAssistantCell(key: string, val: unknown): string {
  if (val === null || val === undefined || val === '') return '-';
  if (Array.isArray(val)) return val.map((v) => formatAssistantCell(key, v)).join(', ') || '-';
  if (typeof val === 'object') {
    const obj = val as Record<string, unknown>;
    const name = obj.name ?? obj.full_name ?? obj.label ?? obj.code;
    if (typeof name === 'string') return typeof obj.sku === 'string' ? `${name} (${obj.sku})` : name;
    return Object.entries(obj)
      .map(([k, v]) => `${formatAssistantLabel(k)}: ${formatAssistantCell(k, v)}`)
      .join(', ');
  }
  if (typeof val === 'boolean') return val ? 'Evet' : 'Hayır';
  if (MONEY_KEYS.has(key) && (typeof val === 'number' || typeof val === 'string')) return formatCurrency(val);
  if (typeof val === 'number') return isIdKey(key) ? String(val) : formatNumber(val);
  const text = String(val);
  if (key === 'stock_status' && text in stockStatusLabels) return stockStatusLabels[text as StockStatus];
  if (key === 'movement_type' && text in movementTypeLabels) return movementTypeLabels[text as StockMovementType];
  if (assistantToolLabels[text]) return assistantToolLabels[text];
  if (DATE_RE.test(text)) return formatDate(text);
  if (DATETIME_RE.test(text)) return formatDateTime(text);
  return String(formatAssistantValue(text));
}

function buildDynamicColumns(rows: Array<Record<string, unknown>>): ColumnsType<Record<string, unknown>> {
  const allKeys = Array.from(new Set(rows.flatMap((r) => Object.keys(r))));
  const visible = allKeys.filter((key) => !HIDDEN_COLUMNS.has(key));
  const keys = (visible.length > 0 ? visible : allKeys).slice(0, 8);
  return keys.map((key) => ({
    title: formatAssistantLabel(key),
    dataIndex: key,
    key,
    render: (val: unknown) => formatAssistantCell(key, val),
  }));
}

export function AssistantPage() {
  usePageTitle('ERP Asistanı');
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [query, setQuery] = useState('');
  const [lastQuery, setLastQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [validating, setValidating] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<AssistantQueryResponse | null>(null);
  const [validationReport, setValidationReport] = useState<AssistantValidationReport | null>(null);
  // Hazır sorular sunucudan gelir: yalnızca rolün yetkili olduğu araçlara giden sorular gösterilir.
  const [sampleQueries, setSampleQueries] = useState<string[]>([]);

  useEffect(() => {
    let active = true;
    fetchAssistantSampleQueries()
      .then((items) => {
        if (active) setSampleQueries(items);
      })
      .catch(() => {
        // Hazır sorular yüklenemezse kullanıcı sorusunu yine yazabilir.
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleRunValidation() {
    setValidating(true);
    setErrorMsg(null);
    try {
      const report = await validateAssistantSuite();
      setValidationReport(report);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg('30 soruluk doğrulama testi sırasında hata oluştu.');
      }
    } finally {
      setValidating(false);
    }
  }

  async function handleAsk(promptText?: string) {
    const trimmed = (promptText ?? query).trim();
    if (!trimmed) return;

    setLoading(true);
    setErrorMsg(null);
    setLastQuery(trimmed);

    try {
      const res = await sendAssistantQuery(trimmed);
      setResult(res);
    } catch (err) {
      setResult(null);
      if (err instanceof ApiError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg('Asistan sorgusu sırasında beklenmeyen bir hata oluştu.');
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirm() {
    if (!result) return;
    setConfirming(true);
    setErrorMsg(null);
    try {
      const confirmed = await confirmAssistantQuery(result.tool, lastQuery || query || result.tool);
      setResult(confirmed);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMsg(err.message);
      } else {
        setErrorMsg('Onay işlemi sırasında hata oluştu.');
      }
    } finally {
      setConfirming(false);
    }
  }

  const dataObj = result?.data ?? null;
  const metrics = dataObj ? extractScalarMetrics(dataObj) : [];
  const tableRows = dataObj ? extractFirstRowArray(dataObj) : null;
  const tableColumns = tableRows ? buildDynamicColumns(tableRows) : [];

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Card>
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          <Space align="center">
            <RobotOutlined style={{ fontSize: 22 }} />
            <Typography.Title level={4} style={{ margin: 0 }}>
              Doğal Dil ERP Asistanı
            </Typography.Title>
            <Tag color="blue">Salt Okunur Sorgu + Onay Koruması</Tag>
            {isAdmin && (
              <Button type="default" size="small" loading={validating} onClick={() => void handleRunValidation()}>
                Sistem Doğrulama
              </Button>
            )}
          </Space>

          <Typography.Text type="secondary">
            Stok özeti, kritik stoklar, hareketler, tahminler ve satış raporları hakkında doğal Türkçe soru
            sorabilirsiniz. Veri değiştiren işlemler doğrudan çalıştırılmaz ve onay ister.
          </Typography.Text>

          <FieldLabel label="Asistana sorunuz" layout="stacked">
            <Space.Compact style={{ width: '100%' }}>
              <Input
                placeholder="Örn: Kritik stoktaki ürünleri listele"
                aria-label="Asistana sorunuz"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onPressEnter={() => void handleAsk()}
                disabled={loading || confirming}
              />
              <Button
                type="primary"
                icon={<SendOutlined />}
                loading={loading}
                disabled={confirming}
                onClick={() => void handleAsk()}
              >
                Sor
              </Button>
            </Space.Compact>
          </FieldLabel>

          <Space wrap size={[8, 8]} aria-label="Hazır sorular">
            {sampleQueries.map((sample) => (
              <Button
                key={sample}
                size="small"
                onClick={() => {
                  setQuery(sample);
                  void handleAsk(sample);
                }}
                disabled={loading || confirming}
              >
                {sample}
              </Button>
            ))}
          </Space>
        </Space>
      </Card>

      {errorMsg && <Alert type="error" showIcon message={errorMsg} />}

      {result && (
        <Card
          title={
            <Space>
              <span>Yanıt</span>
              <Tag>{assistantToolLabels[result.tool] ?? result.tool}</Tag>
              <Tag color={result.requires_confirmation ? 'gold' : result.status === 'confirmed' ? 'blue' : 'green'}>
                {assistantStatusLabels[result.status] ?? result.status}
              </Tag>
            </Space>
          }
        >
          <Space direction="vertical" size="middle" style={{ width: '100%' }}>
            <Typography.Paragraph style={{ margin: 0 }}>{result.message}</Typography.Paragraph>

            {result.requires_confirmation && (
              <Alert
                type="warning"
                showIcon
                icon={<WarningOutlined />}
                message="Bu aksiyon onay gerektirir"
                description={
                  <Space direction="vertical" size="small">
                    İşlem onaysız çalıştırılmadı. Onaylamak istiyor musunuz?
                    <Button type="primary" size="small" loading={confirming} onClick={() => void handleConfirm()}>
                      İşlemi Onayla
                    </Button>
                  </Space>
                }
              />
            )}

            {metrics.length > 0 && (
              <Row gutter={[16, 16]}>
                {metrics.map(([label, val]) => (
                  <Col xs={12} sm={8} md={6} key={label}>
                    <Card size="small">
                      <Statistic
                        title={formatAssistantLabel(String(label))}
                        value={val}
                        formatter={() => formatAssistantCell(String(label), val)}
                      />
                    </Card>
                  </Col>
                ))}
              </Row>
            )}

            {tableRows && (
              <Table
                size="small"
                rowKey={(_, idx) => String(idx)}
                dataSource={tableRows}
                columns={tableColumns}
                pagination={{ pageSize: 8 }}
              />
            )}
          </Space>
        </Card>
      )}

      {validationReport && (
        <Card
          title={`Asistan Güvenlik ve Niyet Doğrulaması (${validationReport.passed}/${validationReport.total} - %${validationReport.accuracy})`}
          extra={
            <Tag color={validationReport.failed === 0 ? 'green' : 'orange'}>
              {validationReport.failed === 0 ? 'Tam İsabet' : `${validationReport.failed} Hata`}
            </Tag>
          }
        >
          <Space direction="vertical" size="middle" style={{ width: '100%' }}>
            <Row gutter={[16, 16]}>
              <Col xs={12} sm={8}>
                <Card size="small">
                  <Statistic title="Doğruluk Oranı" value={`%${validationReport.accuracy}`} />
                </Card>
              </Col>
              <Col xs={12} sm={8}>
                <Card size="small">
                  <Statistic
                    title="Doğrulanan Senaryo"
                    value={`${validationReport.passed} / ${validationReport.total}`}
                  />
                </Card>
              </Col>
              <Col xs={24} sm={8}>
                <Card size="small">
                  <Statistic title="Değerlendiren" value={validationReport.evaluated_by} />
                </Card>
              </Col>
            </Row>

            <div>
              <Typography.Text strong>Rol ve Onay Kontrolleri</Typography.Text>
              <Space wrap style={{ marginTop: 8, display: 'flex' }}>
                {validationReport.security_checks.map((chk) => (
                  <Tag key={chk.name} color={chk.passed ? 'success' : 'error'}>
                    {chk.name}: {chk.passed ? 'Başarılı' : 'Başarısız'}
                  </Tag>
                ))}
              </Space>
            </div>

            {validationReport.results.some((r) => !r.passed) && (
              <Table
                size="small"
                pagination={false}
                rowKey="index"
                dataSource={validationReport.results.filter((r) => !r.passed)}
                columns={[
                  { title: '#', dataIndex: 'index', key: 'index' },
                  { title: 'Soru', dataIndex: 'query', key: 'query' },
                  {
                    title: 'Beklenen Araç',
                    dataIndex: 'expected_tool',
                    key: 'expected_tool',
                    render: (tool: string) => assistantToolLabels[tool] ?? tool,
                  },
                  {
                    title: 'Gelen Araç',
                    dataIndex: 'actual_tool',
                    key: 'actual_tool',
                    render: (tool: string) => assistantToolLabels[tool] ?? tool,
                  },
                ]}
              />
            )}
          </Space>
        </Card>
      )}
    </Space>
  );
}
