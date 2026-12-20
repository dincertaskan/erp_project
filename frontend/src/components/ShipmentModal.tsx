import { App, AutoComplete, Form, Input, Modal, Typography } from 'antd';
import { useState } from 'react';
import { CARRIERS, CARRIER_MAX_LENGTH, TRACKING_NUMBER_HINT, type ShipmentInput } from '@/api/orders';
import { applyServerErrors } from '@/utils/forms';
import { lastCarrier, toShipment, trackingNumberRules } from '@/utils/shipment';

const carrierOptions = CARRIERS.map((value) => ({ value }));

export function CarrierInput(props: { value?: string; onChange?: (value: string) => void; id?: string }) {
  return (
    <AutoComplete
      {...props}
      options={carrierOptions}
      placeholder="Seçin ya da yazın"
      maxLength={CARRIER_MAX_LENGTH}
      allowClear
      filterOption={(input, option) =>
        (option?.value ?? '').toLocaleLowerCase('tr').includes(input.toLocaleLowerCase('tr'))
      }
    />
  );
}

interface ShipmentModalProps {
  open: boolean;
  title: string;
  okText: string;
  description?: string;
  initial?: { tracking_number: string | null; carrier: string | null } | null;
  onSubmit: (shipment: ShipmentInput) => Promise<void>;
  onClose: () => void;
}

/** Kargoya verirken ya da kargo bilgisini düzeltirken takip numarası ve kargo firması sorulur. */
export function ShipmentModal({ open, ...rest }: ShipmentModalProps) {
  // Her açılışta form sıfırdan kurulur.
  return open ? <ShipmentDialog {...rest} /> : null;
}

function ShipmentDialog({ title, okText, description, initial, onSubmit, onClose }: Omit<ShipmentModalProps, 'open'>) {
  const { message } = App.useApp();
  const [form] = Form.useForm<ShipmentInput>();
  const [saving, setSaving] = useState(false);

  const onFinish = async (values: ShipmentInput) => {
    setSaving(true);
    try {
      const shipment = toShipment(values);
      await onSubmit(shipment);
      lastCarrier.remember(shipment.carrier);
      onClose();
    } catch (err) {
      const rest = applyServerErrors(form, err);
      if (rest) message.error(rest);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open
      title={title}
      okText={okText}
      cancelText="Vazgeç"
      confirmLoading={saving}
      onOk={() => form.submit()}
      onCancel={onClose}
      destroyOnHidden
    >
      {description ? <Typography.Paragraph type="secondary">{description}</Typography.Paragraph> : null}
      <Form
        form={form}
        layout="vertical"
        initialValues={{
          tracking_number: initial?.tracking_number ?? '',
          // Var olan kargo bilgisi düzeltilirken siparişin firması; yeni kargoda son kullanılan firma
          carrier: initial ? (initial.carrier ?? undefined) : lastCarrier.get(),
        }}
        onFinish={onFinish}
      >
        <Form.Item
          name="tracking_number"
          label="Takip Numarası"
          extra={TRACKING_NUMBER_HINT}
          rules={trackingNumberRules(true)}
        >
          <Input autoFocus maxLength={60} placeholder="Örn. YK-123456789" />
        </Form.Item>
        <Form.Item name="carrier" label="Kargo Firması (isteğe bağlı)">
          <CarrierInput />
        </Form.Item>
      </Form>
    </Modal>
  );
}
