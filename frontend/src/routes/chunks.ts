// Sayfa parçalarını indiren dinamik içe aktarmalar; testler hangi parçanın istendiğini buradan izler.
export const loadAdminPages = () => import('./adminPages');
export const loadShopPages = () => import('./shopPages');
export const loadAuthPages = () => import('./authPages');
export const loadAccountPages = () => import('./accountPages');
// Grafik kütüphanesi yalnızca dashboard ve raporlar açılınca yüklenir.
export const loadDashboardPage = () => import('@/pages/dashboard/DashboardPage');
export const loadReportsPage = () => import('@/pages/reports/ReportsPage');
