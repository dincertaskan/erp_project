import { screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError } from '@/api/client';
import type { AlsoBoughtProduct, CatalogProduct, CatalogProductDetail } from '@/api/shop';
import type { AuthContextValue } from '@/auth/context';
import { renderRoutes } from '@/test/render';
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

function product(id: number, name: string): CatalogProduct {
  return {
    id,
    sku: `SKU-${id}`,
    name,
    description: null,
    category: { id: 1, name: 'Elektronik', color: '#6366F1' },
    sale_price: '100.00',
    image_url: null,
    availability: 'in_stock',
    available_qty: 10,
  };
}

const mouse = product(7, 'Kablosuz Mouse');
const pad = product(8, 'Mouse Pad');
const keyboard = product(9, 'Klavye');
const cable = product(10, 'USB Kablo');

const detail: CatalogProductDetail = { ...mouse, related: [keyboard, cable], demand_request: null };

function mockPage(alsoBought: AlsoBoughtProduct[] | Error) {
  return vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
    if (url === '/catalog/products/7/also-bought') {
      if (alsoBought instanceof Error) throw alsoBought;
      return { data: alsoBought };
    }
    return { data: detail };
  });
}

function renderProduct() {
  return renderRoutes(
    [
      { path: '/shop/products/:id', element: <ShopProductPage /> },
      { path: '/shop', element: <p>Katalog</p> },
    ],
    '/shop/products/7',
  );
}

function section(title: string) {
  return screen.getByRole('heading', { name: title }).parentElement as HTMLElement;
}

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('Bunu alanlar bunları da aldı', () => {
  it('lists the suggestions with their reason and links to each product', async () => {
    const get = mockPage([
      { ...pad, reason: 'birlikte_alinan' },
      { ...keyboard, reason: 'kategori' },
    ]);
    renderProduct();

    const heading = await screen.findByRole('heading', { name: 'Bunu alanlar bunları da aldı' });
    const list = heading.closest('section') as HTMLElement;
    expect(within(list).getByRole('link', { name: 'Mouse Pad' })).toHaveAttribute('href', '/shop/products/8');
    expect(within(list).getByRole('link', { name: 'Klavye' })).toHaveAttribute('href', '/shop/products/9');
    expect(within(list).getByText('Sık birlikte alınıyor')).toBeInTheDocument();
    expect(within(list).getByText('Benzer kategoriden')).toBeInTheDocument();
    expect(get).toHaveBeenCalledWith('/catalog/products/7/also-bought');
  });

  it('does not repeat a suggested product in the same-category list', async () => {
    mockPage([{ ...keyboard, reason: 'birlikte_alinan' }]);
    renderProduct();

    await screen.findByRole('heading', { name: 'Bunu alanlar bunları da aldı' });
    const related = section('Aynı kategoriden ürünler');
    expect(within(related).queryByRole('link', { name: 'Klavye' })).not.toBeInTheDocument();
    expect(within(related).getByRole('link', { name: 'USB Kablo' })).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: 'Klavye' })).toHaveLength(1);
  });

  it('hides the same-category list when every product is already suggested', async () => {
    mockPage([
      { ...keyboard, reason: 'kategori' },
      { ...cable, reason: 'kategori' },
    ]);
    renderProduct();

    await screen.findByRole('heading', { name: 'Bunu alanlar bunları da aldı' });
    expect(screen.queryByRole('heading', { name: 'Aynı kategoriden ürünler' })).not.toBeInTheDocument();
  });

  it('is hidden when there are no suggestions', async () => {
    mockPage([]);
    renderProduct();

    expect(await screen.findByRole('heading', { name: 'Aynı kategoriden ürünler' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Bunu alanlar bunları da aldı' })).not.toBeInTheDocument();
  });

  it('keeps the page working when suggestions cannot be loaded', async () => {
    const get = mockPage(new ApiError(500, 'INTERNAL_ERROR', 'Hata'));
    renderProduct();

    expect(await screen.findByRole('heading', { name: 'Kablosuz Mouse' })).toBeInTheDocument();
    await waitFor(() => expect(get).toHaveBeenCalledWith('/catalog/products/7/also-bought'));
    expect(screen.queryByRole('heading', { name: 'Bunu alanlar bunları da aldı' })).not.toBeInTheDocument();
    expect(section('Aynı kategoriden ürünler')).toBeInTheDocument();
  });
});
