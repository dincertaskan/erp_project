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
import { RowActionButton, RowActions, type RowActionItem } from './RowActions';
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
  /** Tablo satırında (size="small") "Detay" işleminin gideceği adres */
  detailTo?: string;
}

/** Sunucunun izin verdiği (allowed_actions) durum geçişlerini onay penceresiyle gösterir. */
export function OrderActions({ order, size = 'middle', onDone, detailTo }: OrderActionsProps) {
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

  const modals = (
    <>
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

  if (size === 'small') {
    // Tablo satırında: ilk asıl işlem görünür; iptal ve detay "⋯" menüsünde
    const [main, ...rest] = order.allowed_actions.filter((action) => action !== 'cancel');
    const items: RowActionItem[] = [
      ...rest.map((action) => ({ key: action, label: orderActionLabels[action], onClick: () => confirm(action) })),
      ...(detailTo && main ? [{ key: 'detail', label: 'Detay', to: detailTo }] : []),
      ...(order.allowed_actions.includes('cancel')
        ? [{ key: 'cancel', label: orderActionLabels.cancel, danger: true, onClick: () => confirm('cancel') }]
        : []),
    ];
    if (!main && !detailTo && items.length === 0) return null;
    return (
      <>
        <RowActions
          primary={
            main ? (
              <RowActionButton onClick={() => confirm(main)}>{orderActionLabels[main]}</RowActionButton>
            ) : detailTo ? (
              <RowActionButton to={detailTo}>Detay</RowActionButton>
            ) : undefined
          }
          items={items}
        />
        {modals}
      </>
    );
  }

  if (order.allowed_actions.length === 0) return null;

  return (
    <>
      <Space size={8} wrap>
        {order.allowed_actions.map((action) => (
          <Button
            key={action}
            size={size}
            type={action === 'cancel' ? 'default' : 'primary'}
            danger={action === 'cancel'}
            onClick={() => confirm(action)}
          >
            {orderActionLabels[action]}
          </Button>
        ))}
      </Space>
      {modals}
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
