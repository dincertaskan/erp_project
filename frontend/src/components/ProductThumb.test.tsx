import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ProductThumb } from './ProductThumb';

describe('ProductThumb', () => {
  it('shows the product image with the product name as alt text, loaded lazily', () => {
    render(
      <ProductThumb
        product={{ name: 'Masa Lambası', image_url: 'https://example.com/lamba.jpg', category: { name: 'Aydınlatma' } }}
      />,
    );

    const image = screen.getByRole('img', { name: 'Masa Lambası' });
    expect(image).toHaveAttribute('src', 'https://example.com/lamba.jpg');
    expect(image).toHaveAttribute('loading', 'lazy');
  });

  it('uses the category photo when the product has no image (flat category name too)', () => {
    render(<ProductThumb product={{ name: 'Masa Lambası', image_url: null, category_name: 'Aydınlatma' }} />);

    expect(screen.getByRole('img', { name: 'Masa Lambası' })).toHaveAttribute(
      'src',
      '/kategori-gorselleri/aydinlatma.webp',
    );
  });

  it('never ends on an empty placeholder: own image, then category, then generic', () => {
    render(
      <ProductThumb
        product={{ name: 'Lamba', image_url: 'https://example.com/x.jpg', category: { name: 'Aydınlatma' } }}
      />,
    );

    fireEvent.error(screen.getByRole('img', { name: 'Lamba' }));
    expect(screen.getByRole('img', { name: 'Lamba' })).toHaveAttribute('src', '/kategori-gorselleri/aydinlatma.webp');
    fireEvent.error(screen.getByRole('img', { name: 'Lamba' }));
    expect(screen.getByRole('img', { name: 'Lamba' })).toHaveAttribute('src', '/kategori-gorselleri/genel.webp');
    fireEvent.error(screen.getByRole('img', { name: 'Lamba' }));
    expect(screen.getByRole('img', { name: 'Lamba' })).toHaveAttribute('src', '/kategori-gorselleri/genel.webp');
  });

  it('uses the generic photo for a product without a known category', () => {
    render(<ProductThumb product={{ name: 'Deneme', image_url: null, category: null }} />);

    expect(screen.getByRole('img', { name: 'Deneme' })).toHaveAttribute('src', '/kategori-gorselleri/genel.webp');
  });
});
