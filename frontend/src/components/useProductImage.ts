import { useState } from 'react';
import { categoryImage, GENERIC_PRODUCT_IMAGE, productImageSrc } from '@/utils/productImage';

/** Görselin hangi ürün ve kategoriye ait olduğu; kategori adı ya nesne ya da düz alan olarak gelir. */
export interface ProductImageSource {
  name: string;
  image_url?: string | null;
  category?: { name: string } | null;
  category_name?: string | null;
}

export function categoryNameOf(product: ProductImageSource): string | null {
  return product.category?.name ?? product.category_name ?? null;
}

/**
 * Gösterilecek görsel adresi: sırasıyla ürünün kendi görseli, kategori fotoğrafı, genel ürün fotoğrafı.
 * Yüklenemeyen adres atlanır; böylece hiçbir üründe boş yer tutucu kalmaz.
 */
export function useProductImage(product: ProductImageSource): { src: string; onError: () => void } {
  const [failed, setFailed] = useState<readonly string[]>([]);
  const categoryName = categoryNameOf(product);
  const candidates = [
    productImageSrc(product.image_url, categoryName),
    categoryImage(categoryName),
    GENERIC_PRODUCT_IMAGE,
  ];
  const src = candidates.find((candidate) => !failed.includes(candidate)) ?? GENERIC_PRODUCT_IMAGE;
  return { src, onError: () => setFailed((list) => (list.includes(src) ? list : [...list, src])) };
}
