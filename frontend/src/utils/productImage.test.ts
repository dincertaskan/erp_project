import { describe, expect, it } from 'vitest';
import { CATEGORY_IMAGE_SLUGS } from './categoryImageSlugs';
import { categoryImage, categorySlug, GENERIC_PRODUCT_IMAGE, productImageSrc } from './productImage';

describe('categorySlug', () => {
  it.each([
    ['Elektronik', 'elektronik'],
    ['Ayakkabı', 'ayakkabi'],
    ['Ev Tekstili', 'ev-tekstili'],
    ['Çocuk Giyim & Oyuncak', 'cocuk-giyim-oyuncak'],
    ['İŞ GÜVENLİĞİ', 'is-guvenligi'],
  ])('maps %s to %s', (name, slug) => {
    expect(categorySlug(name)).toBe(slug);
  });
});

describe('categoryImage', () => {
  it('uses the photo of a known category', () => {
    expect(categoryImage('Aydınlatma')).toBe('/kategori-gorselleri/aydinlatma.webp');
  });

  it.each([['Bilinmeyen Kategori'], [null], [undefined], ['']])('falls back to the generic photo for %s', (name) => {
    expect(categoryImage(name)).toBe(GENERIC_PRODUCT_IMAGE);
  });

  it('ships the generic photo', () => {
    expect(CATEGORY_IMAGE_SLUGS.has('genel')).toBe(true);
  });
});

describe('productImageSrc', () => {
  it('prefers the product image', () => {
    expect(productImageSrc('https://example.com/a.jpg', 'Elektronik')).toBe('https://example.com/a.jpg');
  });

  it.each([[null], [undefined], ['']])('uses the category photo when the product image is %s', (url) => {
    expect(productImageSrc(url, 'Elektronik')).toBe('/kategori-gorselleri/elektronik.webp');
  });
});
