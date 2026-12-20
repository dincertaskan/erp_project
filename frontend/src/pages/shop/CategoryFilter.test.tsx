import { fireEvent, render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import type { CatalogCategory } from '@/api/shop';
import { CategoryFilter } from './CategoryFilter';

/** 12 kategori; ürün sayısı ada göre değil, karışık sırada */
const counts: [string, number][] = [
  ['Ayakkabı', 173],
  ['Bahçe', 753],
  ['Bebek', 919],
  ['Bilgisayar Aksesuarları', 1639],
  ['Çiçek', 14],
  ['Diğer', 610],
  ['Ev Gereçleri', 2335],
  ['Evcil Hayvan', 719],
  ['Oyuncak', 1411],
  ['Parfümeri', 868],
  ['Saat ve Hediyelik', 1329],
  ['Spor ve Outdoor', 2867],
];
const categories: CatalogCategory[] = counts.map(([name, product_count], index) => ({
  id: index + 1,
  name,
  color: '#6366F1',
  product_count,
}));

const optionNames = () =>
  screen
    .getAllByRole('radio')
    .map((radio) => radio.closest('label')?.textContent?.replace(/\s*\([\d.]+\)$/, ''))
    .filter((name) => name !== 'Tümü');

function setup(value?: number) {
  const onChange = vi.fn();
  render(<CategoryFilter categories={categories} value={value} onChange={onChange} />);
  return onChange;
}

describe('CategoryFilter', () => {
  it('shows the 8 categories with the most products first and expands to all of them', () => {
    setup();

    expect(optionNames()).toEqual([
      'Spor ve Outdoor',
      'Ev Gereçleri',
      'Bilgisayar Aksesuarları',
      'Oyuncak',
      'Saat ve Hediyelik',
      'Bebek',
      'Parfümeri',
      'Bahçe',
    ]);

    const toggle = screen.getByRole('button', { name: 'Tüm kategoriler (12)' });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(toggle);
    expect(optionNames()).toHaveLength(12);
    expect(optionNames().slice(-4)).toEqual(['Evcil Hayvan', 'Diğer', 'Ayakkabı', 'Çiçek']);

    fireEvent.click(screen.getByRole('button', { name: 'Daha az göster' }));
    expect(optionNames()).toHaveLength(8);
  });

  it('searches in all categories, ignoring Turkish letter case', () => {
    setup();

    fireEvent.change(screen.getByRole('textbox', { name: 'Kategori ara' }), { target: { value: 'ÇİÇ' } });
    expect(optionNames()).toEqual(['Çiçek']);
    expect(screen.queryByRole('button', { name: /Tüm kategoriler/ })).not.toBeInTheDocument();

    fireEvent.change(screen.getByRole('textbox', { name: 'Kategori ara' }), { target: { value: 'zzz' } });
    expect(optionNames()).toEqual([]);
    expect(screen.getByText('Eşleşen kategori yok.')).toBeInTheDocument();
  });

  it('keeps the selected category visible outside the top 8 and while searching', () => {
    setup(5);

    expect(optionNames()).toHaveLength(9);
    expect(screen.getByRole('radio', { name: /Çiçek/ })).toBeChecked();

    fireEvent.change(screen.getByRole('textbox', { name: 'Kategori ara' }), { target: { value: 'oyun' } });
    expect(optionNames()).toEqual(['Oyuncak', 'Çiçek']);
  });

  it('reports the chosen category and "Tümü" as no category', () => {
    const onChange = setup(5);

    fireEvent.click(screen.getByRole('radio', { name: /Bebek/ }));
    expect(onChange).toHaveBeenLastCalledWith(3);
    fireEvent.click(screen.getByRole('radio', { name: 'Tümü' }));
    expect(onChange).toHaveBeenLastCalledWith(undefined);
  });
});
