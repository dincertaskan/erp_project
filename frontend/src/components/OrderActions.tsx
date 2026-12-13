import { queryKeys } from '@/api/queryKeys';
import { useQueryClient } from '@tanstack/react-query';
import { App, Button, Modal, Space, Table, Typography } from 'antd';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ApiError, api } from '@/api/client';
import {
  orderActionDoneMessages,
  orderActionLabels,
  type OrderAction,
  type OrderDetail,
  type OrderListItem,
  type ShipmentInput,
  type Shortage,
} from '@/api/orders';
import { invalidateStock } from '@/api/stock';
import { useApiMutation } from '@/hooks/useApiMutation';
import { formatNumber } from '@/utils/format';
import { ShipmentModal } from './ShipmentModal';

const isShortageList = (value: unknown): value is Shortage[] =>
  Array.isArray(value) &&
  value.length > 0 &&
  value.every((item) => typeof item === 'object' && item !== null && 'product_id' in item);

type ActionOrder = Pick<OrderListItem, 'id' | 'order_code' | 'status' | 'item_count' | 'allowed_actions'>;

function confirmText(action: Exclude<OrderAction, 'ship'>, order: ActionOrder): string {
  switch (action) {
    case 'approve':
      return `Sipariş onaylanacak ve ${formatNumber(order.item_count)} ürünün stoğu düşülecek.`;
    case 'complete':
      return 'Sipariş teslim edildi olarak işaretlenecek.';
    case 'cancel':
      return order.status === 'preparing'
        ? 'Sipariş iptal edilecek ve düşülen stok geri eklenecek.'
        : 'Sipariş iptal edilecek.';
  }
}

interface OrderActionsProps {
  order: ActionOrder;
  size?: 'small' | 'middle';
  onDone?: (order: OrderDetail) => void;
}

/** Sunucunun izin verdiği (allowed_actions) durum geçişlerini onay penceresiyle gösterir. */
export function OrderActions({ order, size = 'middle', onDone }: OrderActionsProps) {
  const { modal } = App.useApp();
  const queryClient = useQueryClient();
  const [shortages, setShortages] = useState<Shortage[] | null>(null);
  const [shipping, setShipping] = useState(false);

  const transition = useApiMutation({
    mutationFn: async ({ action, shipment }: { action: OrderAction; shipment?: ShipmentInput }) => {
      const url = `/orders/${order.id}/${action}`;
      return (await (shipment ? api.post<OrderDetail>(url, shipment) : api.post<OrderDetail>(url))).data;
    },
    successMessage: (_, { action }) => `${order.order_code}: ${orderActionDoneMessages[action]}`,
    onSuccess: (data, { action }) => {
      if (action === 'approve' || action === 'cancel') invalidateStock(queryClient);
      void queryClient.invalidateQueries({ queryKey: queryKeys.orders.all });
      onDone?.(data);
    },
    onError: (err, { action }) => {
      // Kargo hatası kargo penceresinde gösterilir; takip numarası hatası alanın altına yazılır.
      if (action === 'ship') return true;
      // Eksik kalem listesi yoksa boş pencere yerine sunucunun mesajı gösterilir.
      if (err instanceof ApiError && err.code === 'INSUFFICIENT_STOCK' && isShortageList(err.details)) {
        setShortages(err.details);
        return true;
      }
    },
  });

  const ship = async (shipment: ShipmentInput) => {
    await transition.mutateAsync({ action: 'ship', shipment });
  };

  const confirm = (action: OrderAction) => {
    if (action === 'ship') {
      setShipping(true);
      return;
    }
    modal.confirm({
      title: `${order.order_code} · ${orderActionLabels[action]}`,
      content: confirmText(action, order),
      okText: orderActionLabels[action],
      cancelText: 'Vazgeç',
      okButtonProps: action === 'cancel' ? { danger: true } : undefined,
      onOk: () => transition.run({ action }),
    });
  };

  if (order.allowed_actions.length === 0) return null;

  return (
    <>
      <Space size={8} wrap={size !== 'small'}>
        {order.allowed_actions.map((action) => (
          <Button
            key={action}
            size={size}
            type={action === 'cancel' ? 'default' : 'primary'}
            danger={action === 'cancel'}
            ghost={action !== 'cancel' && size === 'small'}
            onClick={() => confirm(action)}
          >
            {orderActionLabels[action]}
          </Button>
        ))}
      </Space>
      <ShortageModal shortages={shortages} onClose={() => setShortages(null)} />
      <ShipmentModal
        open={shipping}
        title={`${order.order_code} · ${orderActionLabels.ship}`}
        okText={orderActionLabels.ship}
        description="Sipariş kargoya verildi olarak işaretlenecek. Müşteri takip numarasını sipariş detayında görür."
        onSubmit={ship}
        onClose={() => setShipping(false)}
      />
    </>
  );
}

/** Onay stok yetersizliğinden reddedilince eksik kalemleri gösterir. */
export function ShortageModal({ shortages, onClose }: { shortages: Shortage[] | null; onClose: () => void }) {
  const navigate = useNavigate();
  return (
    <Modal
      open={shortages !== null}
      title="Stok yetersiz, sipariş onaylanamadı"
      onCancel={onClose}
      width={560}
      footer={[
        <Button key="close" onClick={onClose}>
          Kapat
        </Button>,
        <Button key="stock" type="primary" onClick={() => navigate('/stock')}>
          Stok İşlemlerine Git
        </Button>,
      ]}
    >
      <Typography.Paragraph type="secondary">
        Aşağıdaki ürünler için stok girişi yapıldıktan sonra sipariş onaylanabilir. Hiçbir stok değiştirilmedi.
      </Typography.Paragraph>
      <Table<Shortage>
        rowKey="product_id"
        size="small"
        pagination={false}
        dataSource={shortages ?? []}
        columns={[
          {
            title: 'Ürün',
            dataIndex: 'name',
            render: (_, row) => (
              <>
                <Typography.Text type="secondary">{row.sku}</Typography.Text> {row.name}
              </>
            ),
          },
          { title: 'İstenen', dataIndex: 'requested', align: 'right', render: formatNumber },
          { title: 'Mevcut', dataIndex: 'available', align: 'right', render: formatNumber },
          {
            title: 'Eksik',
            key: 'missing',
            align: 'right',
            render: (_, row) => (
              <Typography.Text type="danger">{formatNumber(row.requested - row.available)}</Typography.Text>
            ),
          },
        ]}
      />
    </Modal>
  );
}
