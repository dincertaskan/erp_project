import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert, Breadcrumb, Button, Card, Col, Descriptions, Row, Space, Table, Typography } from 'antd';
import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { api } from '@/api/client';
import type { MyOrderDetail, MyOrderItem } from '@/api/shop';
import { ShipmentInfo } from '@/components/ShipmentInfo';
import { OrderStatusTag } from '@/components/StatusTag';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatCurrency, formatNumber } from '@/utils/format';
import { paymentMethodLabels } from '@/utils/labels';
import { MyOrderCancelButton } from './MyOrderCancelButton';
import { DetailState } from '@/components/DetailState';
import { OrderTimeline } from '@/components/OrderTimeline';
import { queryKeys } from '@/api/queryKeys';

/** E-35 Sipariş Detayı (müşteri); ?new=1 ile gelindiyse E-33 "Siparişiniz alındı" şeridi gösterilir. */
export function MyOrderDetailPage() {
  const { id } = useParams();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const queryKey = queryKeys.me.orders.detail(id);
  // Şerit yalnızca ilk açılışta gösterilir; ?new=1 adresten silinir, yenileme ya da geri dönüşte tekrar çıkmaz.
  const [justPlaced] = useState(() => params.get('new') === '1');
  usePageTitle('Sipariş Detayı');

  useEffect(() => {
    if (!params.has('new')) return;
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        next.delete('new');
        return next;
      },
      { replace: true },
    );
  }, [params, setParams]);

  const {
    data: order,
    error,
    isPending,
    isFetching,
    refetch,
  } = useQuery({
    queryKey,
    queryFn: async () => (await api.get<MyOrderDetail>(`/me/orders/${id}`)).data,
  });

  if (isPending || error) {
    return (
      <DetailState
        isPending={isPending}
        error={error}
        notFoundTitle="Sipariş bulunamadı"
        errorTitle="Sipariş yüklenemedi"
        backLabel="Siparişlerime Dön"
        onBack={() => navigate('/shop/orders')}
        onRetry={() => void refetch()}
        isFetching={isFetching}
        compact
      />
    );
  }

  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Breadcrumb items={[{ title: <Link to="/shop/orders">Siparişlerim</Link> }, { title: order.order_code }]} />

      {justPlaced ? (
        <Alert
          type="success"
          showIcon
          message={
            <Space>
              Siparişiniz alındı!
              <Typography.Text strong copyable>
                {order.order_code}
              </Typography.Text>
            </Space>
          }
          description="Siparişiniz yönetici onayından sonra hazırlanacak. Durumunu bu sayfadan ve Siparişlerim sayfasından izleyebilirsiniz."
          action={<Button onClick={() => navigate('/shop')}>Alışverişe Devam Et</Button>}
        />
      ) : null}

      <Space style={{ width: '100%', justifyContent: 'space-between' }} wrap>
        <Space size={12}>
          <Typography.Title level={3} style={{ margin: 0 }}>
            Sipariş {order.order_code}
          </Typography.Title>
          <OrderStatusTag status={order.status} />
        </Space>
        <MyOrderCancelButton order={order} onCancelled={(updated) => queryClient.setQueryData(queryKey, updated)} />
      </Space>

      <Card>
        <OrderTimeline status={order.status} entries={order.timeline} />
      </Card>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={16}>
          <Card title="Ürünler" styles={{ body: { padding: 0 } }}>
            <Table<MyOrderItem>
              rowKey="product_id"
              pagination={false}
              dataSource={order.items}
              scroll={{ x: 520 }}
              columns={[
                {
                  title: 'Ürün',
                  key: 'name',
                  render: (_, item) => <Link to={`/shop/products/${item.product_id}`}>{item.name}</Link>,
                },
                { title: 'Adet', dataIndex: 'quantity', align: 'right', render: formatNumber },
                { title: 'Birim Fiyat', dataIndex: 'unit_price', align: 'right', render: formatCurrency },
                { title: 'Toplam', dataIndex: 'line_total', align: 'right', render: formatCurrency },
              ]}
            />
          </Card>
        </Col>
        <Col xs={24} lg={8}>
          {order.status === 'shipped' || order.status === 'completed' ? (
            <Card title="Kargo" style={{ marginBottom: 16 }}>
              <ShipmentInfo shipment={order} />
            </Card>
          ) : null}
          <Card title="Özet">
            <Descriptions column={1} size="small">
              <Descriptions.Item label="Toplam">
                <Typography.Text strong>{formatCurrency(order.total_amount)}</Typography.Text>
              </Descriptions.Item>
              <Descriptions.Item label="Ödeme">{paymentMethodLabels[order.payment_method]}</Descriptions.Item>
              <Descriptions.Item label="Teslimat Adresi">{order.shipping_address || '–'}</Descriptions.Item>
              <Descriptions.Item label="Not">{order.note || '–'}</Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
      </Row>
    </Space>
  );
}
