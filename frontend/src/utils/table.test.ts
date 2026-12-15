import { describe, expect, it } from 'vitest';
import { paginationTotal, tablePagination, tablePaginationOf } from './table';

describe('table pagination', () => {
  it('formats the total with Turkish thousands separators and a unit', () => {
    expect(paginationTotal('ürün')(32965, [81, 100])).toBe('81–100 / 32.965 ürün');
  });

  it('uses "kayıt" by default and fewer page buttons', () => {
    expect(tablePagination.showTotal?.(1500, [1, 20])).toBe('1–20 / 1.500 kayıt');
    expect(tablePagination.showLessItems).toBe(true);
    expect(tablePagination.itemRender?.(1649, 'page', null)).toBe('1.649');
  });

  it('keeps the shared settings when a unit is given', () => {
    const config = tablePaginationOf('sipariş');
    expect(config.pageSizeOptions).toEqual([20, 50, 100]);
    expect(config.showTotal?.(48, [1, 20])).toBe('1–20 / 48 sipariş');
  });
});
