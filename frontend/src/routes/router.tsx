import { lazy, Suspense, type ComponentType } from 'react';
import { createBrowserRouter, Outlet, type RouteObject } from 'react-router-dom';
import { FullPageSpinner, HomeRedirect, PublicOnly, RequireAuth } from '@/auth/guards';
import { ADMIN_ONLY, CUSTOMER_ONLY, STAFF_ROLES } from '@/auth/roles';
import { ErrorPage } from '@/pages/errors/ErrorPage';
import { RouteError } from '@/pages/errors/RouteError';

import {
  loadAccountPages,
  loadAdminPages,
  loadAuthPages,
  loadDashboardPage,
  loadReportsPage,
  loadShopPages,
} from './chunks';

type PageModule = Record<string, ComponentType>;

/**
 * Sayfalar rol gruplarına göre ayrı parçalarda, ilk ihtiyaç duyulduğunda yüklenir:
 * müşteri yönetim ekranlarını, personel mağazayı indirmez.
 *
 * Yönlendiricinin `lazy` alanı kullanılmaz: veri yönlendiricisi eşleşen tüm rotaların `lazy`
 * fonksiyonlarını, üstteki koruyucu (RequireAuth) çizilmeden ve üst rotaların loader'larıyla
 * paralel olarak çağırır. Bu yüzden giriş yapmamış bir ziyaretçi bile yönetim parçasını indirirdi.
 * Bileşen düzeyinde React.lazy ile parça ancak koruyucu izin verip sayfayı çizdiğinde istenir.
 * Parça yüklenemezse hata kök rotadaki RouteError'da yakalanır.
 */
function lazyPage<M extends PageModule>(load: () => Promise<M>, name: keyof M & string) {
  const Page = lazy<ComponentType>(async () => ({ default: (await load())[name] }));
  return (
    <Suspense fallback={<FullPageSpinner />}>
      <Page />
    </Suspense>
  );
}

const appRoutes: RouteObject[] = [
  { path: '/', element: <HomeRedirect /> },
  {
    element: (
      <PublicOnly>
        <Outlet />
      </PublicOnly>
    ),
    children: [
      { path: '/login', element: lazyPage(loadAuthPages, 'LoginPage') },
      { path: '/register', element: lazyPage(loadAuthPages, 'RegisterPage') },
    ],
  },
  {
    element: (
      <RequireAuth roles={STAFF_ROLES}>
        <Outlet />
      </RequireAuth>
    ),
    children: [
      // Yazdırılabilir toplama listesi menüsüz açılır (PBI-56).
      { path: '/orders/pick-list', element: lazyPage(loadAdminPages, 'PickListPage') },
      {
        element: lazyPage(loadAdminPages, 'AdminLayout'),
        children: [
          { path: '/products', element: lazyPage(loadAdminPages, 'ProductsPage') },
          { path: '/products/:id', element: lazyPage(loadAdminPages, 'ProductDetailPage') },
          { path: '/stock', element: lazyPage(loadAdminPages, 'StockPage') },
          { path: '/stock/movements', element: lazyPage(loadAdminPages, 'StockMovementsPage') },
          { path: '/stock/critical', element: lazyPage(loadAdminPages, 'CriticalStockPage') },
          { path: '/stock/counts', element: lazyPage(loadAdminPages, 'StockCountsPage') },
          { path: '/stock/counts/:id', element: lazyPage(loadAdminPages, 'StockCountDetailPage') },
          { path: '/orders', element: lazyPage(loadAdminPages, 'OrdersPage') },
          { path: '/orders/:id', element: lazyPage(loadAdminPages, 'OrderDetailPage') },
          { path: '/purchase-orders', element: lazyPage(loadAdminPages, 'PurchaseOrdersPage') },
          { path: '/purchase-orders/:id', element: lazyPage(loadAdminPages, 'PurchaseOrderDetailPage') },
          { path: '/suppliers', element: lazyPage(loadAdminPages, 'SuppliersPage') },
          { path: '/assistant', element: lazyPage(loadAdminPages, 'AssistantPage') },
          {
            element: (
              <RequireAuth roles={ADMIN_ONLY}>
                <Outlet />
              </RequireAuth>
            ),
            children: [
              { path: '/dashboard', element: lazyPage(loadDashboardPage, 'DashboardPage') },
              { path: '/categories', element: lazyPage(loadAdminPages, 'CategoriesPage') },
              { path: '/stock/recommendations', element: lazyPage(loadAdminPages, 'StockRecommendationsPage') },
              { path: '/orders/new', element: lazyPage(loadAdminPages, 'NewOrderPage') },
              { path: '/customers', element: lazyPage(loadAdminPages, 'CustomersPage') },
              { path: '/customers/:id', element: lazyPage(loadAdminPages, 'CustomerDetailPage') },
              { path: '/reports', element: lazyPage(loadReportsPage, 'ReportsPage') },
              { path: '/users', element: lazyPage(loadAdminPages, 'UsersPage') },
              { path: '/audit-logs', element: lazyPage(loadAdminPages, 'AuditLogsPage') },
            ],
          },
        ],
      },
    ],
  },
  {
    element: (
      <RequireAuth roles={CUSTOMER_ONLY}>
        <Outlet />
      </RequireAuth>
    ),
    children: [
      {
        element: lazyPage(loadShopPages, 'ShopLayout'),
        children: [
          { path: '/shop', element: lazyPage(loadShopPages, 'ShopCatalogPage') },
          { path: '/shop/products/:id', element: lazyPage(loadShopPages, 'ShopProductPage') },
          { path: '/shop/cart', element: lazyPage(loadShopPages, 'CartPage') },
          { path: '/shop/orders', element: lazyPage(loadShopPages, 'MyOrdersPage') },
          { path: '/shop/orders/:id', element: lazyPage(loadShopPages, 'MyOrderDetailPage') },
        ],
      },
    ],
  },
  {
    element: (
      <RequireAuth>
        <Outlet />
      </RequireAuth>
    ),
    children: [
      {
        element: lazyPage(loadAccountPages, 'RoleLayout'),
        children: [
          { path: '/profile', element: lazyPage(loadAccountPages, 'ProfilePage') },
          { path: '/profile/password', element: lazyPage(loadAccountPages, 'ChangePasswordPage') },
        ],
      },
    ],
  },
  { path: '/403', element: <ErrorPage status={403} /> },
  { path: '*', element: <ErrorPage status={404} /> },
];

// Yüklenemeyen sayfalar (ör. geç yüklenen parça) tek bir Türkçe hata ekranında yakalanır.
export const routes: RouteObject[] = [{ errorElement: <RouteError />, children: appRoutes }];

export const router = createBrowserRouter(routes);
