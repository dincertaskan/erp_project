import { Form, Input, Modal, Table, Typography } from 'antd';
import { useState } from 'react';
import type { BulkShipment, PickList } from '@/api/orders';
import { CarrierInput } from '@/components/ShipmentModal';
import { formatNumber } from '@/utils/format';
import { lastCarrier, trackingNumberRules } from '@/utils/shipment';

type BulkOrder = PickList['orders'][number];

interface BulkShipForm {
  carrier?: string;
  tracking?: Record<string, string | undefined>;
}

interface BulkShipModalProps {
  open: boolean;
  orders: BulkOrder[];
  onSubmit: (shipments: BulkShipment[]) => Promise<void>;
  onClose: () => void;
}

/**
 * Toplu kargo: takip numarası sipariş başına isteğe bağlıdır. Boş bırakılan siparişler de kargoya verilir;
 * numarası sipariş detayından sonradan eklenir. Kargo firması numara girilen siparişlere yazılır.
 */
export function BulkShipModal({ open, ...rest }: BulkShipModalProps) {
  return open ? <BulkShipDialog {...rest} /> : null;
}

function BulkShipDialog({ orders, onSubmit, onClose }: Omit<BulkShipModalProps, 'open'>) {
  const [form] = Form.useForm<BulkShipForm>();
  const [saving, setSaving] = useState(false);

  const onFinish = async (values: BulkShipForm) => {
    const carrier = values.carrier?.trim() || null;
    const shipments = orders.flatMap((order) => {
      const number = values.tracking?.[order.id]?.trim();
      return number ? [{ order_id: order.id, tracking_number: number, carrier }] : [];
    });
    setSaving(true);
    try {
      await onSubmit(shipments);
      lastCarrier.remember(carrier);
      onClose();
    } catch {
      // Hata mesajını çağıran gösterir; pencere açık kalır.
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open
      title="Seçilenleri Kargoya Ver"
      okText="Kargoya Ver"
      cancelText="Vazgeç"
      width={640}
      confirmLoading={saving}
      onOk={() => form.submit()}
      onCancel={onClose}
      destroyOnHidden
    >
      <Typography.Paragraph type="secondary">
        {formatNumber(orders.length)} sipariş kargoya verildi olarak işaretlenecek. Siparişlerden biri bile artık
        Hazırlanıyor durumunda değilse hiçbiri değişmez. Takip numarası boş bırakılan siparişlere numara sonradan
        sipariş detayından eklenebilir.
      </Typography.Paragraph>
      <Form form={form} layout="vertical" initialValues={{ carrier: lastCarrier.get() }} onFinish={onFinish}>
        <Form.Item name="carrier" label="Kargo Firması">
          <CarrierInput />
        </Form.Item>
        <Table<BulkOrder>
          rowKey="id"
          size="small"
          pagination={false}
          dataSource={orders}
          scroll={{ y: 320 }}
          columns={[
            { title: 'Sipariş', dataIndex: 'order_code', width: 170 },
            { title: 'Müşteri', key: 'customer', render: (_, order) => order.customer.full_name },
            {
              title: 'Takip Numarası',
              key: 'tracking',
              width: 220,
              render: (_, order) => (
                <Form.Item
                  name={['tracking', String(order.id)]}
                  rules={trackingNumberRules(false)}
                  style={{ margin: 0 }}
                >
                  <Input aria-label={`${order.order_code} takip numarası`} maxLength={60} placeholder="İsteğe bağlı" />
                </Form.Item>
              ),
            },
          ]}
        />
      </Form>
    </Modal>
  );
}
