import {
  ModalForm,
  ProFormDependency,
  ProFormDigit,
  ProFormSelect,
  ProFormSwitch,
  ProFormText,
  ProFormTextArea,
} from '@ant-design/pro-components';
import { useQueryClient } from '@tanstack/react-query';
import { Alert, Col, Row } from 'antd';
import type { FormInstance } from 'antd';
import { useRef } from 'react';
import { toMoney, useCategories } from '@/api/catalog';
import { api } from '@/api/client';
import { useActiveSuppliers } from '@/api/purchasing';
import { invalidateStock } from '@/api/stock';
import type { Product } from '@/api/types';
import { useApiMutation } from '@/hooks/useApiMutation';
import { formatNumber } from '@/utils/format';
import { MAX_QUANTITY } from '@/utils/limits';

interface ProductForm {
  name: string;
  sku?: string;
  category_id?: number;
  sale_price?: number;
  cost_price?: number;
  initial_stock?: number;
  min_stock?: number;
  supplier_id?: number | null;
  lead_time_days?: number | null;
  description?: string;
  image_url?: string;
  is_active: boolean;
}

interface ProductFormModalProps {
  open: boolean;
  /** Düzenlenecek ürün; yoksa yeni ürün eklenir */
  product: Product | null;
  onOpenChange: (open: boolean) => void;
  onSaved: (product: Product) => void;
}

const moneyField = {
  min: 0,
  placeholder: '0,00',
  fieldProps: { precision: 2, decimalSeparator: ',', addonAfter: '₺', style: { width: '100%' } },
};

// Sunucu stok alanlarını MAX_QUANTITY ile sınırlar. InputNumber'a max verilmez: değeri sessizce kırpıp
// kullanıcıya mesaj göstermezdi.
const stockLimitRule = {
  type: 'number' as const,
  max: MAX_QUANTITY,
  message: `En fazla ${formatNumber(MAX_QUANTITY)} olabilir.`,
};

/** E-12 Ürün Ekle/Düzenle. Stok miktarı yalnızca eklemede girilir; sonrası stok işlemleriyle değişir. */
export function ProductFormModal({ open, product, onOpenChange, onSaved }: ProductFormModalProps) {
  const queryClient = useQueryClient();
  const formRef = useRef<FormInstance<ProductForm>>(null);
  const skuTouched = useRef(false);
  const { data: categories = [] } = useCategories();
  const { data: suppliers = [] } = useActiveSuppliers(open);
  const isEdit = product !== null;

  // Yeni atamada yalnızca aktif kategoriler; düzenlenen ürünün mevcut (pasif olabilen) kategorisi de listede kalır.
  const categoryOptions = categories
    .filter((c) => c.is_active || c.id === product?.category.id)
    .map((c) => ({ label: c.is_active ? c.name : `${c.name} (pasif)`, value: c.id }));
  // Tedarikçide de aynı kural: ürünün mevcut (sonradan pasife alınmış) tedarikçisi seçili kalabilir.
  const supplierOptions = suppliers.map((s) => ({ label: s.name, value: s.id }));
  if (product?.supplier && !supplierOptions.some((o) => o.value === product.supplier?.id)) {
    supplierOptions.push({ label: `${product.supplier.name} (pasif)`, value: product.supplier.id });
  }

  const suggestSku = async (categoryId: number) => {
    if (isEdit || skuTouched.current) return;
    try {
      const { data } = await api.get<{ sku: string }>('/products/next-sku', { params: { category_id: categoryId } });
      if (!skuTouched.current) formRef.current?.setFieldValue('sku', data.sku);
    } catch {
      // Öneri alınamazsa SKU boş kalır; sunucu kaydederken yine üretir.
    }
  };

  const save = useApiMutation({
    mutationFn: async (values: ProductForm) => {
      const payload = {
        name: values.name,
        sku: values.sku || (isEdit ? product.sku : null),
        category_id: values.category_id,
        sale_price: toMoney(values.sale_price),
        cost_price: toMoney(values.cost_price),
        min_stock: values.min_stock ?? 0,
        supplier_id: values.supplier_id ?? null,
        lead_time_days: values.lead_time_days ?? null,
        description: values.description || null,
        image_url: values.image_url || null,
        is_active: values.is_active,
        ...(isEdit ? {} : { initial_stock: values.initial_stock ?? 0 }),
      };
      const { data } = isEdit
        ? await api.put<Product>(`/products/${product.id}`, payload)
        : await api.post<Product>('/products', payload);
      return data;
    },
    successMessage: 'Ürün kaydedildi.',
    onSuccess: (data) => {
      // Minimum stok, aktiflik ve başlangıç stoğu kritik stok sayısını değiştirebilir.
      invalidateStock(queryClient);
      onSaved(data);
    },
    form: formRef,
  });

  const initialValues: ProductForm = product
    ? {
        name: product.name,
        sku: product.sku,
        category_id: product.category.id,
        sale_price: Number(product.sale_price),
        cost_price: Number(product.cost_price ?? 0),
        min_stock: product.min_stock,
        supplier_id: product.supplier?.id ?? null,
        lead_time_days: product.lead_time_days ?? null,
        description: product.description ?? '',
        image_url: product.image_url ?? '',
        is_active: product.is_active,
      }
    : { name: '', is_active: true, initial_stock: 0, min_stock: 0 };

  return (
    <ModalForm<ProductForm>
      title={isEdit ? 'Ürünü Düzenle' : 'Yeni Ürün'}
      open={open}
      width={720}
      formRef={formRef}
      initialValues={initialValues}
      modalProps={{
        destroyOnHidden: true,
        afterOpenChange: (visible) => {
          if (visible) skuTouched.current = false;
        },
      }}
      submitter={{ searchConfig: { submitText: 'Kaydet', resetText: 'Vazgeç' } }}
      onOpenChange={onOpenChange}
      onFinish={save.run}
    >
      <Row gutter={16}>
        <Col xs={24} md={12}>
          <ProFormText
            name="name"
            label="Ürün Adı"
            placeholder="Örn: Kablosuz Mouse"
            rules={[
              { required: true, whitespace: true, message: 'Ürün adı zorunludur.' },
              { min: 2, message: 'Ürün adı en az 2 karakter olmalıdır.' },
              { max: 200, message: 'Ürün adı en fazla 200 karakter olabilir.' },
            ]}
          />
        </Col>
        <Col xs={24} md={12}>
          <ProFormSelect
            name="category_id"
            label="Kategori"
            placeholder="Kategori seçin"
            options={categoryOptions}
            showSearch
            rules={[{ required: true, message: 'Kategori seçin.' }]}
            fieldProps={{ onChange: (value: number) => void suggestSku(value) }}
          />
        </Col>
        <Col xs={24} md={12}>
          <ProFormText
            name="sku"
            label="SKU (Ürün Kodu)"
            placeholder={isEdit ? undefined : 'Kategori seçilince önerilir'}
            extra={isEdit ? undefined : 'Boş bırakılırsa otomatik üretilir.'}
            normalize={(value: string) => value.toUpperCase()}
            fieldProps={{ onChange: () => (skuTouched.current = true) }}
            rules={[
              ...(isEdit ? [{ required: true, message: 'SKU zorunludur.' }] : []),
              {
                pattern: /^[A-Z0-9][A-Z0-9-]{1,63}$/,
                message: 'SKU yalnızca büyük harf, rakam ve tire içerebilir.',
              },
            ]}
          />
        </Col>
        <Col xs={24} md={12}>
          <ProFormSwitch name="is_active" label="Aktif" />
        </Col>
        <Col xs={24} md={12}>
          <ProFormDigit
            name="sale_price"
            label="Satış Fiyatı"
            {...moneyField}
            rules={[{ required: true, message: 'Satış fiyatı zorunludur.' }]}
          />
        </Col>
        <Col xs={24} md={12}>
          <ProFormDigit
            name="cost_price"
            label="Maliyet"
            {...moneyField}
            rules={[{ required: true, message: 'Maliyet zorunludur.' }]}
          />
        </Col>
        <ProFormDependency name={['sale_price', 'cost_price']}>
          {({ sale_price, cost_price }: Partial<ProductForm>) =>
            sale_price !== undefined && cost_price !== undefined && sale_price < cost_price ? (
              <Col span={24}>
                <Alert
                  type="warning"
                  showIcon
                  message="Satış fiyatı maliyetin altında (zararına satış)."
                  style={{ marginBottom: 16 }}
                />
              </Col>
            ) : null
          }
        </ProFormDependency>
        {isEdit ? null : (
          <Col xs={24} md={12}>
            <ProFormDigit
              name="initial_stock"
              label="Başlangıç Stoğu"
              min={0}
              placeholder="0"
              fieldProps={{ precision: 0, style: { width: '100%' } }}
              extra="Stok girişi olarak kaydedilir."
              rules={[stockLimitRule]}
            />
          </Col>
        )}
        <Col xs={24} md={12}>
          <ProFormDigit
            name="min_stock"
            label="Minimum Stok"
            min={0}
            placeholder="0"
            fieldProps={{ precision: 0, style: { width: '100%' } }}
            rules={[{ required: true, message: 'Minimum stok zorunludur.' }, stockLimitRule]}
          />
        </Col>
        <Col xs={24} md={12}>
          <ProFormSelect
            name="supplier_id"
            label="Varsayılan Tedarikçi"
            placeholder="Tedarikçi seçin"
            options={supplierOptions}
            showSearch
            allowClear
            extra="Satın alma taslakları bu tedarikçiye açılır."
          />
        </Col>
        <Col xs={24} md={12}>
          <ProFormDigit
            name="lead_time_days"
            label="Tedarik Süresi (gün)"
            min={0}
            max={365}
            placeholder="Varsayılan"
            fieldProps={{ precision: 0, style: { width: '100%' } }}
            extra="Beklenen teslim tarihi sipariş günü + bu süre."
          />
        </Col>
        <Col span={24}>
          <ProFormText
            name="image_url"
            label="Görsel Adresi"
            placeholder="https://..."
            validateFirst
            rules={[
              // Arayüzün CSP'si yalnızca https görsellere izin verir; sunucu da aynı kuralı uygular. Kural yalnızca
              // adres girildiğinde ya da değiştirildiğinde işler: kural öncesi kaydedilmiş http:// adresi düzenlemeyi engellemez.
              {
                validator: (_, value?: string) =>
                  !value || value.trim() === product?.image_url || /^https:\/\//.test(value)
                    ? Promise.resolve()
                    : Promise.reject(new Error('Görsel adresi https:// ile başlamalıdır.')),
              },
              {
                // Demo ürünlerinin uygulamayla gelen fotoğraf yolları (/urun-gorselleri/...) değiştirilmedikçe geçerlidir.
                validator: (_, value?: string) => {
                  if (!value || value.trim() === product?.image_url) return Promise.resolve();
                  try {
                    new URL(value);
                    return Promise.resolve();
                  } catch {
                    return Promise.reject(new Error('Geçerli bir adres girin.'));
                  }
                },
              },
              { max: 500, message: 'Adres en fazla 500 karakter olabilir.' },
            ]}
          />
        </Col>
        <Col span={24}>
          <ProFormTextArea
            name="description"
            label="Açıklama"
            placeholder=""
            fieldProps={{ rows: 3, maxLength: 2000, showCount: true }}
          />
        </Col>
      </Row>
    </ModalForm>
  );
}
