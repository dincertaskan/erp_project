import { PageContainer } from '@ant-design/pro-components';
import { Col, Form, Row, Space } from 'antd';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '@/api/client';
import type { CustomerListItem, OrderDetail } from '@/api/orders';
import { CustomerFormModal } from '@/components/CustomerFormModal';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';
import { CustomerSection } from './new-order/CustomerSection';
import { ItemsSection } from './new-order/ItemsSection';
import { OrderSummary } from './new-order/OrderSummary';
import { PaymentSection } from './new-order/PaymentSection';
import { addressOf, type Line, type OrderForm } from './new-order/shared';

/** E-21 Yeni Sipariş: telefonla ya da e-postayla gelen siparişi müşteri adına girmek. Stok onayda kontrol edilir. */
export function NewOrderPage() {
  usePageTitle('Yeni Sipariş');
  const navigate = useNavigate();
  const [form] = Form.useForm<OrderForm>();
  const [lines, setLines] = useState<Line[]>([]);
  const [linesError, setLinesError] = useState<string | null>(null);
  const [extraCustomers, setExtraCustomers] = useState<CustomerListItem[]>([]);
  const [customerModalOpen, setCustomerModalOpen] = useState(false);

  const create = useApiMutation({
    mutationFn: async (values: OrderForm) =>
      (
        await api.post<OrderDetail>('/orders', {
          customer_id: values.customer_id,
          payment_method: values.payment_method,
          shipping_address: values.shipping_address?.trim() || null,
          note: values.note?.trim() || null,
          items: lines.map((line) => ({ product_id: line.product.id, quantity: line.quantity })),
        })
      ).data,
    successMessage: (data) => `Sipariş ${data.order_code} oluşturuldu.`,
    onSuccess: (data) => navigate(`/orders/${data.id}`),
    form,
  });

  const changeLines = (update: (current: Line[]) => Line[]) => {
    setLines(update);
    setLinesError(null);
  };

  const onFinish = (values: OrderForm) => {
    if (lines.length === 0) {
      setLinesError('Siparişe en az bir ürün ekleyin.');
      return;
    }
    create.mutate(values);
  };

  return (
    <PageContainer title="Yeni Sipariş" onBack={() => navigate('/orders')}>
      <Form form={form} layout="vertical" requiredMark={false} onFinish={onFinish}>
        <Row gutter={24}>
          <Col xs={24} lg={16}>
            <Space direction="vertical" size={24} style={{ width: '100%' }}>
              <CustomerSection extraCustomers={extraCustomers} onNewCustomer={() => setCustomerModalOpen(true)} />
              <ItemsSection lines={lines} onLinesChange={changeLines} error={linesError} />
              <PaymentSection />
            </Space>
          </Col>
          <Col xs={24} lg={8}>
            <OrderSummary
              lines={lines}
              // Başarıda sipariş detayına geçilir; o ana kadar düğme bekler durumda kalır.
              submitting={create.isPending || create.isSuccess}
              onCancel={() => navigate('/orders')}
            />
          </Col>
        </Row>
      </Form>
      {/* Form dışında: müşteri penceresinin kendi formu sipariş formunu tetiklemesin. */}
      <CustomerFormModal
        open={customerModalOpen}
        customer={null}
        onOpenChange={setCustomerModalOpen}
        onSaved={(created) => {
          setExtraCustomers((current) => [created, ...current]);
          form.setFieldsValue({ customer_id: created.id, shipping_address: addressOf(created) });
        }}
      />
    </PageContainer>
  );
}
