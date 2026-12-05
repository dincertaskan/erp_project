import { DeleteOutlined, PlusOutlined } from '@ant-design/icons';
import { useQuery } from '@tanstack/react-query';
import { Button, DatePicker, Form, Input, InputNumber, Modal, Select, Space, Typography } from 'antd';
import dayjs, { type Dayjs } from 'dayjs';
import { useState } from 'react';
import { api } from '@/api/client';
import { useActiveSuppliers, type PurchaseOrderDetail } from '@/api/purchasing';
import { queryKeys } from '@/api/queryKeys';
import type { Page, Product } from '@/api/types';
import { useDebouncedValue } from '@/hooks/useDebouncedValue';
import { useApiMutation } from '@/hooks/useApiMutation';

/** Sunucunun bir satırda kabul ettiği en büyük miktar (PurchaseOrderLineRequest.quantity) */
export const MAX_ORDER_QTY = 1_000_000;

interface LineForm {
  product_id?: number;
  quantity?: number;
  unit_cost?: number | null;
}

interface OrderForm {
  supplier_id?: number;
  expected_date?: Dayjs | null;
  note?: string;
  lines: LineForm[];
}

interface ProductOption {
  value: number;
  label: string;
}

function useProductOptions(initial: ProductOption[]) {
  const [term, setTerm] = useState<string | null>(null);
  const [known, setKnown] = useState<ProductOption[]>(initial);
  const debounced = useDebouncedValue(term, 300);
  const query = useQuery({
    queryKey: queryKeys.purchaseOrders.products(debounced),
    queryFn: async () =>
      (
        await api.get<Page<Product>>('/products', {
          params: { search: debounced || undefined, is_active: true, page_size: 20 },
        })
      ).data.items,
    enabled: debounced !== null,
    placeholderData: (previous) => previous,
  });
  const found = (query.data ?? []).map((p) => ({ value: p.id, label: `${p.sku} · ${p.name}` }));
  // Seçili ürünlerin etiketi arama sonucu değişse de görünsün.
  const options = [...found, ...known.filter((k) => !found.some((f) => f.value === k.value))];
  const remember = (id: number) => {
    const option = found.find((f) => f.value === id);
    if (option && !known.some((k) => k.value === id)) setKnown([...known, option]);
  };
  return { options, loading: query.isFetching || term !== debounced, search: setTerm, remember };
}

interface PurchaseOrderFormModalProps {
  open: boolean;
  /** Düzenlenecek taslak; yoksa yeni taslak oluşturulur */
  order: PurchaseOrderDetail | null;
  onClose: () => void;
  onSaved: (order: PurchaseOrderDetail) => void;
}

/** Satın alma taslağı oluşturma ve düzenleme. Birim maliyet boş bırakılırsa ürünün maliyet fiyatı kullanılır. */
export function PurchaseOrderFormModal({ open, order, onClose, onSaved }: PurchaseOrderFormModalProps) {
  return open ? <FormModal order={order} onClose={onClose} onSaved={onSaved} /> : null;
}

function FormModal({ order, onClose, onSaved }: Omit<PurchaseOrderFormModalProps, 'open'>) {
  const [form] = Form.useForm<OrderForm>();
  const { data: suppliers = [], isPending: suppliersLoading } = useActiveSuppliers();
  const products = useProductOptions(
    (order?.lines ?? []).map((line) => ({
      value: line.product.id,
      label: `${line.product.sku} · ${line.product.name}`,
    })),
  );

  const save = useApiMutation({
    mutationFn: async (values: OrderForm) => {
      const payload = {
        supplier_id: values.supplier_id,
        expected_date: values.expected_date ? values.expected_date.format('YYYY-MM-DD') : null,
        note: values.note?.trim() || null,
        lines: values.lines.map((line) => ({
          product_id: line.product_id,
          quantity: line.quantity,
          unit_cost: line.unit_cost === null || line.unit_cost === undefined ? null : line.unit_cost.toFixed(2),
        })),
      };
      const { data } = order
        ? await api.put<PurchaseOrderDetail>(`/purchase-orders/${order.id}`, payload)
        : await api.post<PurchaseOrderDetail>('/purchase-orders', payload);
      return data;
    },
    successMessage: 'Satın alma taslağı kaydedildi.',
    onSuccess: (data) => onSaved(data),
    form,
  });

  const supplierOptions = suppliers.map((s) => ({ value: s.id, label: s.name }));
  if (order && !supplierOptions.some((o) => o.value === order.supplier.id)) {
    supplierOptions.push({ value: order.supplier.id, label: `${order.supplier.name} (pasif)` });
  }

  const initialValues: OrderForm = order
    ? {
        supplier_id: order.supplier.id,
        expected_date: order.expected_date ? dayjs(order.expected_date) : null,
        note: order.note ?? '',
        lines: order.lines.map((line) => ({
          product_id: line.product.id,
          quantity: line.quantity,
          unit_cost: Number(line.unit_cost),
        })),
      }
    : { lines: [{}] };

  return (
    <Modal
      open
      title={order ? `${order.code} Taslağını Düzenle` : 'Yeni Satın Alma Taslağı'}
      width={820}
      okText="Kaydet"
      cancelText="Vazgeç"
      confirmLoading={save.isPending}
      onOk={() => form.submit()}
      onCancel={onClose}
    >
      <Form<OrderForm>
        form={form}
        layout="vertical"
        initialValues={initialValues}
        onFinish={(values) => void save.run(values)}
      >
        <Space size={16} wrap style={{ width: '100%' }} align="start">
          <Form.Item
            name="supplier_id"
            label="Tedarikçi"
            rules={[{ required: true, message: 'Tedarikçi seçin.' }]}
            style={{ minWidth: 280 }}
          >
            <Select
              showSearch
              optionFilterProp="label"
              placeholder="Tedarikçi seçin"
              loading={suppliersLoading}
              options={supplierOptions}
              notFoundContent="Aktif tedarikçi yok"
            />
          </Form.Item>
          <Form.Item
            name="expected_date"
            label="Beklenen Teslim"
            extra="Boş bırakılırsa sipariş verildiği gün + tedarik süresi."
          >
            <DatePicker
              format="DD.MM.YYYY"
              aria-label="Beklenen teslim tarihi"
              disabledDate={(day) => day.isBefore(dayjs(), 'day')}
            />
          </Form.Item>
        </Space>

        <Typography.Text strong>Ürünler</Typography.Text>
        <Form.List
          name="lines"
          rules={[
            {
              validator: async (_, lines: LineForm[] | undefined) => {
                if (!lines || lines.length === 0) throw new Error('En az bir ürün ekleyin.');
              },
            },
          ]}
        >
          {(fields, { add, remove }, { errors }) => (
            <div style={{ marginTop: 8 }}>
              {fields.map((field, index) => (
                <Space key={field.key} align="start" style={{ display: 'flex', marginBottom: 4 }}>
                  <Form.Item
                    name={[field.name, 'product_id']}
                    rules={[
                      { required: true, message: 'Ürün seçin.' },
                      {
                        validator: async (_, value: number | undefined) => {
                          const lines = (form.getFieldValue('lines') as LineForm[]) ?? [];
                          if (value !== undefined && lines.filter((l) => l?.product_id === value).length > 1) {
                            throw new Error('Bu ürün zaten listede.');
                          }
                        },
                      },
                    ]}
                    style={{ width: 380 }}
                  >
                    <Select
                      showSearch
                      aria-label={`Ürün ${index + 1}`}
                      placeholder="Ürün adı veya SKU ile arayın"
                      filterOption={false}
                      loading={products.loading}
                      onSearch={products.search}
                      onFocus={() => products.options.length === 0 && products.search('')}
                      onChange={(value: number) => products.remember(value)}
                      options={products.options}
                      notFoundContent="Ürün bulunamadı"
                    />
                  </Form.Item>
                  <Form.Item name={[field.name, 'quantity']} rules={[{ required: true, message: 'Miktar girin.' }]}>
                    <InputNumber
                      min={1}
                      max={MAX_ORDER_QTY}
                      precision={0}
                      placeholder="Miktar"
                      aria-label={`Miktar ${index + 1}`}
                      style={{ width: 110 }}
                    />
                  </Form.Item>
                  <Form.Item name={[field.name, 'unit_cost']}>
                    <InputNumber
                      min={0}
                      precision={2}
                      decimalSeparator=","
                      placeholder="Maliyet fiyatı"
                      addonAfter="₺"
                      aria-label={`Birim maliyet ${index + 1}`}
                      style={{ width: 170 }}
                    />
                  </Form.Item>
                  <Button
                    type="text"
                    danger
                    icon={<DeleteOutlined />}
                    aria-label={`Satır ${index + 1} sil`}
                    disabled={fields.length === 1}
                    onClick={() => remove(field.name)}
                  />
                </Space>
              ))}
              <Form.ErrorList errors={errors} />
              <Button type="dashed" icon={<PlusOutlined />} onClick={() => add({})}>
                Ürün Ekle
              </Button>
            </div>
          )}
        </Form.List>

        <Form.Item name="note" label="Not" style={{ marginTop: 16 }}>
          <Input.TextArea rows={2} maxLength={1000} aria-label="Not" />
        </Form.Item>
      </Form>
    </Modal>
  );
}
