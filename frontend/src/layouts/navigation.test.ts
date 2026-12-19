import { adminNavigation, navigationForRole, selectedMenuKey, type NavGroup } from './navigation';

const paths = (groups: NavGroup[]): string[] => groups.flatMap((group) => group.items.map((item) => item.path));

describe('navigationForRole', () => {
  it('shows every module to admins', () => {
    expect(paths(navigationForRole(adminNavigation, 'admin'))).toEqual(
      expect.arrayContaining([
        '/dashboard',
        '/assistant',
        '/categories',
        '/customers',
        '/reports',
        '/users',
        '/stock/critical',
      ]),
    );
  });

  it('limits warehouse staff to products, stock, purchasing and orders', () => {
    expect(paths(navigationForRole(adminNavigation, 'warehouse'))).toEqual([
      '/assistant',
      '/products',
      '/stock',
      '/stock/movements',
      '/stock/critical',
      '/stock/counts',
      '/purchase-orders',
      '/suppliers',
      '/orders',
    ]);
  });

  it('hides groups left without items', () => {
    expect(navigationForRole(adminNavigation, 'warehouse').map((group) => group.key)).toEqual([
      'general',
      'catalog',
      'stock',
      'purchasing',
      'sales',
    ]);
  });
});

describe('group titles by role', () => {
  const titleOf = (role: 'admin' | 'warehouse', key: string) =>
    navigationForRole(adminNavigation, role).find((group) => group.key === key)?.title;

  it('shows orders under "Sevkiyat" for warehouse staff without changing the items', () => {
    expect(titleOf('warehouse', 'sales')).toBe('Sevkiyat');
    expect(
      navigationForRole(adminNavigation, 'warehouse')
        .find((group) => group.key === 'sales')
        ?.items.map((item) => item.path),
    ).toEqual(['/orders']);
  });

  it('keeps the "Satış" title for admins', () => {
    expect(titleOf('admin', 'sales')).toBe('Satış');
    expect(titleOf('admin', 'stock')).toBe('Stok');
  });
});

describe('selectedMenuKey', () => {
  it('picks the longest matching menu path', () => {
    expect(selectedMenuKey(adminNavigation, '/stock/movements')).toBe('/stock/movements');
    expect(selectedMenuKey(adminNavigation, '/stock')).toBe('/stock');
    expect(selectedMenuKey(adminNavigation, '/products/12')).toBe('/products');
    expect(selectedMenuKey(adminNavigation, '/profile')).toBeUndefined();
  });
});
