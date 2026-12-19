import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError } from '@/api/client';
import { parseOrderIds, type OrderListItem, type PickList } from '@/api/orders';
import type { AuthContextValue } from '@/auth/context';
import { renderRoutes } from '@/test/render';
import { OrdersPage } from './OrdersPage';
import { PickListPage } from './PickListPage';
import { lastCarrier } from '@/utils/shipment';

const auth: AuthContextValue = {
  user: {
    id: 2,
    full_name: 'Depo Personeli',
    email: 'depo@example.com',
    role: 'warehouse',
    is_active: true,
    created_at: '2026-11-01T10:00:00Z',
    last_login_at: null,
    customer: null,
  },
  isLoading: false,
  sessionExpired: false,
  signedOut: false,
  login: vi.fn(),
  logout: vi.fn(),
};

vi.mock('@/auth/useAuth', () => ({ useAuth: () => auth }));

const pickList: PickList = {
  orders: [
    { id: 7, order_code: 'SIP-2026-000007', customer: { id: 1, full_name: 'Can Demir' }, item_count: 2 },
    { id: 9, order_code: 'SIP-2026-000009', customer: { id: 2, full_name: 'Ece Kaya' }, item_count: 1 },
  ],
  lines: [
    {
      product_id: 1,
      sku: 'ELK-0001',
      name: 'Klavye',
      quantity: 5,
      orders: [
        { id: 7, order_code: 'SIP-2026-000007', quantity: 2 },
        { id: 9, order_code: 'SIP-2026-000009', quantity: 3 },
      ],
    },
    {
      product_id: 2,
      sku: 'ELK-0002',
      name: 'Mouse',
      quantity: 1,
      orders: [{ id: 7, order_code: 'SIP-2026-000007', quantity: 1 }],
    },
  ],
  total_quantity: 6,
};

const pickListRoutes = [
  { path: '/orders/pick-list', element: <PickListPage /> },
  { path: '/orders', element: <div>Sipariş listesi</div> },
];

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('parseOrderIds', () => {
  it('keeps positive whole numbers once', () => {
    expect(parseOrderIds('3, 1,3,x,-2,1.5,')).toEqual([3, 1]);
    expect(parseOrderIds(null)).toEqual([]);
  });
});

describe('PickListPage', () => {
  it('shows the items of the selected orders per product and prints the page', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: pickList });
    const print = vi.spyOn(window, 'print').mockImplementation(() => {});
    renderRoutes(pickListRoutes, '/orders/pick-list?ids=7,9');

    const keyboard = (await screen.findByText('ELK-0001')).closest('tr') as HTMLElement;
    expect(post).toHaveBeenCalledWith('/orders/pick-list', { order_ids: [7, 9] });
    expect(within(keyboard).getByText('Klavye')).toBeInTheDocument();
    expect(within(keyboard).getByText('5')).toBeInTheDocument();
    expect(within(keyboard).getByText('SIP-2026-000007 × 2, SIP-2026-000009 × 3')).toBeInTheDocument();
    expect(screen.getByText(/2 sipariş · 2 ürün · toplam 6 adet/)).toBeInTheDocument();
    expect(screen.getByText('Ece Kaya')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Yazdır/ }));
    expect(print).toHaveBeenCalled();
  });

  it('ships the listed orders in one request and returns to the orders', async () => {
    const post = vi
      .spyOn(api, 'post')
      .mockImplementation(async (url: string) =>
        url === '/orders/bulk-ship'
          ? { data: { shipped: pickList.orders.map(({ id, order_code }) => ({ id, order_code })) } }
          : { data: pickList },
      );
    const { router } = renderRoutes(pickListRoutes, '/orders/pick-list?ids=7,9');

    fireEvent.click(await screen.findByRole('button', { name: /Seçilenleri Kargoya Ver/ }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.click(within(dialog).getByRole('button', { name: 'Kargoya Ver' }));

    await waitFor(() => expect(router.state.location.search).toBe('?status=shipped'));
    expect(post).toHaveBeenCalledWith('/orders/bulk-ship', { order_ids: [7, 9], shipments: [] });
    expect(await screen.findByText('2 sipariş kargoya verildi.')).toBeInTheDocument();
  });

  it('sends the tracking numbers entered per order with the shared carrier', async () => {
    const post = vi
      .spyOn(api, 'post')
      .mockImplementation(async (url: string) =>
        url === '/orders/bulk-ship' ? { data: { shipped: [] } } : { data: pickList },
      );
    const { router } = renderRoutes(pickListRoutes, '/orders/pick-list?ids=7,9');

    fireEvent.click(await screen.findByRole('button', { name: /Seçilenleri Kargoya Ver/ }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText('Kargo Firması'), { target: { value: 'PTT Kargo' } });
    fireEvent.change(within(dialog).getByLabelText('SIP-2026-000009 takip numarası'), {
      target: { value: ' PTT-100200 ' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Kargoya Ver' }));

    await waitFor(() => expect(router.state.location.search).toBe('?status=shipped'));
    expect(post).toHaveBeenCalledWith('/orders/bulk-ship', {
      order_ids: [7, 9],
      shipments: [{ order_id: 9, tracking_number: 'PTT-100200', carrier: 'PTT Kargo' }],
    });
    expect(lastCarrier.get()).toBe('PTT Kargo');
  });

  it('opens bulk shipping with the last used carrier', async () => {
    lastCarrier.remember('Aras Kargo');
    vi.spyOn(api, 'post').mockResolvedValue({ data: pickList });
    renderRoutes(pickListRoutes, '/orders/pick-list?ids=7,9');

    fireEvent.click(await screen.findByRole('button', { name: /Seçilenleri Kargoya Ver/ }));
    const dialog = await screen.findByRole('dialog');

    expect(within(dialog).getByLabelText('Kargo Firması')).toHaveValue('Aras Kargo');
  });

  it('blocks bulk shipping while a tracking number is malformed', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: pickList });
    renderRoutes(pickListRoutes, '/orders/pick-list?ids=7,9');

    fireEvent.click(await screen.findByRole('button', { name: /Seçilenleri Kargoya Ver/ }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText('SIP-2026-000007 takip numarası'), { target: { value: 'x y' } });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Kargoya Ver' }));

    expect(
      await within(dialog).findByText('Takip numarası 5-40 karakter olmalı; yalnızca harf, rakam ve tire içerebilir.'),
    ).toBeInTheDocument();
    expect(post).not.toHaveBeenCalledWith('/orders/bulk-ship', expect.anything());
  });

  it('keeps the list open and shows the reason when bulk shipping is refused', async () => {
    vi.spyOn(api, 'post').mockImplementation(async (url: string) => {
      if (url === '/orders/bulk-ship') {
        throw new ApiError(
          409,
          'ORDERS_NOT_PREPARING',
          'Yalnızca Hazırlanıyor durumundaki siparişler işlenebilir: SIP-2026-000009.',
        );
      }
      return { data: pickList };
    });
    const { router } = renderRoutes(pickListRoutes, '/orders/pick-list?ids=7,9');

    fireEvent.click(await screen.findByRole('button', { name: /Seçilenleri Kargoya Ver/ }));
    fireEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Kargoya Ver' }));

    expect(await screen.findByText(/işlenebilir: SIP-2026-000009/)).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/orders/pick-list');
  });

  it('shows the server message when the list cannot be built', async () => {
    vi.spyOn(api, 'post').mockRejectedValue(
      new ApiError(422, 'ORDERS_NOT_PREPARING', 'Yalnızca Hazırlanıyor durumundaki siparişler işlenebilir: SIP-1.'),
    );
    renderRoutes(pickListRoutes, '/orders/pick-list?ids=1');

    expect(await screen.findByText('Toplama listesi alınamadı')).toBeInTheDocument();
    expect(screen.getByText(/işlenebilir: SIP-1/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Seçilenleri Kargoya Ver/ })).not.toBeInTheDocument();
  });

  it('asks for a selection when no orders are given', async () => {
    const post = vi.spyOn(api, 'post');
    renderRoutes(pickListRoutes, '/orders/pick-list');

    expect(await screen.findByText('Sipariş seçilmedi.')).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('refuses more orders than the server accepts', async () => {
    const post = vi.spyOn(api, 'post');
    const ids = Array.from({ length: 201 }, (_, i) => i + 1).join(',');
    renderRoutes(pickListRoutes, `/orders/pick-list?ids=${ids}`);

    expect(await screen.findByText('En fazla 200 sipariş seçilebilir.')).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });
});

const preparing = (id: number, overrides: Partial<OrderListItem> = {}): OrderListItem => ({
  id,
  order_code: `SIP-2026-${String(id).padStart(6, '0')}`,
  created_at: '2026-11-20T09:00:00Z',
  status: 'preparing',
  customer: { id: 3, full_name: 'Can Demir' },
  item_count: 1,
  total_amount: '100.00',
  payment_method: 'bank_transfer',
  source: 'app',
  stock_sufficient: null,
  allowed_actions: ['ship'],
  ...overrides,
});

describe('OrdersPage pick list selection', () => {
  it('opens the pick list for the selected preparing orders', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({
      data: {
        items: [preparing(7), preparing(9)],
        total: 2,
        page: 1,
        page_size: 20,
        counts_by_status: { preparing: 2 },
      },
    });
    const { router } = renderRoutes(
      [
        { path: '/orders', element: <OrdersPage /> },
        { path: '/orders/pick-list', element: <div>Toplama sayfası</div> },
      ],
      '/orders',
    );

    const row = (await screen.findByText('SIP-2026-000009')).closest('tr') as HTMLElement;
    fireEvent.click(within(row).getByRole('checkbox'));
    const first = screen.getByText('SIP-2026-000007').closest('tr') as HTMLElement;
    fireEvent.click(within(first).getByRole('checkbox'));
    expect(await screen.findByText('2 sipariş seçildi')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Toplama Listesi/ }));

    await waitFor(() => expect(router.state.location.pathname).toBe('/orders/pick-list'));
    expect(new URLSearchParams(router.state.location.search).get('ids')).toBe('9,7');
  });

  it('does not offer selection outside the preparing tab', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({
      data: {
        items: [preparing(7, { status: 'shipped', allowed_actions: [] })],
        total: 1,
        page: 1,
        page_size: 20,
        counts_by_status: { shipped: 1 },
      },
    });
    renderRoutes([{ path: '/orders', element: <OrdersPage /> }], '/orders?status=shipped');

    const row = (await screen.findByText('SIP-2026-000007')).closest('tr') as HTMLElement;
    expect(within(row).queryByRole('checkbox')).not.toBeInTheDocument();
  });
});
