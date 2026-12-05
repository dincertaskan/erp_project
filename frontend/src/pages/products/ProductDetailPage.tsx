import { PageContainer, ProTable, type ProColumns } from '@ant-design/pro-components';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Button, Card, Col, Descriptions, Popconfirm, Result, Row, Space, Statistic, Typography } from 'antd';
import dayjs from 'dayjs';
import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api, ApiError, errorMessage } from '@/api/client';
import { invalidateStock } from '@/api/stock';
import type { Page, ProductDetail, StockMovement } from '@/api/types';
import { useAuth } from '@/auth/useAuth';
import { FullPageSpinner } from '@/auth/guards';
import { CategoryTag } from '@/components/CategoryTag';
import { ProductThumb } from '@/components/ProductThumb';
import { StockMovementModal } from '@/components/StockMovementModal';
import { ActiveTag, MovementQuantity, MovementTypeTag, StockStatusTag } from '@/components/StatusTag';
import { tablePagination } from '@/utils/table';
import { formatCurrency, formatDateTime, formatNumber, formatPercent } from '@/utils/format';
import { movementTypeLabels } from '@/utils/labels';
import { ProductFormModal } from './ProductFormModal';
import { DEACTIVATE_PRODUCT_DESCRIPTION, DEACTIVATE_PRODUCT_TITLE } from './productTexts';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';

interface MovementFilters {
  movement_type?: string;
  created_at?: [string, string];
  updatedAt?: string;
  current?: number;
  pageSize?: number;
}

function marginText(sale: string, cost: string | undefined) {
  const salePrice = Number(sale);
  const costPrice = Number(cost ?? 0);
  if (!salePrice) return '–';
  return formatPercent(((salePrice - costPrice) / salePrice) * 100);
}

/** E-13 Ürün Detayı ve Stok Geçmişi */
export function ProductDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const queryClient = useQueryClient();
  const [editOpen, setEditOpen] = useState(false);
  const [stockOpen, setStockOpen] = useState(false);
  const queryKey = ['products', id];

  const {
    data: product,
    error,
    isPending,
  } = useQuery({
    queryKey,
    queryFn: async () => (await api.get<ProductDetail>(`/products/${id}`)).data,
  });

  const statusChange = useApiMutation({
    mutationFn: (isActive: boolean) => api.patch(`/products/${id}/status`, { is_active: isActive }),
    successMessage: (_, isActive) => (isActive ? 'Ürün aktifleştirildi.' : 'Ürün pasife alındı.'),
    // Ürün detayı da ['products'] altında olduğu için birlikte yenilenir.
    onSuccess: () => invalidateStock(queryClient),
  });

  usePageTitle(product?.name ?? 'Ürün Detayı');

  if (isPending) return <FullPageSpinner />;
  if (error || !product) {
    const notFound = error instanceof ApiError && error.status === 404;
    return (
      <Result
        status={notFound ? '404' : 'error'}
        title={notFound ? 'Ürün bulunamadı' : errorMessage(error)}
        extra={<Button onClick={() => navigate('/products')}>Ürünlere Dön</Button>}
      />
    );
  }

  const refresh = () => void queryClient.invalidateQueries({ queryKey });

  const setStatus = statusChange.run;

  const columns: ProColumns<StockMovement>[] = [
    {
      title: 'Tarih',
      dataIndex: 'created_at',
      valueType: 'dateRange',
      fieldProps: { placeholder: ['Başlangıç', 'Bitiş'] },
      render: (_, row) => formatDateTime(row.created_at),
    },
    {
      title: 'İşlem Türü',
      dataIndex: 'movement_type',
      valueType: 'select',
      fieldProps: { placeholder: 'Tümü' },
      valueEnum: Object.fromEntries(Object.entries(movementTypeLabels).map(([key, label]) => [key, { text: label }])),
      render: (_, row) => <MovementTypeTag type={row.movement_type} />,
    },
    {
      title: 'Miktar',
      dataIndex: 'quantity',
      search: false,
      align: 'right',
      render: (_, row) => <MovementQuantity type={row.movement_type} quantity={row.quantity} />,
    },
    {
      title: 'Önceki Stok',
      dataIndex: 'previous_stock',
      search: false,
      align: 'right',
      render: (_, row) => formatNumber(row.previous_stock),
    },
    {
      title: 'Yeni Stok',
      dataIndex: 'new_stock',
      search: false,
      align: 'right',
      render: (_, row) => formatNumber(row.new_stock),
    },
    { title: 'Açıklama', dataIndex: 'description', search: false, ellipsis: true },
    { title: 'Yapan', dataIndex: ['user', 'full_name'], search: false },
    {
      title: 'Sipariş',
      dataIndex: 'order',
      search: false,
      render: (_, row) => (row.order ? <Link to={`/orders/${row.order.id}`}>{row.order.order_code}</Link> : '–'),
    },
  ];

  return (
    <PageContainer
      title={product.name}
      onBack={() => navigate('/products')}
      breadcrumb={{ items: [{ title: <Link to="/products">Ürünler</Link> }, { title: product.name }] }}
      extra={[
        <Button key="stock" type="primary" onClick={() => setStockOpen(true)} disabled={!product.is_active}>
          Stok Girişi/Çıkışı
        </Button>,
        ...(isAdmin
          ? [
              <Button key="edit" onClick={() => setEditOpen(true)}>
                Düzenle
              </Button>,
              product.is_active ? (
                <Popconfirm
                  key="status"
                  title={DEACTIVATE_PRODUCT_TITLE}
                  description={DEACTIVATE_PRODUCT_DESCRIPTION}
                  okText="Pasife Al"
                  cancelText="Vazgeç"
                  okButtonProps={{ danger: true }}
                  onConfirm={() => setStatus(false)}
                >
                  <Button danger>Pasife Al</Button>
                </Popconfirm>
              ) : (
                <Button key="status" onClick={() => setStatus(true)}>
                  Aktifleştir
                </Button>
              ),
            ]
          : []),
      ]}
    >
      <Space direction="vertical" size={24} style={{ width: '100%' }}>
        <Card>
          {/* Dar ekranda görsel üstte, bilgiler altta kalır */}
          <Row gutter={[24, 16]}>
            <Col flex="none">
              <ProductThumb product={product} size={120} />
            </Col>
            <Col flex="1 1 280px" style={{ minWidth: 0 }}>
              <Descriptions column={{ xs: 1, md: 2 }} size="small">
                <Descriptions.Item label="SKU">
                  <Typography.Text copyable>{product.sku}</Typography.Text>
                </Descriptions.Item>
                <Descriptions.Item label="Kategori">
                  <CategoryTag category={product.category} />
                </Descriptions.Item>
                <Descriptions.Item label="Satış Fiyatı">{formatCurrency(product.sale_price)}</Descriptions.Item>
                {isAdmin ? (
                  <Descriptions.Item label="Maliyet">
                    {formatCurrency(product.cost_price)} · Kâr marjı{' '}
                    {marginText(product.sale_price, product.cost_price)}
                  </Descriptions.Item>
                ) : null}
                <Descriptions.Item label="Durum">
                  <ActiveTag active={product.is_active} />
                </Descriptions.Item>
                <Descriptions.Item label="Oluşturma">{formatDateTime(product.created_at)}</Descriptions.Item>
                <Descriptions.Item label="Açıklama" span={2}>
                  {product.description || '–'}
                </Descriptions.Item>
              </Descriptions>
            </Col>
          </Row>
        </Card>

        <Row gutter={[16, 16]}>
          <Col xs={12} lg={{ flex: '20%' }}>
            <Card>
              <Statistic
                title={
                  <Space size={8}>
                    Mevcut Stok
                    <StockStatusTag stock={product.stock} threshold={product.critical_threshold} />
                  </Space>
                }
                value={product.stock}
                groupSeparator="."
              />
            </Card>
          </Col>
          <Col xs={12} lg={{ flex: '20%' }}>
            <Card>
              <Statistic title="Minimum Stok" value={product.min_stock} groupSeparator="." />
              {product.critical_threshold !== product.min_stock && (
                <Typography.Text type="secondary">
                  Satış geçmişine göre kritik eşik: {formatNumber(product.critical_threshold)}
                </Typography.Text>
              )}
            </Card>
          </Col>
          <Col xs={12} lg={{ flex: '20%' }}>
            <Card>
              <Statistic title="Son 30 Günde Satılan" value={product.stats.sold_last_30_days} groupSeparator="." />
            </Card>
          </Col>
          <Col xs={12} lg={{ flex: '20%' }}>
            <Card>
              <Statistic title="Son Hareket" value={formatDateTime(product.stats.last_movement_at)} />
            </Card>
          </Col>
          <Col xs={12} lg={{ flex: '20%' }}>
            <Card>
              {/* "Stoğa gelince haber ver" talepleri: stok yokken kaçırılan talep (PBI-54) */}
              <Statistic
                title="Bekleyen Talep"
                value={product.stats.open_demand_requests}
                groupSeparator="."
                suffix={
                  product.stats.open_demand_requests > 0 ? (
                    <Typography.Text type="secondary" style={{ fontSize: 14 }}>
                      {formatNumber(product.stats.open_demand_quantity)} adet
                    </Typography.Text>
                  ) : null
                }
              />
            </Card>
          </Col>
        </Row>

        <ProTable<StockMovement, MovementFilters>
          headerTitle="Stok Hareketleri"
          rowKey="id"
          columns={columns}
          search={{ labelWidth: 'auto', searchText: 'Filtrele', resetText: 'Temizle' }}
          options={false}
          pagination={tablePagination}
          locale={{ emptyText: 'Bu ürün için henüz stok hareketi yok.' }}
          params={{ updatedAt: product.updated_at }}
          request={async (params) => {
            const [from, to] = params.created_at ?? [];
            const { data } = await api.get<Page<StockMovement>>(`/products/${product.id}/movements`, {
              params: {
                page: params.current,
                page_size: params.pageSize,
                type: params.movement_type || undefined,
                from: from ? dayjs(from).startOf('day').format() : undefined,
                to: to ? dayjs(to).endOf('day').format() : undefined,
              },
            });
            return { data: data.items, total: data.total, success: true };
          }}
        />
      </Space>

      <StockMovementModal product={stockOpen ? product : null} onClose={() => setStockOpen(false)} />
      {isAdmin ? (
        <ProductFormModal open={editOpen} product={product} onOpenChange={setEditOpen} onSaved={refresh} />
      ) : null}
    </PageContainer>
  );
}
