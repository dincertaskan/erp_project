import { queryKeys } from '@/api/queryKeys';
import { PlusOutlined } from '@ant-design/icons';
import { useQuery } from '@tanstack/react-query';
import { Button, Card, Form, Select } from 'antd';
import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api } from '@/api/client';
import type { CustomerDetail } from '@/api/customers';
import type { CustomerListItem } from '@/api/orders';
import { addressOf, type OrderForm } from './shared';
import { loadCustomers, useRemoteOptions } from './useRemoteOptions';

interface CustomerSectionProps {
  /** Bu sayfada yeni eklenen müşteriler; aramada henüz çıkmasalar da seçilebilir olmalı */
  extraCustomers: CustomerListItem[];
  onNewCustomer: () => void;
}

/** Yeni Sipariş · Müşteri: arayarak seçilir; seçilince kayıtlı adres teslimat adresine gelir. */
export function CustomerSection({ extraCustomers, onNewCustomer }: CustomerSectionProps) {
  const form = Form.useFormInstance<OrderForm>();
  const customers = useRemoteOptions('customers', loadCustomers);
  const [params] = useSearchParams();
  const presetId = Number(params.get('customer')) || undefined;

  // Müşteri detayından "Bu müşteri adına sipariş oluştur" ile gelindiyse müşteri seçili açılır.
  const { data: presetCustomer } = useQuery({
    queryKey: queryKeys.customers.detail(String(presetId)),
    queryFn: async () => (await api.get<CustomerDetail>(`/customers/${presetId}`)).data,
    enabled: Boolean(presetId),
  });
  useEffect(() => {
    if (!presetCustomer) return;
    form.setFieldsValue({ customer_id: presetCustomer.id, shipping_address: addressOf(presetCustomer) });
  }, [presetCustomer, form]);

  const options = [...(presetCustomer ? [presetCustomer] : []), ...extraCustomers, ...customers.options].filter(
    (c, index, all) => all.findIndex((other) => other.id === c.id) === index,
  );

  const onChange = (customerId: number) => {
    const customer = options.find((c) => c.id === customerId);
    // Kayıtlı adres varsayılan olarak gelir; değiştirilebilir.
    form.setFieldValue('shipping_address', customer ? addressOf(customer) : '');
  };

  return (
    <Card title="Müşteri">
      <Form.Item
        name="customer_id"
        label="Müşteri"
        rules={[{ required: true, message: 'Müşteri seçin.' }]}
        style={{ marginBottom: 0 }}
      >
        <Select
          showSearch
          placeholder="Ad, e-posta veya firma ile arayın"
          filterOption={false}
          loading={customers.loading}
          onSearch={customers.search}
          onFocus={() => customers.options.length === 0 && customers.search('')}
          onChange={onChange}
          notFoundContent="Müşteri bulunamadı"
          options={options.map((c) => ({
            value: c.id,
            label: `${c.full_name} · ${c.email}${c.company_name ? ` · ${c.company_name}` : ''}`,
          }))}
        />
      </Form.Item>
      <Button type="link" icon={<PlusOutlined />} style={{ paddingInline: 0, marginTop: 8 }} onClick={onNewCustomer}>
        Yeni Müşteri
      </Button>
    </Card>
  );
}
