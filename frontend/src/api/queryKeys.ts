export const queryKeys = {
  categories: {
    all: ['categories'] as const,
    list: (activeOnly: boolean) => ['categories', activeOnly ? 'active' : 'all'] as const,
  },

  dashboard: {
    all: ['dashboard'] as const,
    summary: () => ['dashboard', 'summary'] as const,
    trend: (granularity: string) => ['dashboard', 'trend', granularity] as const,
    top: (period: string) => ['dashboard', 'top', period] as const,
  },

  stock: {
    all: ['stock'] as const,
    summary: () => ['stock', 'summary'] as const,
    criticalCount: () => ['stock', 'critical-count'] as const,
    outOfStockCount: () => ['stock', 'out-of-stock-count'] as const,
    criticalTop5: () => ['stock', 'critical', 'top5'] as const,
  },

  customers: {
    all: ['customers'] as const,
    detail: (id: string | undefined) => ['customers', id] as const,
  },

  products: {
    all: ['products'] as const,
    detail: (id: string | undefined) => ['products', id] as const,
  },

  orders: {
    all: ['orders'] as const,
    detail: (id: string | undefined) => ['orders', id] as const,
    recent: () => ['orders', 'recent'] as const,
    pickList: (ids: unknown) => ['orders', 'pick-list', ids] as const,
  },

  newOrder: {
    search: (key: string, term: string) => ['new-order', key, term] as const,
  },

  reports: {
    all: ['reports'] as const,
    orders: (params: unknown, page: number) => ['reports', 'orders', params, page] as const,
    sales: (params: unknown) => ['reports', 'sales', params] as const,
    stock: (params: unknown) => ['reports', 'stock', params] as const,
  },

  cart: {
    validate: (key: unknown) => ['cart', 'validate', key] as const,
  },

  catalog: {
    all: ['catalog'] as const,
    categories: () => ['catalog', 'categories'] as const,
    products: (filters: unknown) => ['catalog', 'products', filters] as const,
    productPrefix: ['catalog', 'product'] as const,
    product: (id: string | undefined) => ['catalog', 'product', id] as const,
    alsoBought: (id: string | undefined) => ['catalog', 'product', id, 'also-bought'] as const,
  },

  me: {
    all: ['me'] as const,
    orders: {
      all: ['me', 'orders'] as const,
      detail: (id: string | undefined) => ['me', 'orders', 'detail', id] as const,
      list: (filters: unknown) => ['me', 'orders', filters] as const,
    },
    demandRequests: ['me', 'demand-requests'] as const,
  },

  stockCounts: {
    all: ['stock-counts'] as const,
    detail: (id: number | string) => ['stock-counts', String(id)] as const,
    products: (term: string | null) => ['stock-count-products', term] as const,
  },

  suppliers: {
    all: ['suppliers'] as const,
    active: () => ['suppliers', 'active'] as const,
  },

  purchaseOrders: {
    all: ['purchase-orders'] as const,
    detail: (id: number | string) => ['purchase-orders', String(id)] as const,
    openForProduct: (productId: number) => ['purchase-orders', 'open-for-product', productId] as const,
    products: (term: string | null) => ['purchase-order-products', term] as const,
  },

  notifications: {
    all: ['notifications'] as const,
    unreadCount: () => ['notifications', 'unread-count'] as const,
    recent: () => ['notifications', 'recent'] as const,
  },

  auth: {
    me: ['auth', 'me'] as const,
  },
} as const;
