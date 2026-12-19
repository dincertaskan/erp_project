import { CATEGORY_IMAGE_SLUGS } from './categoryImageSlugs';

const BASE = '/kategori-gorselleri/';

/** Kategorisinin fotoğrafı da bulunmayan ürünlerde gösterilen genel ürün fotoğrafı. */
export const GENERIC_PRODUCT_IMAGE = `${BASE}genel.webp`;

const TURKISH: Record<string, string> = {
  ç: 'c',
  ğ: 'g',
  ı: 'i',
  ö: 'o',
  ş: 's',
  ü: 'u',
  Ç: 'c',
  Ğ: 'g',
  İ: 'i',
  Ö: 'o',
  Ş: 's',
  Ü: 'u',
};

/** Kategori adından dosya adı: "Ev Tekstili" -> "ev-tekstili". */
export function categorySlug(name: string): string {
  return name
    .replace(/[çğıöşüÇĞİÖŞÜ]/g, (ch) => TURKISH[ch])
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

/** Kategorinin temsilî fotoğrafı; fotoğrafı olmayan kategoride genel ürün fotoğrafı. */
export function categoryImage(categoryName: string | null | undefined): string {
  const slug = categoryName ? categorySlug(categoryName) : '';
  return CATEGORY_IMAGE_SLUGS.has(slug) ? `${BASE}${slug}.webp` : GENERIC_PRODUCT_IMAGE;
}

/** Gösterilecek görsel: ürünün kendi görseli, yoksa kategorisinin fotoğrafı, o da yoksa genel ürün fotoğrafı. */
export function productImageSrc(imageUrl: string | null | undefined, categoryName: string | null | undefined): string {
  return imageUrl || categoryImage(categoryName);
}
