import { useQueryClient } from '@tanstack/react-query';
import { Alert, Form, Input, InputNumber, Modal, Segmented, Space, Typography } from 'antd';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ApiError, api } from '@/api/client';
import { useOpenPurchaseOrdersForProduct } from '@/api/purchasing';
import { availableFromDetails, invalidateStock } from '@/api/stock';
import type { Product, StockMovementResult } from '@/api/types';
import { useAuth } from '@/auth/useAuth';
import { ProductThumb } from '@/components/ProductThumb';
import { useApiMutation } from '@/hooks/useApiMutation';
import { formatNumber } from '@/utils/format';
import { getStockStatus } from '@/utils/labels';
import { MAX_QUANTITY } from '@/utils/limits';

export type ManualMovementType = 'in' | 'out';

export type MovementProduct = Pick<Product, 'id' | 'name' | 'sku' | 'stock' | 'critical_threshold' | 'image_url'> &
  Partial<Pick<Product, 'category'>>;

interface StockMovementModalProps {
  product: MovementProduct | null;
  initialType?: ManualMovementType;
  /** Miktar kutusuna önerilen değer (ör. siparişteki eksik miktar); verilmezse kutu boş açılır */
  initialQuantity?: number;
  onClose: () => void;
  onSaved?: (result: StockMovementResult) => void;
}

interface MovementForm {
  movement_type: ManualMovementType;
  quantity?: number;
  description?: string;
}

/** E-16 Stok Girişi/Çıkışı. İşlemi yapan kişi oturumdan alınır; yetersiz stokta sunucu 409 döner. */
const movementTypeTitles: Record<ManualMovementType, string> = {
  in: 'Stok Girişi',
  out: 'Stok Çıkışı',
};

/** Kayıttan sonraki bildirim: "Stok 413 adetten 414 adede çıktı" */
function movementResultMessage({ movement }: StockMovementResult): string {
  const verb = movement.new_stock >= movement.previous_stock ? 'çıktı' : 'indi';
  return `Stok ${formatNumber(movement.previous_stock)} adetten ${formatNumber(movement.new_stock)} adede ${verb}.`;
}

/**
 * Kayıttan önceki önizleme: "Kayıttan sonra stok: 413 adetten 414 adede çıkacak". Miktar girilmemişken ya da
 * mevcut stoktan fazla çıkış yazılmışken stok değişmeyeceği için yalnızca mevcut stok gösterilir.
 */
function movementPreviewText(type: ManualMovementType, currentStock: number, quantity: number): string {
  const current = formatNumber(currentStock);
  if (!quantity || quantity < 0) return `Kayıttan sonra stok: ${current} adet (değişmeyecek)`;
  if (type === 'out' && quantity > currentStock) {
    return `Kayıttan sonra stok: ${current} adet (mevcut stoktan fazla çıkış yapılamaz)`;
  }
  const next = type === 'in' ? currentStock + quantity : currentStock - quantity;
  const verb = type === 'in' ? 'çıkacak' : 'inecek';
  return `Kayıttan sonra stok: ${current} adetten ${formatNumber(next)} adede ${verb}`;
}

const quantityLabels: Record<ManualMovementType, string> = {
  in: 'Gelen adet',
  out: 'Çıkan adet',
};

/** Ürünün teslim beklenen satın alma siparişi varsa tedarikçi malının sipariş üzerinden teslim alınması önerilir. */
function OpenPurchaseOrderNotice({ productId, onNavigate }: { productId: number; onNavigate: () => void }) {
  const { data } = useOpenPurchaseOrdersForProduct(productId);
  const oldest = data?.orders[0];
  if (!oldest) return null;
  const others = data.total - 1;
  return (
    <Alert
      type="info"
      showIcon
      style={{ marginBottom: 16 }}
      message={
        <>
          Bu ürün için bekleyen {oldest.code} siparişi var
          {others > 0 ? ` (+${formatNumber(others)} sipariş daha)` : ''}. Tedarikçiden gelen malı Satın Alma Siparişleri
          sayfasından teslim almanız önerilir.
        </>
      }
      action={
        <Link to={`/purchase-orders/${oldest.id}`} onClick={onNavigate}>
          Siparişi aç
        </Link>
      }
    />
  );
}

export function StockMovementModal({ product, initialType = 'in', ...rest }: StockMovementModalProps) {
  if (!product) return null;
  // Her açılışta form ve önizleme sıfırdan kurulur.
  return <MovementDialog key={`${product.id}-${initialType}`} product={product} initialType={initialType} {...rest} />;
}

function MovementDialog({
  product,
  initialType,
  initialQuantity,
  onClose,
  onSaved,
}: Omit<StockMovementModalProps, 'product' | 'initialType'> & {
  product: MovementProduct;
  initialType: ManualMovementType;
}) {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [form] = Form.useForm<MovementForm>();
  // Sunucu farklı bir güncel stok bildirirse (başka bir işlem araya girdiyse) önizleme onunla hesaplanır.
  const [currentStock, setCurrentStock] = useState(product.stock);
  const type = Form.useWatch('movement_type', form) ?? initialType;
  const quantity = Form.useWatch('quantity', form) ?? 0;

  const newStock = type === 'in' ? currentStock + quantity : currentStock - quantity;
  const preview = movementPreviewText(type, currentStock, quantity);
  // Kritik: 0 < stok < eşik; stok 0'a inerse ürün kritik değil, tükenmiş sayılır.
  const statusAfter =
    type === 'out' && quantity > 0 && newStock >= 0 ? getStockStatus(newStock, product.critical_threshold) : null;
  const warning =
    statusAfter === 'out_of_stock'
      ? 'İşlem sonrası ürün tükenecek.'
      : statusAfter === 'critical'
        ? 'İşlem sonrası ürün kritik stoka düşecek.'
        : null;

  const save = useApiMutation({
    mutationFn: async (values: MovementForm) =>
      (
        await api.post<StockMovementResult>('/stock/movements', {
          product_id: product.id,
          movement_type: values.movement_type,
          quantity: values.quantity,
          description: values.description?.trim() || null,
        })
      ).data,
    successMessage: movementResultMessage,
    onSuccess: (data) => {
      invalidateStock(queryClient);
      onSaved?.(data);
      onClose();
    },
    onError: (err) => {
      if (!(err instanceof ApiError && err.code === 'INSUFFICIENT_STOCK')) return;
      const available = availableFromDetails(err.details);
      if (available !== undefined) setCurrentStock(available);
      form.setFields([{ name: 'quantity', errors: [err.message] }]);
      return true;
    },
  });

  return (
    <Modal
      open
      title={movementTypeTitles[type]}
      width={480}
      okText="Kaydet"
      cancelText="Vazgeç"
      confirmLoading={save.isPending}
      onOk={() => form.submit()}
      onCancel={onClose}
      destroyOnHidden
    >
      <Space align="start" size={12} style={{ marginBottom: 16 }}>
        <ProductThumb product={product} size={48} />
        <div>
          <Typography.Text strong>{product.name}</Typography.Text>
          <br />
          <Typography.Text type="secondary">
            {product.sku} · Mevcut stok: {formatNumber(currentStock)}
          </Typography.Text>
        </div>
      </Space>

      {type === 'in' ? <OpenPurchaseOrderNotice productId={product.id} onNavigate={onClose} /> : null}

      <Form
        form={form}
        layout="vertical"
        requiredMark={false}
        onFinish={save.run}
        initialValues={{ movement_type: initialType, quantity: initialQuantity }}
      >
        <Form.Item name="movement_type" label="İşlem Türü">
          <Segmented
            block
            className={`movement-type-switch movement-type-switch--${type}`}
            options={[
              { label: 'Giriş', value: 'in' },
              { label: 'Çıkış', value: 'out' },
            ]}
          />
        </Form.Item>
        <Form.Item
          name="quantity"
          label={quantityLabels[type]}
          extra="Yeni toplamı değil, gelen ya da çıkan adedi yazın"
          dependencies={['movement_type']}
          rules={[
            { required: true, message: 'Miktar zorunludur.' },
            { type: 'number', min: 1, message: 'Miktar 0’dan büyük olmalıdır.' },
            {
              type: 'number',
              max: MAX_QUANTITY,
              message: `Miktar en fazla ${formatNumber(MAX_QUANTITY)} olabilir.`,
            },
            {
              validator: (_, value?: number) =>
                type === 'out' && value && value > currentStock
                  ? Promise.reject(new Error(`Yetersiz stok. Mevcut: ${currentStock}.`))
                  : Promise.resolve(),
            },
          ]}
        >
          <InputNumber min={1} precision={0} style={{ width: '100%' }} autoFocus placeholder="Miktar girin" />
        </Form.Item>
        <Form.Item
          name="description"
          dependencies={['movement_type']}
          label={type === 'out' ? 'Açıklama' : 'Açıklama (isteğe bağlı)'}
          rules={[
            { max: 500, message: 'Açıklama en fazla 500 karakter olabilir.' },
            {
              validator: (_, value?: string) =>
                type === 'out' && (value?.trim().length ?? 0) < 3
                  ? Promise.reject(new Error('Çıkış işlemlerinde açıklama zorunludur.'))
                  : Promise.resolve(),
            },
          ]}
        >
          <Input.TextArea
            rows={2}
            placeholder={type === 'out' ? 'Örn: Sayım farkı, fire' : 'Örn: Tedarikçi teslimatı – irsaliye 1024'}
          />
        </Form.Item>
      </Form>

      <Typography.Paragraph className="movement-preview" strong style={{ marginBottom: 8 }} aria-live="polite">
        {preview}
      </Typography.Paragraph>
      {warning ? <Alert type="warning" showIcon message={warning} style={{ marginBottom: 8 }} /> : null}
      <Typography.Text type="secondary">İşlemi yapan: {user?.full_name}</Typography.Text>
    </Modal>
  );
}
