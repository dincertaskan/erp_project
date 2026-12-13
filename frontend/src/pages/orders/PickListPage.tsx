import { queryKeys } from '@/api/queryKeys';
import { ArrowLeftOutlined, PrinterOutlined, SendOutlined } from '@ant-design/icons';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert, Button, Result, Space, Spin, Typography } from 'antd';
import { useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { api, errorMessage } from '@/api/client';
import { MAX_BULK_ORDERS, parseOrderIds, type BulkShipment, type BulkShipResult, type PickList } from '@/api/orders';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatDateTime, formatNumber } from '@/utils/format';
import { BulkShipModal } from './BulkShipModal';

const BACK_PATH = '/orders?status=preparing';

/**
 * PBI-56 Toplama Listesi: seçilen Hazırlanıyor siparişlerinin kalemleri ürün başına toplanır (SKU sırasıyla).
 * Sayfa menüsüz açılır ve yazdırılabilir; yazdırırken düğmeler gizlenir. Listedeki siparişler tek işlemde
 * kargoya verilebilir.
 */
export function PickListPage() {
  usePageTitle('Toplama Listesi');
  const [shipping, setShipping] = useState(false);
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const ids = useMemo(() => parseOrderIds(params.get('ids')), [params]);
  const tooMany = ids.length > MAX_BULK_ORDERS;

  const query = useQuery({
    queryKey: queryKeys.orders.pickList(ids),
    queryFn: async () => (await api.post<PickList>('/orders/pick-list', { order_ids: ids })).data,
    enabled: ids.length > 0 && !tooMany,
    retry: false,
  });

  // Hata bildirim olarak gösterilir; pencere açık kalsın diye çağırana da iletilir (mutateAsync).
  const bulkShip = useApiMutation({
    mutationFn: async (shipments: BulkShipment[]) =>
      (await api.post<BulkShipResult>('/orders/bulk-ship', { order_ids: ids, shipments })).data,
    successMessage: (data) => `${formatNumber(data.shipped.length)} sipariş kargoya verildi.`,
    onSuccess: () => {
      navigate('/orders?status=shipped');
      void queryClient.invalidateQueries({ queryKey: queryKeys.orders.all });
    },
  });
  const ship = async (shipments: BulkShipment[]) => {
    await bulkShip.mutateAsync(shipments);
  };

  const back = (
    <Link to={BACK_PATH}>
      <ArrowLeftOutlined /> Siparişlere Dön
    </Link>
  );

  let content;
  if (ids.length === 0 || tooMany) {
    content = (
      <Result
        status="info"
        title={tooMany ? `En fazla ${formatNumber(MAX_BULK_ORDERS)} sipariş seçilebilir.` : 'Sipariş seçilmedi.'}
        subTitle="Siparişler sayfasının Hazırlanıyor sekmesinden sipariş seçin."
        extra={back}
      />
    );
  } else if (query.isPending) {
    content = (
      <div className="pick-list__loading">
        <Spin />
      </div>
    );
  } else if (query.isError) {
    content = (
      <>
        <div className="pick-list__actions no-print">{back}</div>
        <Alert type="error" showIcon message="Toplama listesi alınamadı" description={errorMessage(query.error)} />
      </>
    );
  } else {
    const list = query.data;
    content = (
      <>
        <div className="pick-list__actions no-print">
          {back}
          <Space wrap>
            <Button icon={<PrinterOutlined />} onClick={() => window.print()}>
              Yazdır
            </Button>
            <Button type="primary" icon={<SendOutlined />} onClick={() => setShipping(true)}>
              Seçilenleri Kargoya Ver
            </Button>
          </Space>
        </div>
        <section className="pick-list__sheet">
          <header className="pick-list__header">
            <Typography.Title level={3}>Toplama Listesi</Typography.Title>
            <Typography.Text type="secondary">
              {formatDateTime(new Date(query.dataUpdatedAt))} · {formatNumber(list.orders.length)} sipariş ·{' '}
              {formatNumber(list.lines.length)} ürün · toplam {formatNumber(list.total_quantity)} adet
            </Typography.Text>
          </header>
          <table className="pick-list__table">
            <thead>
              <tr>
                <th className="pick-list__check" aria-label="Toplandı" />
                <th>SKU</th>
                <th>Ürün</th>
                <th className="num">Toplam Adet</th>
                <th>Siparişler</th>
              </tr>
            </thead>
            <tbody>
              {list.lines.map((line) => (
                <tr key={line.product_id}>
                  <td className="pick-list__check">
                    <span className="pick-list__box" />
                  </td>
                  <td className="pick-list__sku">{line.sku}</td>
                  <td>{line.name}</td>
                  <td className="num">{formatNumber(line.quantity)}</td>
                  <td>
                    {line.orders.map((order) => `${order.order_code} × ${formatNumber(order.quantity)}`).join(', ')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <Typography.Title level={5} className="pick-list__subtitle">
            Siparişler
          </Typography.Title>
          <table className="pick-list__table">
            <thead>
              <tr>
                <th>Sipariş Kodu</th>
                <th>Müşteri</th>
                <th className="num">Kalem</th>
              </tr>
            </thead>
            <tbody>
              {list.orders.map((order) => (
                <tr key={order.id}>
                  <td>{order.order_code}</td>
                  <td>{order.customer.full_name}</td>
                  <td className="num">{formatNumber(order.item_count)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <BulkShipModal open={shipping} orders={list.orders} onSubmit={ship} onClose={() => setShipping(false)} />
      </>
    );
  }

  return <main className="pick-list">{content}</main>;
}
