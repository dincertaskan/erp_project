import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api } from '@/api/client';
import type { Category, CriticalProduct, CurrentUser, Page, StockMovementListItem, User } from '@/api/types';
import type { AuthContextValue } from '@/auth/context';
import { renderRoutes } from '@/test/render';
import type { UserRole } from '@/utils/labels';
import { CriticalStockPage } from './CriticalStockPage';
import { StockMovementsPage } from './StockMovementsPage';
import { termHints } from '@/utils/labels';

const auth: AuthContextValue = {
  user: null,
  isLoading: false,
  sessionExpired: false,
  signedOut: false,
  login: vi.fn(),
  logout: vi.fn(),
};

vi.mock('@/auth/useAuth', () => ({ useAuth: () => auth }));

function signIn(role: UserRole) {
  auth.user = {
    id: 2,
    full_name: 'Ayşe Kaya',
    email: 'depo@example.com',
    role,
    is_active: true,
    created_at: '2026-11-01T10:00:00Z',
    last_login_at: null,
    customer: null,
  } satisfies CurrentUser;
}

const page = <T,>(items: T[]): Page<T> => ({ items, total: items.length, page: 1, page_size: 20 });

const electronics: Category = {
  id: 1,
  name: 'Elektronik',
  color: '#6366F1',
  is_active: true,
  created_at: '2026-11-01T10:00:00Z',
  product_count: 12,
};

const movement: StockMovementListItem = {
  id: 51,
  movement_type: 'out',
  quantity: 3,
  previous_stock: 15,
  new_stock: 12,
  description: 'Sayım farkı',
  created_at: '2026-11-20T09:30:00Z',
  user: { id: 2, full_name: 'Ayşe Kaya' },
  order: null,
  product: { id: 7, sku: 'ELK-0001', name: 'Kablosuz Mouse' },
};

const orderMovement: StockMovementListItem = {
  ...movement,
  id: 52,
  movement_type: 'order_out',
  quantity: 1,
  description: null,
  order: { id: 12, order_code: 'SIP-2026-0012' },
};

const staff: User = {
  id: 2,
  full_name: 'Ayşe Kaya',
  email: 'depo@example.com',
  role: 'warehouse',
  is_active: true,
  created_at: '2026-11-01T10:00:00Z',
  last_login_at: null,
};

const customerUser: User = { ...staff, id: 9, full_name: 'Can Demir', role: 'customer' };

const lowMouse: CriticalProduct = {
  id: 7,
  sku: 'ELK-0001',
  name: 'Kablosuz Mouse',
  description: null,
  category: { id: 1, name: 'Elektronik', color: '#6366F1' },
  sale_price: '349.90',
  stock: 2,
  min_stock: 10,
  reorder_point: null,
  critical_threshold: 10,
  stock_status: 'critical',
  image_url: null,
  is_active: true,
  created_at: '2026-11-01T10:00:00Z',
  updated_at: '2026-11-01T10:00:00Z',
  shortage: 8,
  sold_last_30_days: 1200,
};

// Kritik eşiği 0 olsa da stoğu biten aktif ürün Tükenenler sekmesinde görünür.
const emptyMouse: CriticalProduct = {
  ...lowMouse,
  id: 9,
  sku: 'ELK-0009',
  name: 'Kablolu Mouse',
  stock: 0,
  min_stock: 0,
  critical_threshold: 0,
  stock_status: 'out_of_stock',
  shortage: 0,
  sold_last_30_days: 0,
};

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('StockMovementsPage', () => {
  function mockGet(items: StockMovementListItem[] = [movement, orderMovement]) {
    return vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/stock/movements') return { data: page(items) };
      if (url === '/products') return { data: page([]) };
      if (url === '/users') return { data: page([staff, customerUser]) };
      throw new Error(`unexpected GET ${url}`);
    });
  }

  function lastMovementParams(get: ReturnType<typeof mockGet>) {
    const calls = get.mock.calls.filter(([url]) => url === '/stock/movements');
    return calls[calls.length - 1]?.[1]?.params as Record<string, unknown>;
  }

  it('lists movements of the last seven days with product and order links', async () => {
    signIn('warehouse');
    const get = mockGet();
    renderRoutes([{ path: '/stock/movements', element: <StockMovementsPage /> }], '/stock/movements');

    const orderLink = await screen.findByRole('link', { name: 'SIP-2026-0012' });
    expect(orderLink).toHaveAttribute('href', '/orders/12');
    expect(screen.getAllByRole('link', { name: /Kablosuz Mouse/ })[0]).toHaveAttribute('href', '/products/7');
    expect(screen.getByText('Sayım farkı')).toBeInTheDocument();
    expect(screen.getByText('−3')).toBeInTheDocument();
    expect(document.title).toBe('Stok Hareketleri · Amberp');

    const params = lastMovementParams(get);
    expect(params).toMatchObject({ page: 1, page_size: 20 });
    expect(typeof params.from).toBe('string');
    expect(typeof params.to).toBe('string');
  });

  it('shows an empty state for the selected range', async () => {
    signIn('warehouse');
    mockGet([]);
    renderRoutes([{ path: '/stock/movements', element: <StockMovementsPage /> }], '/stock/movements');

    expect(await screen.findByText('Seçilen aralıkta stok hareketi yok.')).toBeInTheDocument();
  });

  it('filters by order code', async () => {
    signIn('warehouse');
    const get = mockGet();
    renderRoutes([{ path: '/stock/movements', element: <StockMovementsPage /> }], '/stock/movements');

    await screen.findByText('Sayım farkı');
    fireEvent.change(screen.getByPlaceholderText('Sipariş kodu'), { target: { value: 'SIP-2026-0012' } });
    fireEvent.click(screen.getByRole('button', { name: 'Filtrele' }));

    await waitFor(() => expect(lastMovementParams(get)).toMatchObject({ order_code: 'SIP-2026-0012' }));
  });

  it('loads the staff filter for admins', async () => {
    signIn('admin');
    const get = mockGet();
    renderRoutes([{ path: '/stock/movements', element: <StockMovementsPage /> }], '/stock/movements');

    await screen.findByText('Sayım farkı');
    await waitFor(() => expect(get).toHaveBeenCalledWith('/users', { params: { page_size: 100 } }));
  });

  it('does not ask warehouse staff for the user list', async () => {
    signIn('warehouse');
    const get = mockGet();
    renderRoutes([{ path: '/stock/movements', element: <StockMovementsPage /> }], '/stock/movements');

    await screen.findByText('Sayım farkı');
    expect(get).not.toHaveBeenCalledWith('/users', expect.anything());
  });
});

describe('CriticalStockPage', () => {
  function mockGet(count: number, items: CriticalProduct[] = [lowMouse], outOfStock: CriticalProduct[] = [emptyMouse]) {
    return vi.spyOn(api, 'get').mockImplementation(async (url: string, config?: { params?: unknown }) => {
      if (url === '/categories') return { data: [electronics] };
      if (url === '/stock/critical/count') return { data: { count } };
      if (url === '/stock/critical') return { data: page(items) };
      if (url === '/stock/out-of-stock') {
        // Sekme başlığındaki sayı için tek kayıtlık sayfa istenir.
        return {
          data:
            (config?.params as { page_size?: number } | undefined)?.page_size === 1
              ? { ...page(outOfStock.slice(0, 1)), total: outOfStock.length }
              : page(outOfStock),
        };
      }
      throw new Error(`unexpected GET ${url}`);
    });
  }

  function renderPage() {
    return renderRoutes([{ path: '/stock/critical', element: <CriticalStockPage /> }], '/stock/critical');
  }

  it('lists critical products with the shortage and a summary', async () => {
    signIn('warehouse');
    mockGet(1);
    renderPage();

    expect(await screen.findByText('1 ürün kritik stok seviyesinde.')).toBeInTheDocument();
    const row = (await screen.findByRole('link', { name: 'Kablosuz Mouse' })).closest('tr') as HTMLElement;
    expect(within(row).getByText('8')).toBeInTheDocument();
    expect(within(row).getByText('1.200')).toBeInTheDocument();
    expect(within(row).getByText('Kritik')).toBeInTheDocument();
    expect(document.title).toBe('Kritik Stok · Amberp');
    expect(screen.getByRole('combobox', { name: 'Kategori' })).toBeInTheDocument();
    for (const [title, hint] of [
      ['SKU', termHints.sku],
      ['Kritik eşik', termHints.criticalThreshold],
      ['Eksik Miktar', termHints.shortage],
    ]) {
      expect(screen.getByRole('columnheader', { name: new RegExp(`^${title}`) })).toContainElement(
        screen.getByRole('img', { name: hint }),
      );
    }
  });

  it('explains the page and keeps the critical list in the first tab', async () => {
    signIn('warehouse');
    mockGet(1);
    renderPage();

    expect(
      screen.getByText(
        'Stoğu kritik eşiğin altına inen ürünler burada listelenir. Stoğu tamamen biten ürünler Tükenenler sekmesindedir.',
      ),
    ).toBeInTheDocument();
    expect(await screen.findByRole('tab', { name: 'Kritik (1)', selected: true })).toBeInTheDocument();
    expect(await screen.findByRole('tab', { name: 'Tükenenler (1)', selected: false })).toBeInTheDocument();
    expect(await screen.findByRole('link', { name: 'Kablosuz Mouse' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Kablolu Mouse' })).not.toBeInTheDocument();
  });

  it('lists out-of-stock products in their own tab without changing the critical count', async () => {
    signIn('warehouse');
    mockGet(1);
    const { router } = renderPage();

    fireEvent.click(await screen.findByRole('tab', { name: /Tükenenler/ }));

    const row = (await screen.findByRole('link', { name: 'Kablolu Mouse' })).closest('tr') as HTMLElement;
    expect(within(row).getByText('Stokta Yok')).toBeInTheDocument();
    expect(router.state.location.search).toBe('?sekme=tukenenler');
    expect(screen.getByRole('tab', { name: 'Kritik (1)' })).toBeInTheDocument();

    // Tükenen ürüne de stok girişi yapılabilir.
    fireEvent.click(within(row).getByRole('button', { name: /Giriş/ }));
    expect(await screen.findByRole('dialog')).toHaveTextContent('Kablolu Mouse');
  });

  it('opens the out-of-stock tab from the address and filters it by category', async () => {
    signIn('admin');
    const get = mockGet(1);
    renderRoutes([{ path: '/stock/critical', element: <CriticalStockPage /> }], '/stock/critical?sekme=tukenenler');

    expect(await screen.findByRole('tab', { name: /Tükenenler/, selected: true })).toBeInTheDocument();
    await screen.findByRole('link', { name: 'Kablolu Mouse' });
    fireEvent.mouseDown(screen.getByRole('combobox', { name: 'Kategori' }));
    fireEvent.click(await screen.findByTitle('Elektronik'));

    await waitFor(() => {
      const calls = get.mock.calls.filter(
        ([url, config]) =>
          url === '/stock/out-of-stock' && (config?.params as { page_size?: number } | undefined)?.page_size !== 1,
      );
      expect(calls[calls.length - 1][1]?.params).toMatchObject({ category_id: [1] });
    });
    expect(screen.getByRole('button', { name: /Satın Alma Taslağı Oluştur/ })).toBeInTheDocument();
  });

  it('shows an empty message when nothing is out of stock', async () => {
    signIn('warehouse');
    mockGet(1, [lowMouse], []);
    renderRoutes([{ path: '/stock/critical', element: <CriticalStockPage /> }], '/stock/critical?sekme=tukenenler');

    expect(await screen.findByText('Stoğu tükenen aktif ürün yok.')).toBeInTheDocument();
    expect(await screen.findByRole('tab', { name: 'Tükenenler (0)' })).toBeInTheDocument();
  });

  it('shows an empty message when a category filter has no critical products', async () => {
    signIn('warehouse');
    mockGet(3, []);
    renderPage();

    expect(await screen.findByText('Bu kategoride kritik stokta ürün yok.')).toBeInTheDocument();
  });

  it('filters by category', async () => {
    signIn('warehouse');
    const get = mockGet(1);
    renderPage();

    await screen.findByRole('link', { name: 'Kablosuz Mouse' });
    fireEvent.mouseDown(screen.getByRole('combobox', { name: 'Kategori' }));
    fireEvent.click(await screen.findByTitle('Elektronik'));

    await waitFor(() => {
      const calls = get.mock.calls.filter(([url]) => url === '/stock/critical');
      expect(calls[calls.length - 1][1]?.params).toMatchObject({ category_id: [1] });
    });
  });

  it('opens a stock-in dialog for the product', async () => {
    signIn('warehouse');
    mockGet(1);
    renderPage();

    fireEvent.click(await screen.findByRole('button', { name: /Giriş/ }));

    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveTextContent('Kablosuz Mouse');
    expect(within(dialog).getByText('Giriş').closest('.ant-segmented-item')).toHaveClass('ant-segmented-item-selected');
  });

  it('creates purchase drafts from the selected products with the shortage as quantity', async () => {
    signIn('admin');
    mockGet(1);
    const post = vi.spyOn(api, 'post').mockResolvedValue({
      data: { orders: [{ id: 31, code: 'SAT-2026-000031', supplier: { id: 4, name: 'Anadolu' } }], skipped: [] },
    });
    const { router } = renderRoutes(
      [
        { path: '/stock/critical', element: <CriticalStockPage /> },
        { path: '/purchase-orders/:id', element: <p>Taslak ekranı</p> },
      ],
      '/stock/critical',
    );

    const row = (await screen.findByRole('link', { name: 'Kablosuz Mouse' })).closest('tr') as HTMLElement;
    fireEvent.click(within(row).getByRole('checkbox'));
    fireEvent.click(screen.getByRole('button', { name: /Satın Alma Taslağı Oluştur \(1\)/ }));

    expect(await screen.findByText('Taslak ekranı')).toBeInTheDocument();
    expect(post).toHaveBeenCalledWith('/purchase-orders/drafts', {
      items: [{ product_id: 7, quantity: 8 }],
      note: 'Kritik stok sayfasından oluşturuldu.',
    });
    expect(router.state.location.pathname).toBe('/purchase-orders/31');
  });

  it('lists products skipped for lacking a default supplier', async () => {
    signIn('admin');
    mockGet(1);
    vi.spyOn(api, 'post').mockResolvedValue({
      data: {
        orders: [{ id: 31, code: 'SAT-2026-000031', supplier: { id: 4, name: 'Anadolu' } }],
        skipped: [{ id: 8, sku: 'ELK-0002', name: 'Klavye' }],
      },
    });
    renderPage();

    const row = (await screen.findByRole('link', { name: 'Kablosuz Mouse' })).closest('tr') as HTMLElement;
    fireEvent.click(within(row).getByRole('checkbox'));
    fireEvent.click(screen.getByRole('button', { name: /Satın Alma Taslağı Oluştur/ }));

    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveTextContent('1 satın alma taslağı oluşturuldu');
    expect(dialog).toHaveTextContent('SAT-2026-000031 (Anadolu)');
    expect(dialog).toHaveTextContent('ELK-0002');
  });

  it('does not offer purchase drafts to warehouse staff', async () => {
    signIn('warehouse');
    mockGet(1);
    renderPage();

    await screen.findByRole('link', { name: 'Kablosuz Mouse' });
    expect(screen.queryByRole('button', { name: /Satın Alma Taslağı/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  });
});
