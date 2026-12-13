import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api } from '@/api/client';
import type { AppNotification } from '@/api/notifications';
import { renderRoutes } from '@/test/render';
import { NotificationBell } from './NotificationBell';

const critical: AppNotification = {
  id: 5,
  type: 'critical_stock',
  title: 'Kritik stok: Kablosuz Mouse (ELK-0001)',
  body: 'Stok 4 adede düştü; kritik eşik 5.',
  link: '/products/7',
  entity_type: 'product',
  entity_id: 7,
  created_at: '2026-12-05T08:00:00Z',
  read_at: null,
};

const late: AppNotification = {
  ...critical,
  id: 4,
  type: 'purchase_order_late',
  title: 'Geciken satın alma: SAT-2026-000012',
  body: null,
  link: '/purchase-orders/12',
  entity_type: 'purchase_order',
  entity_id: 12,
  read_at: '2026-12-04T08:00:00Z',
};

function mockApi(unread: number, items: AppNotification[]) {
  const get = vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
    if (url === '/notifications/unread-count') return { data: { count: unread } };
    if (url === '/notifications') return { data: { items, total: items.length, page: 1, page_size: 10 } };
    throw new Error(`unexpected GET ${url}`);
  });
  const post = vi.spyOn(api, 'post').mockResolvedValue({ data: {} });
  return { get, post };
}

function renderBell() {
  return renderRoutes(
    [
      { path: '/', element: <NotificationBell /> },
      { path: '/products/:id', element: <p>Ürün sayfası</p> },
      { path: '/purchase-orders/:id', element: <p>Satın alma sayfası</p> },
    ],
    '/',
  );
}

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('NotificationBell', () => {
  it('shows the unread count and polls it every minute', async () => {
    const { get } = mockApi(3, []);
    const { queryClient } = renderBell();

    expect(await screen.findByRole('button', { name: 'Bildirimler, 3 okunmamış' })).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
    const query = queryClient.getQueryCache().find({ queryKey: ['notifications', 'unread-count'] });
    expect(query?.options).toMatchObject({ refetchInterval: 60_000 });
    expect(get).not.toHaveBeenCalledWith('/notifications', expect.anything());
  });

  it('lists recent notifications when opened and follows a link', async () => {
    const { post } = mockApi(1, [critical, late]);
    const { router } = renderBell();

    fireEvent.click(await screen.findByRole('button', { name: 'Bildirimler, 1 okunmamış' }));
    const item = await screen.findByRole('button', { name: critical.title });
    expect(within(item).getByText('Stok 4 adede düştü; kritik eşik 5.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: late.title })).toBeInTheDocument();
    fireEvent.click(item);

    expect(await screen.findByText('Ürün sayfası')).toBeInTheDocument();
    expect(router.state.location.pathname).toBe('/products/7');
    expect(post).toHaveBeenCalledWith('/notifications/5/read');
  });

  it('does not mark an already read notification again', async () => {
    const { post } = mockApi(0, [late]);
    renderBell();

    fireEvent.click(await screen.findByRole('button', { name: 'Bildirimler' }));
    fireEvent.keyDown(await screen.findByRole('button', { name: late.title }), { key: 'Enter' });

    expect(await screen.findByText('Satın alma sayfası')).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('marks everything as read', async () => {
    const { post } = mockApi(2, [critical]);
    renderBell();

    fireEvent.click(await screen.findByRole('button', { name: 'Bildirimler, 2 okunmamış' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Tümünü okundu işaretle' }));

    await waitFor(() => expect(post).toHaveBeenCalledWith('/notifications/read-all'));
    expect(await screen.findByText('Tüm bildirimler okundu olarak işaretlendi.')).toBeInTheDocument();
  });

  it('shows an empty state', async () => {
    mockApi(0, []);
    renderBell();

    fireEvent.click(await screen.findByRole('button', { name: 'Bildirimler' }));

    expect(await screen.findByText('Bildirim yok.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Tümünü okundu işaretle' })).toBeDisabled();
  });
});
