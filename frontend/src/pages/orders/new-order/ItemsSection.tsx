import { PlusOutlined } from '@ant-design/icons';
import { Alert, Button, Card, InputNumber, Select, Space } from 'antd';
import { useState } from 'react';
import { formatNumber } from '@/utils/format';
import { LinesTable } from './LinesTable';
import { clampQuantity, MAX_QUANTITY, type Line } from './shared';
import { loadProducts, useRemoteOptions } from './useRemoteOptions';

interface ItemsSectionProps {
  lines: Line[];
  onLinesChange: (update: (current: Line[]) => Line[]) => void;
  /** Sipariş gönderilirken bulunan kalem hatası (ör. hiç ürün eklenmemiş) */
  error: string | null;
}

/** Yeni Sipariş · Ürünler: ürün arayıp adetle eklenir; aynı ürün yeniden eklenirse adedi artar. */
export function ItemsSection({ lines, onLinesChange, error }: ItemsSectionProps) {
  const products = useRemoteOptions('products', loadProducts);
  const [pickedProductId, setPickedProductId] = useState<number>();
  const [pickedQuantity, setPickedQuantity] = useState<number>(1);

  const addLine = () => {
    const product = products.options.find((p) => p.id === pickedProductId);
    if (!product || pickedQuantity < 1) return;
    onLinesChange((current) => {
      const existing = current.find((line) => line.product.id === product.id);
      if (existing) {
        return current.map((line) =>
          line.product.id === product.id ? { ...line, quantity: clampQuantity(line.quantity + pickedQuantity) } : line,
        );
      }
      return [...current, { product, quantity: clampQuantity(pickedQuantity) }];
    });
    setPickedProductId(undefined);
    setPickedQuantity(1);
  };

  const updateQuantity = (productId: number, quantity: number | null) =>
    onLinesChange((current) =>
      current.map((line) => (line.product.id === productId ? { ...line, quantity: clampQuantity(quantity) } : line)),
    );

  const remove = (productId: number) => onLinesChange((current) => current.filter((l) => l.product.id !== productId));

  return (
    <Card title="Ürünler">
      <Space.Compact style={{ width: '100%', marginBottom: 16 }}>
        <Select
          showSearch
          style={{ flex: 1 }}
          placeholder="Ürün adı veya ürün kodu (SKU) ile arayın"
          filterOption={false}
          value={pickedProductId}
          loading={products.loading}
          onSearch={products.search}
          onFocus={() => products.options.length === 0 && products.search('')}
          onChange={setPickedProductId}
          notFoundContent="Ürün bulunamadı"
          options={products.options.map((p) => ({
            value: p.id,
            label: `${p.sku} · ${p.name} · Stok: ${formatNumber(p.stock)}`,
          }))}
        />
        <InputNumber
          min={1}
          max={MAX_QUANTITY}
          precision={0}
          value={pickedQuantity}
          onChange={(value) => setPickedQuantity(value ?? 1)}
          style={{ width: 100 }}
          aria-label="Adet"
        />
        <Button icon={<PlusOutlined />} onClick={addLine} disabled={!pickedProductId}>
          Ekle
        </Button>
      </Space.Compact>
      {error ? <Alert type="error" showIcon message={error} style={{ marginBottom: 16 }} /> : null}
      <LinesTable lines={lines} onQuantityChange={updateQuantity} onRemove={remove} />
    </Card>
  );
}
