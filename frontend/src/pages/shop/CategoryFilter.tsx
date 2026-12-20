import type { CatalogCategory } from '@/api/shop';
import { formatNumber } from '@/utils/format';
import { SearchOutlined } from '@ant-design/icons';
import { Button, Input, Radio, Typography } from 'antd';
import { useState } from 'react';

/** Daraltılmış listede gösterilen kategori sayısı (en çok ürünü olanlar) */
export const TOP_CATEGORY_COUNT = 8;

const normalize = (text: string) => text.toLocaleLowerCase('tr');

/** Ürün sayısına göre azalan, eşitlikte ada göre sıralı kategoriler */
function byProductCount(categories: CatalogCategory[]): CatalogCategory[] {
  return [...categories].sort((a, b) => b.product_count - a.product_count || a.name.localeCompare(b.name, 'tr'));
}

/**
 * Mağaza kategori filtresi: önce en çok ürünü olan 8 kategori, altında "Tüm kategoriler (N)" bağlantısı.
 * Arama kutusu tüm kategoriler içinde arar. Seçili kategori daraltılmış listede ya da aramada eşleşmese de görünür kalır.
 */
export function CategoryFilter({
  categories,
  value,
  onChange,
}: {
  categories: CatalogCategory[];
  value?: number;
  onChange: (categoryId: number | undefined) => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [query, setQuery] = useState('');
  const sorted = byProductCount(categories);
  const term = normalize(query.trim());
  const searching = term !== '';

  let visible = searching
    ? sorted.filter((category) => normalize(category.name).includes(term))
    : expanded
      ? sorted
      : sorted.slice(0, TOP_CATEGORY_COUNT);
  const selected = sorted.find((category) => category.id === value);
  if (selected && !visible.includes(selected)) visible = [...visible, selected];

  return (
    <div>
      <Typography.Text strong>Kategoriler</Typography.Text>
      <Input
        size="small"
        allowClear
        prefix={<SearchOutlined aria-hidden />}
        placeholder="Kategori ara"
        aria-label="Kategori ara"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        style={{ marginTop: 12 }}
      />
      <Radio.Group
        style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 12 }}
        value={value ?? 'all'}
        onChange={(event) => onChange(event.target.value === 'all' ? undefined : (event.target.value as number))}
      >
        <Radio value="all">Tümü</Radio>
        {visible.map((category) => (
          <Radio key={category.id} value={category.id}>
            {category.name} <Typography.Text type="secondary">({formatNumber(category.product_count)})</Typography.Text>
          </Radio>
        ))}
      </Radio.Group>
      {searching && visible.length === 0 ? (
        <Typography.Text type="secondary" style={{ display: 'block', marginTop: 8, fontSize: 13 }}>
          Eşleşen kategori yok.
        </Typography.Text>
      ) : null}
      {!searching && sorted.length > TOP_CATEGORY_COUNT ? (
        <Button
          type="link"
          size="small"
          aria-expanded={expanded}
          onClick={() => setExpanded(!expanded)}
          style={{ padding: 0, marginTop: 8 }}
        >
          {expanded ? 'Daha az göster' : `Tüm kategoriler (${formatNumber(sorted.length)})`}
        </Button>
      ) : null}
    </div>
  );
}
