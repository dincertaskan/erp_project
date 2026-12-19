import { fireEvent, screen, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { api } from '@/api/client';
import type { CatalogProduct, MyOrderSummary } from '@/api/shop';
import type { AuthContextValue } from '@/auth/context';
import { cartStore } from '@/cart/cartStore';
import { renderRoutes } from '@/test/render';
import { CartPage } from './CartPage';

const auth: AuthContextValue = {
  user: {
    id: 9,
    full_name: 'Can Demir',
    email: 'musteri@example.com',
    role: 'customer',
    is_active: true,
    created_at: '2026-11-01T10:00:00Z',
    last_login_at: null,
    customer: { id: 3, phone: null, company_name: null, address: 'Örnek Mah. No: 1', city: 'İstanbul' },
  },
  isLoading: false,
  sessionExpired: false,
  signedOut: false,
  login: vi.fn(),
  logout: vi.fn(),
};

vi.mock('@/auth/useAuth', () => ({ useAuth: () => auth }));

const mouse: CatalogProduct = {
  id: 7,
  sku: 'ELK-0001',
  name: 'Kablosuz Mouse',
  description: null,
  category: { id: 1, name: 'Elektronik', color: '#6366F1' },
  sale_price: '100.00',
  image_url: null,
  availability: 'in_stock',
  available_qty: 10,
};

const lastOrder: MyOrderSummary = {
  id: 55,
  order_code: 'SIP-2026-000055',
  created_at: '2026-11-21T10:00:00Z',
  status: 'completed',
  total_amount: '200.00',
  item_count: 1,
  preview: [],
  can_cancel: false,
  payment_method: 'bank_transfer',
};

function mockApi(previous: MyOrderSummary[]) {
  const get = vi.spyOn(api, 'get').mockResolvedValue({
    data: { items: previous, total: previous.length, page: 1, page_size: 1 },
  });
  const post = vi.spyOn(api, 'post').mockImplementation(async (url: string) => {
    if (url === '/me/cart/validate') return { data: { products: [mouse], issues: [] } };
    return { data: { id: 56 } };
  });
  return { get, post };
}

function renderCart() {
  return renderRoutes(
    [
      { path: '/shop/cart', element: <CartPage /> },
      { path: '/shop/orders/:id', element: <p>Sipariş sayfası</p> },
    ],
    '/shop/cart',
  );
}

beforeEach(() => {
  vi.restoreAllMocks();
  cartStore.clearAll();
});

describe('Sepette ödeme yöntemi', () => {
  it('preselects the method of the latest order and sends it', async () => {
    cartStore.add(9, mouse, 2);
    const { get, post } = mockApi([lastOrder]);
    renderCart();

    await waitFor(() => expect(screen.getByLabelText('Havale/EFT')).toBeChecked());
    expect(get).toHaveBeenCalledWith('/me/orders', { params: { page: 1, page_size: 1 } });

    await waitFor(() => expect(screen.getByRole('button', { name: 'Siparişi Tamamla' })).toBeEnabled());
    fireEvent.click(screen.getByRole('button', { name: 'Siparişi Tamamla' }));

    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/me/orders', expect.objectContaining({ payment_method: 'bank_transfer' })),
    );
  });

  it('leaves the choice empty when there is no previous order', async () => {
    cartStore.add(9, mouse, 1);
    const { get } = mockApi([]);
    renderCart();

    await waitFor(() => expect(get).toHaveBeenCalled());
    await screen.findByDisplayValue('Örnek Mah. No: 1, İstanbul');
    for (const label of ['Kredi Kartı', 'Havale/EFT', 'Kapıda Ödeme']) {
      expect(screen.getByLabelText(label)).not.toBeChecked();
    }
  });

  it('does not ask for previous orders while the cart is empty', () => {
    const { get } = mockApi([lastOrder]);
    renderCart();

    expect(screen.getByText('Sepetiniz boş')).toBeInTheDocument();
    expect(get).not.toHaveBeenCalled();
  });
});

describe('Sipariş özeti', () => {
  it('says that prices include VAT without changing the totals', async () => {
    cartStore.add(9, mouse, 2);
    mockApi([]);
    renderCart();

    expect(await screen.findByText('Fiyatlara KDV dahildir')).toBeInTheDocument();
    expect(screen.getAllByText('200,00 ₺').length).toBeGreaterThanOrEqual(2);
  });
});
