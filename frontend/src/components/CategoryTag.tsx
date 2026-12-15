import { Tag } from 'antd';
import type { CategoryRef } from '@/api/types';
import { categoryTagColors } from '@/utils/categoryColors';
import { useTheme } from '@/hooks/useTheme';

/** Kategori adını kendi rengiyle gösterir (açık zemin, renkli yazı) */
export function CategoryTag({ category }: { category: Pick<CategoryRef, 'name' | 'color'> }) {
  const { resolvedTheme } = useTheme();

  return (
    <Tag
      className="category-tag"
      bordered
      style={{
        ...categoryTagColors(category.color, resolvedTheme === 'dark'),
        marginInlineEnd: 0,
      }}
    >
      {category.name}
    </Tag>
  );
}

export function ColorDot({ color, size = 12 }: { color: string; size?: number }) {
  return (
    <span
      aria-hidden
      style={{ display: 'inline-block', width: size, height: size, borderRadius: '50%', background: color }}
    />
  );
}
