import { PageContainer } from '@ant-design/pro-components';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert, App, Button, Card, Descriptions, Space, Table, Tag, Timeline, Typography } from 'antd';
import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '@/api/client';
import { openPurchaseOrderStatuses, type PurchaseOrderDetail, type PurchaseOrderLine } from '@/api/purchasing';
import { queryKeys } from '@/api/queryKeys';
import { invalidateStock } from '@/api/stock';
import { useAuth } from '@/auth/useAuth';
import { DetailState } from '@/components/DetailState';
import { PurchaseOrderStatusTag } from '@/components/StatusTag';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatCurrency, formatDate, formatDateTime, formatNumber } from '@/utils/format';
import { purchaseOrderStatusLabels } from '@/utils/labels';
import { PurchaseOrderFormModal } from './PurchaseOrderFormModal';
import { ExpectedDate } from './PurchaseOrdersPage';
import { ReceiveModal, type ReceiptLine } from './ReceiveModal';

type Action = 'send' | 'cancel';

const timelineColor = { cancelled: 'red', received: 'green', partially_received: 'orange' } as const;

/** Satın alma siparişi: satırlar, durum geçmişi, gönderme, teslim alma ve iptal. */
export function PurchaseOrderDetailPage() {
  const { id = '' } = useParams();
  const navigate = useNavigate();
  const { modal } = App.useApp();
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const queryKey = queryKeys.purchaseOrders.detail(id);
  const [editing, setEditing] = useState(false);
  const [receiving, setReceiving] = useState(false);

  const {
    data: order,
    error,
    isPending,
  } = useQuery({
    queryKey,
    queryFn: async () => (await api.get<PurchaseOrderDetail>(`/purchase-orders/${id}`)).data,
  });

  const update = (data: PurchaseOrderDetail) => {
    queryClient.setQueryData(queryKey, data);
    void queryClient.invalidateQueries({ queryKey: queryKeys.purchaseOrders.all, exact: true });
  };
  const refresh = () => queryClient.invalidateQueries({ queryKey });

  const transition = useApiMutation({
    mutationFn: async (action: Action) =>
      (await api.post<PurchaseOrderDetail>(`/purchase-orders/${id}/${action}`)).data,
    successMessage: (_, action) => (action === 'send' ? 'Sipariş verildi.' : 'Sipariş iptal edildi.'),
    onSuccess: update,
    // Sipariş başka bir oturumda değişmiş olabilir; güncel durum yeniden çekilir.
    onError: () => void refresh(),
  });

  const receipt = useApiMutation({
    mutationFn: async (lines: ReceiptLine[] | null) =>
      (await api.post<PurchaseOrderDetail>(`/purchase-orders/${id}/receive`, lines ? { lines } : {})).data,
    successMessage: (data) =>
      data.status === 'received' ? 'Sipariş teslim alındı; stok güncellendi.' : 'Kısmi teslim stoğa işlendi.',
    onSuccess: (data) => {
      update(data);
      setReceiving(false);
      invalidateStock(queryClient);
    },
    onError: () => void refresh(),
  });

  usePageTitle(order ? order.code : 'Satın Alma Siparişi');

  if (isPending || error || !order) {
    return (
      <DetailState
        isPending={isPending}
        error={error}
        notFoundTitle="Satın alma siparişi bulunamadı"
        backLabel="Satın Alma Siparişlerine Dön"
        onBack={() => navigate('/purchase-orders')}
      />
    );
  }

  const isDraft = order.status === 'draft';
  const isOpen = openPurchaseOrderStatuses.has(order.status);
  const canCancel = isAdmin && (isDraft || isOpen);

  const confirmSend = () =>
    modal.confirm({
      title: `${order.code} tedarikçiye gönderilsin mi?`,
      content: order.expected_date
        ? `Beklenen teslim: ${formatDate(order.expected_date)}. Gönderilen sipariş düzenlenemez.`
        : 'Beklenen teslim tarihi bugün + ürünlerin tedarik süresi olarak hesaplanacak. Gönderilen sipariş düzenlenemez.',
      okText: 'Siparişi Gönder',
      cancelText: 'Vazgeç',
      onOk: () => transition.run('send'),
    });

  const confirmCancel = () =>
    modal.confirm({
      title: `${order.code} iptal edilsin mi?`,
      content:
        order.status === 'partially_received'
          ? 'Teslim alınmış miktarlar stokta kalır; kalanlar beklenmez.'
          : 'Sipariş stoğa dokunulmadan kapatılır.',
      okText: 'Siparişi İptal Et',
      cancelText: 'Vazgeç',
      okButtonProps: { danger: true },
      onOk: () => transition.run('cancel'),
    });

  return (
    <PageContainer
      title={
        <Space size={12}>
          {order.code}
          <PurchaseOrderStatusTag status={order.status} />
          {order.is_late ? <Tag color="error">Gecikti</Tag> : null}
        </Space>
      }
      onBack={() => navigate('/purchase-orders')}
      breadcrumb={{
        items: [{ title: <Link to="/purchase-orders">Satın Alma Siparişleri</Link> }, { title: order.code }],
      }}
      extra={
        <Space wrap>
          {canCancel ? (
            <Button danger onClick={confirmCancel}>
              İptal Et
            </Button>
          ) : null}
          {isAdmin && isDraft ? (
            <>
              <Button onClick={() => setEditing(true)}>Düzenle</Button>
              <Button type="primary" onClick={confirmSend}>
                Siparişi Gönder
              </Button>
            </>
          ) : null}
          {isOpen ? (
            <Button type="primary" onClick={() => setReceiving(true)}>
              Teslim Al
            </Button>
          ) : null}
        </Space>
      }
    >
      <Space direction="vertical" size={16} style={{ width: '100%' }}>
        {order.is_late ? (
          <Alert
            type="warning"
            showIcon
            message={`Beklenen teslim tarihi (${formatDate(order.expected_date)}) geçti; tedarikçiyle iletişime geçin.`}
          />
        ) : null}

        <Card size="small">
          <Descriptions size="small" column={{ xs: 1, sm: 2, lg: 3 }}>
            <Descriptions.Item label="Tedarikçi">{order.supplier.name}</Descriptions.Item>
            <Descriptions.Item label="Sipariş Tarihi">{formatDate(order.order_date)}</Descriptions.Item>
            <Descriptions.Item label="Beklenen Teslim">
              <ExpectedDate order={order} />
            </Descriptions.Item>
            <Descriptions.Item label="Toplam Tutar">{formatCurrency(order.total_cost)}</Descriptions.Item>
            <Descriptions.Item label="Oluşturan">{order.created_by?.full_name ?? '–'}</Descriptions.Item>
            <Descriptions.Item label="Not">{order.note ?? '–'}</Descriptions.Item>
          </Descriptions>
        </Card>

        <Card size="small" title="Ürünler">
          <Table<PurchaseOrderLine>
            rowKey="id"
            size="middle"
            dataSource={order.lines}
            pagination={false}
            scroll={{ x: 860 }}
            columns={[
              { title: 'SKU', dataIndex: ['product', 'sku'], width: 120 },
              {
                title: 'Ürün',
                dataIndex: ['product', 'name'],
                render: (_, line) => <Link to={`/products/${line.product.id}`}>{line.product.name}</Link>,
              },
              {
                title: 'Miktar',
                dataIndex: 'quantity',
                align: 'right',
                width: 90,
                render: (_, line) => formatNumber(line.quantity),
              },
              {
                title: 'Birim Maliyet',
                dataIndex: 'unit_cost',
                align: 'right',
                width: 130,
                render: (_, line) => formatCurrency(line.unit_cost),
              },
              {
                title: 'Tutar',
                dataIndex: 'line_total',
                align: 'right',
                width: 130,
                render: (_, line) => formatCurrency(line.line_total),
              },
              {
                title: 'Teslim Alınan',
                dataIndex: 'received_qty',
                align: 'right',
                width: 120,
                render: (_, line) => formatNumber(line.received_qty),
              },
              {
                title: 'Kalan',
                dataIndex: 'remaining_qty',
                align: 'right',
                width: 90,
                render: (_, line) =>
                  line.remaining_qty > 0 && order.status !== 'cancelled' ? (
                    <Typography.Text strong>{formatNumber(line.remaining_qty)}</Typography.Text>
                  ) : (
                    formatNumber(line.remaining_qty)
                  ),
              },
            ]}
          />
        </Card>

        <Card size="small" title="Durum Geçmişi">
          <Timeline
            items={order.history.map((entry, index) => ({
              key: index,
              color: timelineColor[entry.to_status as keyof typeof timelineColor] ?? 'blue',
              children: (
                <>
                  <Typography.Text strong>{purchaseOrderStatusLabels[entry.to_status]}</Typography.Text>
                  <br />
                  <Typography.Text type="secondary">
                    {formatDateTime(entry.changed_at)}
                    {entry.changed_by ? ` · ${entry.changed_by.full_name}` : ''}
                  </Typography.Text>
                </>
              ),
            }))}
          />
        </Card>
      </Space>

      <PurchaseOrderFormModal
        open={editing}
        order={order}
        onClose={() => setEditing(false)}
        onSaved={(data) => {
          setEditing(false);
          update(data);
        }}
      />
      {receiving ? (
        <ReceiveModal
          order={order}
          confirmLoading={receipt.isPending}
          onClose={() => setReceiving(false)}
          onReceive={(lines) => receipt.mutate(lines)}
        />
      ) : null}
    </PageContainer>
  );
}
