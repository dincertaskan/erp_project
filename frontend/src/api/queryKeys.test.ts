import { queryKeys } from './queryKeys';

describe('queryKeys', () => {
  it('preserves order query keys', () => {
    expect(queryKeys.orders.all).toEqual(['orders']);
    expect(queryKeys.orders.detail('42')).toEqual(['orders', '42']);
    expect(queryKeys.orders.recent()).toEqual(['orders', 'recent']);
  });

  it('preserves product and customer detail keys', () => {
    expect(queryKeys.products.detail('12')).toEqual(['products', '12']);
    expect(queryKeys.customers.detail('5')).toEqual(['customers', '5']);
  });

  it('preserves category filters', () => {
    expect(queryKeys.categories.list(true)).toEqual(['categories', 'active']);
    expect(queryKeys.categories.list(false)).toEqual(['categories', 'all']);
  });

  it('preserves dashboard query keys', () => {
    expect(queryKeys.dashboard.summary()).toEqual(['dashboard', 'summary']);
    expect(queryKeys.dashboard.trend('month')).toEqual(['dashboard', 'trend', 'month']);
  });

  it('preserves customer order query keys', () => {
    expect(queryKeys.me.orders.all).toEqual(['me', 'orders']);
    expect(queryKeys.me.orders.detail('10')).toEqual(['me', 'orders', 'detail', '10']);
  });

  it('normalizes stock count IDs', () => {
    expect(queryKeys.stockCounts.detail(7)).toEqual(queryKeys.stockCounts.detail('7'));
  });

  it('supports nullable stock count search terms', () => {
    expect(queryKeys.stockCounts.products(null)).toEqual(['stock-count-products', null]);
  });

  it('preserves authentication query key', () => {
    expect(queryKeys.auth.me).toEqual(['auth', 'me']);
  });

  it('preserves catalog product invalidation prefix', () => {
    expect(queryKeys.catalog.product('3').slice(0, 2)).toEqual(queryKeys.catalog.productPrefix);
  });

  it('nests also-bought suggestions under their product', () => {
    expect(queryKeys.catalog.alsoBought('3').slice(0, 3)).toEqual(queryKeys.catalog.product('3'));
  });
});
