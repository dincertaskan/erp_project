import { DeleteOutlined, QuestionCircleOutlined, SaveOutlined } from '@ant-design/icons';
import { PageContainer } from '@ant-design/pro-components';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  App,
  Button,
  Card,
  Descriptions,
  InputNumber,
  Result,
  Select,
  Space,
  Table,
  Tooltip,
  Typography,
} from 'antd';
import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api, ApiError, errorMessage } from '@/api/client';
import { invalidateStock } from '@/api/stock';
import { MAX_COUNTED_QTY, stockCountKey, type StockCountDetail, type StockCountLine } from '@/api/stockCounts';
import type { Page, Product } from '@/api/types';
import { FullPageSpinner } from '@/auth/guards';
import { StockCountStatusTag } from '@/components/StatusTag';
import { useDebouncedValue } from '@/hooks/useDebouncedValue';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatDateTime, formatNumber } from '@/utils/format';

/** Fark: fazla "+3" yeşil, eksik "−4" kırmızı, eşit "0" */
export function DifferenceText({ value }: { value: number }) {
  if (value === 0) return <span className="tabular-nums">0</span>;
  return (
    <Typography.Text strong type={value > 0 ? 'success' : 'danger'} className="tabular-nums">
      {value > 0 ? '+' : '−'}
      {formatNumber(Math.abs(value))}
    </Typography.Text>
  );
}

function useProductSearch() {
  const [term, setTerm] = useState<string | null>(null);
  const debounced = useDebouncedValue(term, 300);
  const query = useQuery({
    queryKey: ['stock-count-products', debounced],
    queryFn: async () =>
      (
        await api.get<Page<Product>>('/products', {
          params: { search: debounced || undefined, is_active: true, page_size: 20 },
        })
      ).data.items,
    enabled: debounced !== null,
    placeholderData: (previous) => previous,
  });
  return { products: query.data ?? [], loading: query.isFetching || term !== debounced, search: setTerm };
}

/** Satırdaki sayılan miktar: değişince Enter'la ya da alandan çıkınca kaydedilir. */
function CountedInput({ line, onSave }: { line: StockCountLine; onSave: (qty: number) => Promise<unknown> }) {
  const [value, setValue] = useState<number | null>(line.counted_qty);
  const commit = () => {
    if (value === null) setValue(line.counted_qty);
    else if (value !== line.counted_qty) void onSave(value);
  };
  return (
    <InputNumber
      size="small"
      min={0}
      max={MAX_COUNTED_QTY}
      precision={0}
      value={value}
      onChange={setValue}
      onBlur={commit}
      onPressEnter={commit}
      aria-label={`${line.product.name} sayılan miktar`}
      style={{ width: 110 }}
    />
  );
}

/** Sayım oturumu: ürünü bulup raftaki miktarı girmek, farkları görmek ve sayımı tamamlamak. */
export function StockCountDetailPage() {
  const { id = '' } = useParams();
  const navigate = useNavigate();
  const { modal } = App.useApp();
  const queryClient = useQueryClient();
  const queryKey = stockCountKey(id);
  const { products, loading, search } = useProductSearch();
  const [productId, setProductId] = useState<number>();
  const [quantity, setQuantity] = useState<number | null>(null);

  const {
    data: count,
    error,
    isPending,
  } = useQuery({
    queryKey,
    queryFn: async () => (await api.get<StockCountDetail>(`/stock/counts/${id}`)).data,
  });
  const refresh = () => queryClient.invalidateQueries({ queryKey });

  const lineSave = useApiMutation({
    mutationFn: ({ product, counted }: { product: number; counted: number }) =>
      api.put(`/stock/counts/${id}/lines`, { product_id: product, counted_qty: counted }),
    onSuccess: refresh,
  });

  const lineRemove = useApiMutation({
    mutationFn: (line: StockCountLine) => api.delete(`/stock/counts/${id}/lines/${line.product.id}`),
    onSuccess: refresh,
  });

  const countClose = useApiMutation({
    mutationFn: async (action: 'complete' | 'cancel') =>
      (await api.post<StockCountDetail>(`/stock/counts/${id}/${action}`)).data,
    successMessage: (_, action) =>
      action === 'complete' ? 'Sayım tamamlandı; farklar stoğa işlendi.' : 'Sayım iptal edildi.',
    onSuccess: (data, action) => {
      queryClient.setQueryData(queryKey, data);
      if (action === 'complete') invalidateStock(queryClient);
    },
    // Sayım başka bir oturumda kapatılmış olabilir; güncel durum yeniden çekilir.
    onError: () => void refresh(),
  });

  usePageTitle(count ? `Sayım #${count.id}` : 'Stok Sayımı');

  if (isPending) return <FullPageSpinner />;
  if (error || !count) {
    const status = error instanceof ApiError ? error.status : 0;
    return (
      <Result
        status={status === 404 ? '404' : 'error'}
        title={status === 404 ? 'Sayım bulunamadı' : errorMessage(error)}
        extra={<Button onClick={() => navigate('/stock/counts')}>Sayımlara Dön</Button>}
      />
    );
  }

  const isDraft = count.status === 'draft';

  const saveLine = (product: number, counted: number) => lineSave.run({ product, counted });

  const addLine = async () => {
    if (productId === undefined || quantity === null) return;
    await saveLine(productId, quantity);
    setProductId(undefined);
    setQuantity(null);
  };

  const removeLine = (line: StockCountLine) => lineRemove.run(line);
  const close = (action: 'complete' | 'cancel') => countClose.run(action);

  const confirmComplete = () =>
    modal.confirm({
      title: `Sayım #${count.id} tamamlansın mı?`,
      content:
        count.difference_count > 0
          ? `${formatNumber(count.line_count)} ürün sayıldı, ${formatNumber(count.difference_count)} üründe fark var. ` +
            'Farklar tamamlanma anındaki beklenen miktara göre hesaplanıp “Sayım düzeltmesi” olarak stoğa işlenecek. ' +
            'Tamamlanan sayım değiştirilemez.'
          : `${formatNumber(count.line_count)} ürün sayıldı, fark yok. Tamamlanan sayım değiştirilemez.`,
      okText: 'Sayımı Tamamla',
      cancelText: 'Vazgeç',
      onOk: () => close('complete'),
    });

  const confirmCancel = () =>
    modal.confirm({
      title: `Sayım #${count.id} iptal edilsin mi?`,
      content: 'Girilen miktarlar stoğa işlenmeden sayım kapatılacak.',
      okText: 'Sayımı İptal Et',
      cancelText: 'Vazgeç',
      okButtonProps: { danger: true },
      onOk: () => close('cancel'),
    });

  const picked = count.lines.find((line) => line.product.id === productId);

  return (
    <PageContainer
      title={
        <Space size={12}>
          {`Sayım #${count.id}`}
          <StockCountStatusTag status={count.status} />
        </Space>
      }
      subTitle={formatDateTime(count.created_at)}
      onBack={() => navigate('/stock/counts')}
      breadcrumb={{ items: [{ title: <Link to="/stock/counts">Stok Sayımı</Link> }, { title: `Sayım #${count.id}` }] }}
      extra={
        isDraft ? (
          <Space>
            <Button danger onClick={confirmCancel}>
              Sayımı İptal Et
            </Button>
            <Button type="primary" disabled={count.lines.length === 0} onClick={confirmComplete}>
              Sayımı Tamamla
            </Button>
          </Space>
        ) : null
      }
    >
      <Space direction="vertical" size={16} style={{ width: '100%' }}>
        <Descriptions size="small" column={{ xs: 1, sm: 2, lg: 4 }}>
          <Descriptions.Item label="Not">{count.note ?? '–'}</Descriptions.Item>
          <Descriptions.Item label="Başlatan">{count.created_by.full_name}</Descriptions.Item>
          {count.closed_by ? (
            <Descriptions.Item label={count.status === 'completed' ? 'Tamamlayan' : 'İptal Eden'}>
              {count.closed_by.full_name}
            </Descriptions.Item>
          ) : null}
          {count.completed_at || count.cancelled_at ? (
            <Descriptions.Item label="Kapanış">
              {formatDateTime(count.completed_at ?? count.cancelled_at)}
            </Descriptions.Item>
          ) : null}
        </Descriptions>

        {count.status === 'completed' ? (
          <Alert
            type="success"
            showIcon
            message={
              <>
                {`${formatNumber(count.difference_count)} üründeki fark stoğa işlendi. `}
                <Link to="/stock/movements">Stok hareketlerinde</Link> “Sayım düzeltmesi #{count.id}” açıklamasıyla
                görünür.
              </>
            }
          />
        ) : null}

        {isDraft ? (
          <Card size="small" title="Sayılan Miktarı Gir">
            <Space.Compact style={{ width: '100%' }}>
              <Select
                showSearch
                aria-label="Ürün"
                style={{ flex: 1 }}
                placeholder="Ürün adı veya SKU ile arayın"
                filterOption={false}
                value={productId}
                loading={loading}
                onSearch={search}
                onFocus={() => products.length === 0 && search('')}
                onChange={(value: number) => {
                  setProductId(value);
                  setQuantity(count.lines.find((line) => line.product.id === value)?.counted_qty ?? null);
                }}
                notFoundContent="Ürün bulunamadı"
                options={products.map((p) => ({ value: p.id, label: `${p.sku} · ${p.name}` }))}
              />
              <InputNumber
                min={0}
                max={MAX_COUNTED_QTY}
                precision={0}
                placeholder="Sayılan"
                value={quantity}
                onChange={setQuantity}
                onPressEnter={() => void addLine()}
                aria-label="Sayılan miktar"
                style={{ width: 120 }}
              />
              <Button
                type="primary"
                icon={<SaveOutlined />}
                disabled={productId === undefined || quantity === null}
                onClick={() => void addLine()}
              >
                {picked ? 'Güncelle' : 'Ekle'}
              </Button>
            </Space.Compact>
          </Card>
        ) : null}

        <Typography.Text type="secondary">
          Beklenen = sistem stoğu + hazırlanan siparişlerdeki ürünler. Onaylanan siparişin stoğu düşülür ama ürün
          kargoya verilene kadar raftadır.
          {count.status === 'completed' ? ' Değerler sayımın tamamlandığı andakilerdir.' : null}
        </Typography.Text>

        <Table<StockCountLine>
          rowKey="id"
          size="middle"
          dataSource={count.lines}
          pagination={false}
          scroll={{ x: 980 }}
          locale={{ emptyText: isDraft ? 'Henüz ürün sayılmadı.' : 'Bu sayımda ürün yok.' }}
          columns={[
            { title: 'SKU', dataIndex: ['product', 'sku'], width: 120 },
            {
              title: 'Ürün',
              dataIndex: ['product', 'name'],
              render: (_, line) => <Link to={`/products/${line.product.id}`}>{line.product.name}</Link>,
            },
            {
              title: 'Sistem Stoğu',
              dataIndex: 'system_qty',
              align: 'right',
              width: 120,
              render: (_, line) => <span className="tabular-nums">{formatNumber(line.system_qty)}</span>,
            },
            {
              title: (
                <Tooltip title="Onaylanmış, henüz kargoya verilmemiş siparişlerdeki miktar: stoktan düşüldü ama hâlâ rafta.">
                  <span>
                    Hazırlanan Siparişlerde <QuestionCircleOutlined />
                  </span>
                </Tooltip>
              ),
              dataIndex: 'reserved_qty',
              align: 'right',
              width: 190,
              render: (_, line) => <span className="tabular-nums">{formatNumber(line.reserved_qty)}</span>,
            },
            {
              title: 'Beklenen',
              dataIndex: 'expected_qty',
              align: 'right',
              width: 110,
              render: (_, line) => <strong className="tabular-nums">{formatNumber(line.expected_qty)}</strong>,
            },
            {
              title: 'Sayılan',
              dataIndex: 'counted_qty',
              align: 'right',
              width: 140,
              render: (_, line) =>
                isDraft ? (
                  <CountedInput
                    key={`${line.id}-${line.counted_qty}`}
                    line={line}
                    onSave={(qty) => saveLine(line.product.id, qty)}
                  />
                ) : (
                  <span className="tabular-nums">{formatNumber(line.counted_qty)}</span>
                ),
            },
            {
              title: 'Fark',
              dataIndex: 'difference',
              align: 'right',
              width: 100,
              render: (_, line) => <DifferenceText value={line.difference} />,
            },
            ...(isDraft
              ? [
                  {
                    title: '',
                    key: 'actions',
                    width: 60,
                    render: (_: unknown, line: StockCountLine) => (
                      <Button
                        type="text"
                        danger
                        icon={<DeleteOutlined />}
                        aria-label={`${line.product.name} sayımdan çıkar`}
                        onClick={() => void removeLine(line)}
                      />
                    ),
                  },
                ]
              : []),
          ]}
        />
      </Space>
    </PageContainer>
  );
}
