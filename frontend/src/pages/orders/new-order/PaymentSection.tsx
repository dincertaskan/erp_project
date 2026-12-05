import { Card, Col, Form, Input, Row, Select } from 'antd';
import { paymentMethodLabels } from '@/utils/labels';

/** Yeni Sipariş · Teslimat ve Ödeme */
export function PaymentSection() {
  return (
    <Card title="Teslimat ve Ödeme">
      <Row gutter={16}>
        <Col xs={24} md={12}>
          <Form.Item
            name="payment_method"
            label="Ödeme Yöntemi"
            rules={[{ required: true, message: 'Ödeme yöntemi seçin.' }]}
          >
            <Select
              placeholder="Seçin"
              options={Object.entries(paymentMethodLabels).map(([value, label]) => ({ value, label }))}
            />
          </Form.Item>
        </Col>
        <Col span={24}>
          <Form.Item
            name="shipping_address"
            label="Teslimat Adresi"
            extra="Müşterinin kayıtlı adresi gelir; değiştirilebilir."
            rules={[{ max: 1000, message: 'Adres en fazla 1000 karakter olabilir.' }]}
          >
            <Input.TextArea rows={2} />
          </Form.Item>
        </Col>
        <Col span={24}>
          <Form.Item name="note" label="Not" rules={[{ max: 1000, message: 'Not en fazla 1000 karakter olabilir.' }]}>
            <Input.TextArea rows={2} />
          </Form.Item>
        </Col>
      </Row>
    </Card>
  );
}
