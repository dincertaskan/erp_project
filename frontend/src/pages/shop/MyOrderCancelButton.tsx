import { queryKeys } from '@/api/queryKeys';
import { useQueryClient } from '@tanstack/react-query';
import { App, Button } from 'antd';
import { ApiError, api } from '@/api/client';
import type { MyOrderDetail, MyOrderSummary } from '@/api/shop';
import { useApiMutation } from '@/hooks/useApiMutation';

/** Yalnızca onay bekleyen sipariş iptal edilebilir; sunucu da kontrol eder (409). */
export function MyOrderCancelButton({
  order,
  onCancelled,
}: {
  order: Pick<MyOrderSummary, 'id' | 'order_code' | 'can_cancel'>;
  onCancelled?: (order: MyOrderDetail) => void;
}) {
  const { modal } = App.useApp();
  const queryClient = useQueryClient();
  const refreshOrders = () => void queryClient.invalidateQueries({ queryKey: queryKeys.me.orders.all });
  const cancelOrder = useApiMutation({
    mutationFn: async () => (await api.post<MyOrderDetail>(`/me/orders/${order.id}/cancel`)).data,
    successMessage: 'Siparişiniz iptal edildi.',
    onSuccess: (data) => {
      refreshOrders();
      onCancelled?.(data);
    },
    // 409: sipariş bu arada onaylanmış olabilir; liste güncel durumla yenilenir, mesaj yine gösterilir.
    onError: (err) => {
      if (err instanceof ApiError && err.status === 409) refreshOrders();
    },
  });
  if (!order.can_cancel) return null;

  const cancel = () =>
    modal.confirm({
      title: `${order.order_code} iptal edilsin mi?`,
      content: 'Sipariş iptal edilecek. Emin misiniz?',
      okText: 'İptal Et',
      cancelText: 'Vazgeç',
      okButtonProps: { danger: true },
      onOk: () => cancelOrder.run(),
    });

  return (
    <Button danger onClick={cancel}>
      İptal Et
    </Button>
  );
}
