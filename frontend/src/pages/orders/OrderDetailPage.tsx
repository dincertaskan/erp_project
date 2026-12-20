import { queryKeys } from '@/api/queryKeys';
import { OrderTimeline } from '@/components/OrderTimeline';
import { DetailState } from '@/components/DetailState';
import { PageContainer } from '@ant-design/pro-components';
import { EditOutlined, PlusOutlined } from '@ant-design/icons';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert, App, Button, Card, Col, Descriptions, Row, Space, Table, Typography } from 'antd';
import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api, errorMessage } from '@/api/client';
import type { OrderDetail, OrderItem, ShipmentInput, Shortage } from '@/api/orders';
import type { ProductDetail } from '@/api/types';
import { STOCK_MOVEMENT_ROLES } from '@/auth/roles';
import { useAuth } from '@/auth/useAuth';
import { OrderActions } from '@/components/OrderActions';
import { ProductThumb } from '@/components/ProductThumb';
import { ShipmentInfo } from '@/components/ShipmentInfo';
import { ShipmentModal } from '@/components/ShipmentModal';
import { MovementQuantity, MovementTypeTag, OrderStatusTag } from '@/components/StatusTag';
import { StockMovementModal, type MovementProduct } from '@/components/StockMovementModal';
import { formatCurrency, formatDateTime, formatNumber } from '@/utils/format';
import { paymentMethodLabels } from '@/utils/labels';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';

/** E-20 Sipariş Detayı */
export function OrderDetailPage() {
  usePageTitle('Sipariş Detayı');
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { message } = App.useApp();
  const isAdmin = user?.role === 'admin';
  const queryClient = useQueryClient();
  const queryKey = queryKeys.orders.detail(id);
  const [editingShipment, setEditingShipment] = useState(false);
  const canEnterStock = !!user && STOCK_MOVEMENT_ROLES.includes(user.role);
  // Eksik ürün için açılan stok girişi: ürün, eksik miktar önerisiyle birlikte tutulur.
  const [stockEntry, setStockEntry] = useState<{ product: MovementProduct; quantity: number } | null>(null);
  const [loadingProductId, setLoadingProductId] = useState<number | null>(null);
  // Bu sayfada stok girişi yapıldıysa ve eksikler kapandıysa onay bildirimi gösterilir.
  const [stockEntered, setStockEntered] = useState(false);

  const {
    data: order,
    error,
    isPending,
  } = useQuery({
    queryKey,
    queryFn: async () => (await api.get<OrderDetail>(`/orders/${id}`)).data,
  });

  // Hata kargo penceresinde gösterilir; bu yüzden mutateAsync ile çağırana iletilir.
  const shipmentUpdate = useApiMutation({
    mutationFn: async (shipment: ShipmentInput) =>
      (await api.put<OrderDetail>(`/orders/${id}/shipment`, shipment)).data,
    successMessage: (data) => `${data.order_code}: Kargo bilgisi güncellendi.`,
    onSuccess: (data) => {
      queryClient.setQueryData(queryKey, data);
      void queryClient.invalidateQueries({ queryKey: queryKeys.orders.all });
    },
    onError: () => true,
  });

  usePageTitle(order ? `Sipariş ${order.order_code}` : 'Sipariş Detayı');

  // Pencerenin kritik stok uyarısı için ürünün eşiği gerekir; ürün bilgisi pencere açılmadan alınır.
  const openStockEntry = async (shortage: Shortage) => {
    setLoadingProductId(shortage.product_id);
    try {
      const product = await queryClient.fetchQuery({
        queryKey: queryKeys.products.detail(String(shortage.product_id)),
        queryFn: async () => (await api.get<ProductDetail>(`/products/${shortage.product_id}`)).data,
      });
      setStockEntry({ product, quantity: shortage.requested - shortage.available });
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setLoadingProductId(null);
    }
  };

  if (isPending || error || !order) {
    return (
      <DetailState
        isPending={isPending}
        error={error}
        notFoundTitle="Sipariş bulunamadı"
        backLabel="Siparişlere Dön"
        onBack={() => navigate('/orders')}
        showForbidden
      />
    );
  }

  const isPendingOrder = order.status === 'pending';
  const hasShipment = order.status === 'shipped' || order.status === 'completed';
  // Olist'ten gelen siparişler salt okunurdur; kargo bilgisi yalnızca yoldayken düzeltilebilir.
  const canEditShipment = order.status === 'shipped' && order.source === 'app';

  const saveShipment = async (shipment: ShipmentInput) => {
    await shipmentUpdate.mutateAsync(shipment);
  };
  const shortageById = new Map(order.shortages.map((s) => [s.product_id, s]));
  const readyToApprove =
    stockEntered && isPendingOrder && order.shortages.length === 0 && order.allowed_actions.includes('approve');

  return (
    <PageContainer
      title={
        <Space size={12}>
          {`Sipariş ${order.order_code}`}
          <OrderStatusTag status={order.status} />
        </Space>
      }
      subTitle={formatDateTime(order.created_at)}
      onBack={() => navigate('/orders')}
      breadcrumb={{ items: [{ title: <Link to="/orders">Siparişler</Link> }, { title: order.order_code }] }}
      extra={<OrderActions order={order} onDone={(updated) => queryClient.setQueryData(queryKey, updated)} />}
    >
      <Space direction="vertical" size={24} style={{ width: '100%' }}>
        {readyToApprove ? (
          <Alert
            type="success"
            showIcon
            message="Stok yeterli, siparişi şimdi onaylayabilirsiniz"
            action={
              <OrderActions
                order={{ ...order, allowed_actions: ['approve'] }}
                onDone={(updated) => queryClient.setQueryData(queryKey, updated)}
              />
            }
          />
        ) : null}
        {isPendingOrder && order.shortages.length > 0 ? (
          <Alert
            type="warning"
            showIcon
            message={`${order.shortages.length} üründe stok yetersiz; onaylamadan önce stok girişi yapılmalı.`}
            description={
              <ul className="shortage-list">
                {order.shortages.map((shortage) => (
                  <li key={shortage.product_id}>
                    <span>
                      <Typography.Text type="secondary">{shortage.sku}</Typography.Text> {shortage.name}: sipariş{' '}
                      {formatNumber(shortage.requested)}, stok {formatNumber(shortage.available)},{' '}
                      <Typography.Text strong>
                        eksik {formatNumber(shortage.requested - shortage.available)}
                      </Typography.Text>
                    </span>
                    {canEnterStock ? (
                      <Button
                        size="small"
                        icon={<PlusOutlined />}
                        loading={loadingProductId === shortage.product_id}
                        aria-label={`${shortage.name} için stok girişi yap`}
                        onClick={() => void openStockEntry(shortage)}
                      >
                        Stok girişi yap
                      </Button>
                    ) : null}
                  </li>
                ))}
              </ul>
            }
          />
        ) : null}

        <Card>
          <OrderTimeline
            status={order.status}
            entries={order.history.map((entry) => ({
              status: entry.to_status,
              at: entry.changed_at,
              actor: entry.changed_by?.full_name,
            }))}
            showActor
          />
        </Card>

        <Row gutter={[24, 24]}>
          <Col xs={24} lg={16}>
            <Card title="Sipariş Kalemleri" styles={{ body: { padding: 0 } }}>
              <Table<OrderItem>
                rowKey="id"
                pagination={false}
                dataSource={order.items}
                columns={[
                  {
                    title: 'Ürün',
                    key: 'product',
                    render: (_, row) => (
                      <Space>
                        <ProductThumb product={row.product} size={32} />
                        <Link to={`/products/${row.product.id}`}>
                          <Typography.Text type="secondary">{row.product.sku}</Typography.Text> {row.product.name}
                        </Link>
                      </Space>
                    ),
                  },
                  { title: 'Adet', dataIndex: 'quantity', align: 'right', render: formatNumber },
                  { title: 'Birim Fiyat', dataIndex: 'unit_price', align: 'right', render: formatCurrency },
                  { title: 'Satır Toplamı', dataIndex: 'line_total', align: 'right', render: formatCurrency },
                  ...(isPendingOrder
                    ? [
                        {
                          title: 'Güncel Stok',
                          key: 'stock',
                          align: 'right' as const,
                          render: (_: unknown, row: OrderItem) => {
                            const missing = shortageById.get(row.product.id);
                            return missing ? (
                              <Typography.Text type="danger">
                                {formatNumber(row.product.stock)} · Eksik:{' '}
                                {formatNumber(missing.requested - missing.available)}
                              </Typography.Text>
                            ) : (
                              formatNumber(row.product.stock)
                            );
                          },
                        },
                      ]
                    : []),
                ]}
                summary={() => (
                  <Table.Summary.Row>
                    <Table.Summary.Cell index={0} colSpan={3}>
                      <Typography.Text strong>Genel Toplam</Typography.Text>
                    </Table.Summary.Cell>
                    <Table.Summary.Cell index={1} align="right">
                      <Typography.Text strong>{formatCurrency(order.total_amount)}</Typography.Text>
                    </Table.Summary.Cell>
                    {isPendingOrder ? <Table.Summary.Cell index={2} /> : null}
                  </Table.Summary.Row>
                )}
              />
            </Card>
          </Col>
          <Col xs={24} lg={8}>
            <Space direction="vertical" size={24} style={{ width: '100%' }}>
              <Card title="Müşteri">
                <Descriptions column={1} size="small">
                  <Descriptions.Item label="Ad Soyad">
                    {isAdmin ? (
                      <Link to={`/customers/${order.customer.id}`}>{order.customer.full_name}</Link>
                    ) : (
                      order.customer.full_name
                    )}
                  </Descriptions.Item>
                  {order.customer.company_name ? (
                    <Descriptions.Item label="Firma">{order.customer.company_name}</Descriptions.Item>
                  ) : null}
                  <Descriptions.Item label="E-posta">{order.customer.email}</Descriptions.Item>
                  <Descriptions.Item label="Telefon">{order.customer.phone || '–'}</Descriptions.Item>
                  <Descriptions.Item label="Teslimat Adresi">{order.shipping_address || '–'}</Descriptions.Item>
                </Descriptions>
              </Card>
              {hasShipment ? (
                <Card
                  title="Kargo"
                  extra={
                    canEditShipment ? (
                      <Button size="small" icon={<EditOutlined />} onClick={() => setEditingShipment(true)}>
                        Düzenle
                      </Button>
                    ) : null
                  }
                >
                  <ShipmentInfo shipment={order} />
                </Card>
              ) : null}
              <Card title="Özet">
                <Descriptions column={1} size="small">
                  <Descriptions.Item label="Ödeme Yöntemi">
                    {paymentMethodLabels[order.payment_method]}
                  </Descriptions.Item>
                  <Descriptions.Item label="Oluşturan">{order.created_by?.full_name ?? 'Müşteri'}</Descriptions.Item>
                  <Descriptions.Item label="Not">{order.note || '–'}</Descriptions.Item>
                </Descriptions>
              </Card>
            </Space>
          </Col>
        </Row>

        <Card title="İlgili Stok Hareketleri" styles={{ body: { padding: 0 } }}>
          <Table
            rowKey="id"
            size="small"
            pagination={false}
            dataSource={order.movements}
            locale={{ emptyText: 'Bu sipariş için henüz stok hareketi yok.' }}
            columns={[
              { title: 'Tarih', dataIndex: 'created_at', render: formatDateTime },
              {
                title: 'Ürün',
                key: 'product',
                render: (_, row) => `${row.product.sku} · ${row.product.name}`,
              },
              { title: 'İşlem', key: 'type', render: (_, row) => <MovementTypeTag type={row.movement_type} /> },
              {
                title: 'Miktar',
                key: 'quantity',
                align: 'right',
                render: (_, row) => <MovementQuantity type={row.movement_type} quantity={row.quantity} />,
              },
              {
                title: 'Stok',
                key: 'stock',
                align: 'right',
                render: (_, row) => `${formatNumber(row.previous_stock)} → ${formatNumber(row.new_stock)}`,
              },
              { title: 'Yapan', key: 'user', render: (_, row) => row.user.full_name },
            ]}
          />
        </Card>
      </Space>
      <StockMovementModal
        product={stockEntry?.product ?? null}
        initialType="in"
        initialQuantity={stockEntry?.quantity}
        onClose={() => setStockEntry(null)}
        onSaved={() => {
          setStockEntered(true);
          void queryClient.invalidateQueries({ queryKey: queryKeys.orders.all });
        }}
      />
      <ShipmentModal
        open={editingShipment}
        title={`${order.order_code} · Kargo Bilgisi`}
        okText="Kaydet"
        initial={order}
        onSubmit={saveShipment}
        onClose={() => setEditingShipment(false)}
      />
    </PageContainer>
  );
}
