import { BellOutlined, CheckCircleOutlined } from '@ant-design/icons';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { App, Button, InputNumber, Space, Typography } from 'antd';
import { useState } from 'react';
import { api, errorMessage } from '@/api/client';
import type { CatalogProductDetail, DemandRequest } from '@/api/shop';
import { queryKeys } from '@/api/queryKeys';

/** Stokta olmayan ürün için "Stoğa gelince haber ver" (PBI-54). Müşteri başına ürün başına tek açık talep. */
export function DemandRequestButton({ product }: { product: Pick<CatalogProductDetail, 'id' | 'demand_request'> }) {
  const { message } = App.useApp();
  const queryClient = useQueryClient();
  const [quantity, setQuantity] = useState<number | null>(null);
  const request = product.demand_request;

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: queryKeys.catalog.productPrefix });
    void queryClient.invalidateQueries({ queryKey: queryKeys.me.demandRequests });
  };

  const save = useMutation({
    mutationFn: async () =>
      (await api.post<DemandRequest>(`/catalog/products/${product.id}/demand`, { quantity: quantity ?? 1 })).data,
    onSuccess: () => {
      message.success('Talebiniz alındı. Ürün stoğa girince size haber vereceğiz.');
      setQuantity(null);
      refresh();
    },
    onError: (err) => {
      message.error(errorMessage(err));
      refresh();
    },
  });

  const withdraw = useMutation({
    mutationFn: async () => api.delete(`/catalog/products/${product.id}/demand`),
    onSuccess: () => {
      message.success('Talebiniz geri alındı.');
      refresh();
    },
    onError: (err) => message.error(errorMessage(err)),
  });

  if (request) {
    return (
      <Space wrap>
        <Button size="large" icon={<CheckCircleOutlined />} disabled>
          Talebiniz alındı
        </Button>
        <Typography.Text type="secondary">{request.quantity} adet için haber vereceğiz.</Typography.Text>
        <Button type="link" onClick={() => withdraw.mutate()} loading={withdraw.isPending}>
          Talebi geri al
        </Button>
      </Space>
    );
  }

  return (
    <Space wrap>
      <InputNumber
        min={1}
        max={10_000}
        precision={0}
        value={quantity}
        placeholder="Adet"
        onChange={(value) => setQuantity(value)}
        aria-label="İstediğiniz adet"
      />
      <Button size="large" icon={<BellOutlined />} onClick={() => save.mutate()} loading={save.isPending}>
        Stoğa gelince haber ver
      </Button>
    </Space>
  );
}
