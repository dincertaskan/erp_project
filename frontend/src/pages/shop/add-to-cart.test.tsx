import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api } from '@/api/client';
import type { CatalogProduct, CatalogProductDetail } from '@/api/shop';
import type { AuthContextValue } from '@/auth/context';
import { cartStore } from '@/cart/cartStore';
import { ShopLayout } from '@/layouts/ShopLayout';
import { renderRoutes } from '@/test/render';
import { ShopProductCard } from './ShopProductCard';
import { ShopProductPage } from './ShopProductPage';

const auth: AuthContextValue = {
  user: {
    id: 9,
    full_name: 'Can Demir',
    email: 'musteri@example.com',
    role: 'customer',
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

const mouse: CatalogProduct = {
  id: 7,
  sku: 'ELK-0001',
  name: 'Kablosuz Mouse',
  description: null,
  category: { id: 1, name: 'Elektronik', color: '#6366F1' },
  sale_price: '100.00',
  image_url: null,
  availability: 'low_stock',
  available_qty: 3,
};

const detail: CatalogProductDetail = { ...mouse, related: [], demand_request: null };

function renderProduct() {
  vi.spyOn(api, 'get').mockImplementation(async (url: string) => ({
    data: url.endsWith('/also-bought') ? [] : detail,
  }));
  return renderRoutes(
    [
      { path: '/shop/products/:id', element: <ShopProductPage /> },
      { path: '/shop/cart', element: <h1>Sepet sayfası</h1> },
    ],
    '/shop/products/7',
  );
}

beforeEach(() => {
  vi.restoreAllMocks();
  cartStore.clearAll();
});

describe('Ürün detayında adet seçimi', () => {
  it('has a visible label and - / + buttons that stay within the stock', async () => {
    renderProduct();

    const input = await screen.findByLabelText('Adet');
    expect(screen.getByText('Adet', { selector: 'label' })).toBeVisible();
    const minus = screen.getByRole('button', { name: 'Adedi azalt' });
    const plus = screen.getByRole('button', { name: 'Adedi artır' });
    expect(input).toHaveValue('1');
    expect(minus).toBeDisabled();

    fireEvent.click(plus);
    fireEvent.click(plus);
    expect(input).toHaveValue('3');
    // Stokta 3 adet var: daha fazlası seçilemez.
    expect(plus).toBeDisabled();

    fireEvent.click(minus);
    expect(input).toHaveValue('2');
    expect(minus).toBeEnabled();
  });

  it('counts what is already in the cart against the stock', async () => {
    cartStore.add(9, mouse, 2);
    renderProduct();

    expect(await screen.findByLabelText('Adet')).toHaveValue('1');
    // Sepette 2 adet var, eklenebilecek yalnızca 1 adet kaldı.
    expect(screen.getByRole('button', { name: 'Adedi artır' })).toBeDisabled();
  });

  it('disables the quantity controls when the product is out of stock', async () => {
    cartStore.add(9, mouse, 3);
    renderProduct();

    expect(await screen.findByLabelText('Adet')).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Adedi azalt' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Adedi artır' })).toBeDisabled();
  });
});

describe('Sepete eklendi bildirimi', () => {
  it('adds the chosen quantity and links to the cart from the notification', async () => {
    const { router } = renderProduct();

    fireEvent.click(await screen.findByRole('button', { name: 'Adedi artır' }));
    fireEvent.click(screen.getByRole('button', { name: /Sepete Ekle/ }));

    expect(cartStore.get(9)).toMatchObject([{ productId: 7, quantity: 2 }]);
    const notice = (await screen.findByText('Sepete eklendi')).closest('.ant-notification-notice') as HTMLElement;
    expect(within(notice).getByText('Kablosuz Mouse · 2 adet')).toBeInTheDocument();

    fireEvent.click(within(notice).getByRole('link', { name: /Sepete Git/ }));
    await waitFor(() => expect(router.state.location.pathname).toBe('/shop/cart'));
  });

  it('is shown when adding from a product card too', async () => {
    renderRoutes([{ path: '/', element: <ShopProductCard product={{ ...mouse, name: 'Ayakkabı · 002159' }} /> }], '/');

    fireEvent.click(screen.getByRole('button', { name: /Sepete Ekle/ }));

    expect(await screen.findByText('Sepete eklendi')).toBeInTheDocument();
    expect(screen.getByText('Ayakkabı (ürün 002159) · 1 adet')).toBeInTheDocument();
    expect(cartStore.get(9)).toMatchObject([{ quantity: 1, name: 'Ayakkabı · 002159' }]);
  });

  it('offers a button-like "Sepete Git" link on the product page', async () => {
    const { router } = renderProduct();

    const link = await screen.findByRole('link', { name: /Sepete Git/ });
    expect(link).toHaveClass('ant-btn');
    fireEvent.click(link);
    await waitFor(() => expect(router.state.location.pathname).toBe('/shop/cart'));
  });
});

describe('Mağaza üst çubuğu', () => {
  it('names the cart link "Sepetim" and shows the item count', () => {
    vi.spyOn(api, 'get').mockResolvedValue({ data: [] });
    cartStore.add(9, mouse, 2);
    renderRoutes([{ path: '/shop', element: <ShopLayout /> }], '/shop');

    const link = screen.getByRole('link', { name: 'Sepetim' });
    expect(link).toHaveAttribute('href', '/shop/cart');
    expect(within(link).getByText('Sepetim')).toBeInTheDocument();
    expect(within(link).getByText('2')).toBeInTheDocument();
  });
});
