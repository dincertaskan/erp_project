import { screen, waitFor } from '@testing-library/react';
import { Outlet } from 'react-router-dom';
import { vi } from 'vitest';
import type { CurrentUser } from '@/api/types';
import type { AuthContextValue } from '@/auth/context';
import { renderRoutes } from '@/test/render';
import type { UserRole } from '@/utils/labels';

// Parça modülleri yer tutucularla değiştirilir; her dinamik içe aktarma bir casus fonksiyondur.
const loaded = vi.hoisted(() => ({
  admin: vi.fn(),
  shop: vi.fn(),
  auth: vi.fn(),
  account: vi.fn(),
  dashboard: vi.fn(),
  reports: vi.fn(),
}));
vi.mock('./chunks', () => ({
  loadAdminPages: loaded.admin,
  loadShopPages: loaded.shop,
  loadAuthPages: loaded.auth,
  loadAccountPages: loaded.account,
  loadDashboardPage: loaded.dashboard,
  loadReportsPage: loaded.reports,
}));

const Layout = () => <Outlet />;
const page = (text: string) => () => <div>{text}</div>;
const adminModule = {
  AdminLayout: Layout,
  ...Object.fromEntries(
    [
      'AuditLogsPage',
      'CategoriesPage',
      'CustomerDetailPage',
      'CustomersPage',
      'NewOrderPage',
      'OrderDetailPage',
      'OrdersPage',
      'ProductDetailPage',
      'ProductsPage',
      'PurchaseOrderDetailPage',
      'PurchaseOrdersPage',
      'SuppliersPage',
      'CriticalStockPage',
      'StockCountDetailPage',
      'StockCountsPage',
      'StockMovementsPage',
      'StockPage',
      'UsersPage',
    ].map((name) => [name, page('Yönetim sayfası')]),
  ),
};
const shopModule = {
  ShopLayout: Layout,
  ...Object.fromEntries(
    ['CartPage', 'MyOrderDetailPage', 'MyOrdersPage', 'ShopCatalogPage', 'ShopProductPage'].map((name) => [
      name,
      page('Mağaza sayfası'),
    ]),
  ),
};

const auth: AuthContextValue = {
  user: null,
  isLoading: false,
  sessionExpired: false,
  signedOut: false,
  login: vi.fn(),
  logout: vi.fn(),
};
vi.mock('@/auth/useAuth', () => ({ useAuth: () => auth }));

function signIn(role: UserRole | null) {
  auth.user = role === null ? null : ({ id: 1, role, full_name: 'Test', email: 't@example.com' } as CurrentUser);
}

async function visit(path: string) {
  const { routes } = await import('./router');
  const { router } = renderRoutes(routes, path);
  await waitFor(() => expect(router.state.navigation.state).toBe('idle'));
  return router;
}

beforeEach(() => {
  // Yönlendirici her testte yeniden yüklenir; önceki testte çözülmüş React.lazy bileşenleri taşınmaz.
  vi.resetModules();
  Object.values(loaded).forEach((spy) => spy.mockReset());
  loaded.admin.mockResolvedValue(adminModule);
  loaded.shop.mockResolvedValue(shopModule);
  loaded.auth.mockResolvedValue({ LoginPage: page('Giriş ekranı'), RegisterPage: page('Kayıt ekranı') });
  loaded.account.mockResolvedValue({ RoleLayout: Layout, ProfilePage: page('Profil'), ChangePasswordPage: page('') });
  loaded.dashboard.mockResolvedValue({ DashboardPage: page('Dashboard') });
  loaded.reports.mockResolvedValue({ ReportsPage: page('Raporlar') });
});

describe('route chunks are requested only after the guard allows them', () => {
  it.each(['/dashboard', '/products', '/orders/41', '/users'])(
    'redirects an anonymous visitor from %s to login without loading the admin chunk',
    async (path) => {
      signIn(null);

      const router = await visit(path);

      expect(await screen.findByText('Giriş ekranı')).toBeInTheDocument();
      expect(router.state.location.pathname).toBe('/login');
      expect(router.state.location.search).toBe(`?redirect=${encodeURIComponent(path)}`);
      expect(loaded.admin).not.toHaveBeenCalled();
      expect(loaded.dashboard).not.toHaveBeenCalled();
    },
  );

  it.each(['/dashboard', '/stock'])('sends a customer from %s to 403 without loading the admin chunk', async (path) => {
    signIn('customer');

    const router = await visit(path);

    await waitFor(() => expect(router.state.location.pathname).toBe('/403'));
    expect(loaded.admin).not.toHaveBeenCalled();
    expect(loaded.dashboard).not.toHaveBeenCalled();
  });

  it('keeps warehouse staff off the admin-only dashboard chunk', async () => {
    signIn('warehouse');

    const router = await visit('/dashboard');

    await waitFor(() => expect(router.state.location.pathname).toBe('/403'));
    expect(loaded.dashboard).not.toHaveBeenCalled();
  });

  it('sends staff from a shop page to 403 without loading the shop chunk', async () => {
    signIn('admin');

    const router = await visit('/shop');

    await waitFor(() => expect(router.state.location.pathname).toBe('/403'));
    expect(loaded.shop).not.toHaveBeenCalled();
  });

  it('does not load the account chunk for anonymous visitors', async () => {
    signIn(null);

    const router = await visit('/profile');

    await waitFor(() => expect(router.state.location.pathname).toBe('/login'));
    expect(loaded.account).not.toHaveBeenCalled();
  });

  it('loads the admin chunk once an admin opens the dashboard', async () => {
    signIn('admin');

    await visit('/dashboard');

    expect(await screen.findByText('Dashboard')).toBeInTheDocument();
    expect(loaded.admin).toHaveBeenCalled();
    expect(loaded.dashboard).toHaveBeenCalled();
  });
});
