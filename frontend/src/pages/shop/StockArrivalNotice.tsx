import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert, Space } from 'antd';
import { Link } from 'react-router-dom';
import { api } from '@/api/client';
import type { MyDemandRequest } from '@/api/shop';
import { queryKeys } from '@/api/queryKeys';

/** Beklenen ürün stoğa girdiğinde gösterilen bildirim. Kapatılınca bir daha gösterilmez. */
export function StockArrivalNotice() {
  const queryClient = useQueryClient();
  const { data } = useQuery({
    queryKey: queryKeys.me.demandRequests,
    queryFn: async () => (await api.get<MyDemandRequest[]>('/me/demand-requests')).data,
  });
  const arrived = (data ?? []).filter((request) => request.notified_at !== null);
  if (arrived.length === 0) return null;

  const dismiss = async () => {
    queryClient.setQueryData<MyDemandRequest[]>(queryKeys.me.demandRequests, (old) =>
      old?.filter((request) => request.notified_at === null),
    );
    try {
      await api.post('/me/demand-requests/seen');
    } catch {
      // Kaydedilemezse bildirim yeniden yüklenince tekrar görünür.
    } finally {
      void queryClient.invalidateQueries({ queryKey: queryKeys.me.demandRequests });
    }
  };

  return (
    <Alert
      type="success"
      showIcon
      closable
      onClose={() => void dismiss()}
      message={`Beklediğiniz ${arrived.length} ürün stoğa girdi`}
      description={
        <Space wrap size={[16, 4]}>
          {arrived.map((request) => (
            <Link key={request.id} to={`/shop/products/${request.product.id}`}>
              {request.product.name}
            </Link>
          ))}
        </Space>
      }
    />
  );
}
