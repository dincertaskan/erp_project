import { fireEvent, screen, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError } from '@/api/client';
import type { CatalogProduct, CatalogProductDetail, DemandRequest, MyDemandRequest } from '@/api/shop';
import type { AuthContextValue } from '@/auth/context';
import { renderRoutes } from '@/test/render';
import { ShopProductPage } from './ShopProductPage';
import { StockArrivalNotice } from './StockArrivalNotice';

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
  availability: 'out_of_stock',
  available_qty: 0,
};

const request: DemandRequest = {
  id: 3,
  product_id: 7,
  quantity: 2,
  created_at: '2026-11-25T10:00:00Z',
  notified_at: null,
};

function detail(demand: DemandRequest | null, overrides: Partial<CatalogProduct> = {}): CatalogProductDetail {
  return { ...mouse, ...overrides, related: [], demand_request: demand };
}

/** Ürün sayfası ayrıca "Bunu alanlar bunları da aldı" önerilerini ister; bu testlerde öneri yok. */
function mockProduct(current: () => CatalogProductDetail) {
  return vi
    .spyOn(api, 'get')
    .mockImplementation(async (url: string) => ({ data: url.endsWith('/also-bought') ? [] : current() }));
}

function renderProduct() {
  return renderRoutes([{ path: '/shop/products/:id', element: <ShopProductPage /> }], '/shop/products/7');
}

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('Stoğa gelince haber ver', () => {
  it('is offered only for out-of-stock products', async () => {
    mockProduct(() => detail(null, { availability: 'in_stock', available_qty: 5 }));
    renderProduct();

    expect(await screen.findByRole('button', { name: /Sepete Ekle/ })).toBeEnabled();
    expect(screen.queryByRole('button', { name: /Stoğa gelince haber ver/ })).not.toBeInTheDocument();
  });

  it('sends the request with the chosen quantity and switches to the received state', async () => {
    let current: DemandRequest | null = null;
    mockProduct(() => detail(current));
    const post = vi.spyOn(api, 'post').mockImplementation(async () => {
      current = { ...request, quantity: 4 };
      return { data: current };
    });
    renderProduct();

    fireEvent.change(await screen.findByLabelText('İstediğiniz adet'), { target: { value: '4' } });
    fireEvent.click(screen.getByRole('button', { name: /Stoğa gelince haber ver/ }));

    await waitFor(() => expect(post).toHaveBeenCalledWith('/catalog/products/7/demand', { quantity: 4 }));
    expect(await screen.findByRole('button', { name: /Talebiniz alındı/ })).toBeDisabled();
    expect(screen.getByText('4 adet için haber vereceğiz.')).toBeInTheDocument();
  });

  it('defaults to one item when no quantity is given', async () => {
    mockProduct(() => detail(null));
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: request });
    renderProduct();

    fireEvent.click(await screen.findByRole('button', { name: /Stoğa gelince haber ver/ }));

    await waitFor(() => expect(post).toHaveBeenCalledWith('/catalog/products/7/demand', { quantity: 1 }));
  });

  it('lets the customer withdraw an open request', async () => {
    let current: DemandRequest | null = request;
    mockProduct(() => detail(current));
    const del = vi.spyOn(api, 'delete').mockImplementation(async () => {
      current = null;
      return { data: null };
    });
    renderProduct();

    expect(await screen.findByRole('button', { name: /Talebiniz alındı/ })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Talebi geri al' }));

    await waitFor(() => expect(del).toHaveBeenCalledWith('/catalog/products/7/demand'));
    expect(await screen.findByRole('button', { name: /Stoğa gelince haber ver/ })).toBeEnabled();
  });

  it('shows the server message when the request is rejected', async () => {
    mockProduct(() => detail(null));
    vi.spyOn(api, 'post').mockRejectedValue(
      new ApiError(409, 'PRODUCT_IN_STOCK', 'Bu ürün stokta; doğrudan sepete ekleyebilirsiniz.'),
    );
    renderProduct();

    fireEvent.click(await screen.findByRole('button', { name: /Stoğa gelince haber ver/ }));

    expect(await screen.findByText('Bu ürün stokta; doğrudan sepete ekleyebilirsiniz.')).toBeInTheDocument();
  });
});

describe('StockArrivalNotice', () => {
  const arrived: MyDemandRequest = {
    ...request,
    notified_at: '2026-11-27T09:00:00Z',
    product: { ...mouse, availability: 'in_stock', available_qty: 10 },
  };
  const waiting: MyDemandRequest = { ...request, id: 4, product_id: 8, product: { ...mouse, id: 8, name: 'Klavye' } };

  function renderNotice() {
    return renderRoutes([{ path: '/', element: <StockArrivalNotice /> }], '/');
  }

  it('lists the products that came back in stock with links', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({ data: [arrived, waiting] });
    renderNotice();

    expect(await screen.findByText('Beklediğiniz 1 ürün stoğa girdi')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Kablosuz Mouse' })).toHaveAttribute('href', '/shop/products/7');
    expect(screen.queryByRole('link', { name: 'Klavye' })).not.toBeInTheDocument();
  });

  it('stays hidden while nothing has arrived', async () => {
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: [waiting] });
    const { container } = renderNotice();

    await waitFor(() => expect(get).toHaveBeenCalledWith('/me/demand-requests'));
    expect(container.querySelector('.ant-alert')).toBeNull();
  });

  it('marks the notices as seen when dismissed', async () => {
    let items = [arrived, waiting];
    vi.spyOn(api, 'get').mockImplementation(async () => ({ data: items }));
    const post = vi.spyOn(api, 'post').mockImplementation(async () => {
      items = [waiting];
      return { data: null };
    });
    renderNotice();

    await screen.findByText('Beklediğiniz 1 ürün stoğa girdi');
    fireEvent.click(screen.getByRole('button', { name: /close|kapat/i }));

    await waitFor(() => expect(post).toHaveBeenCalledWith('/me/demand-requests/seen'));
    await waitFor(() => expect(screen.queryByText('Beklediğiniz 1 ürün stoğa girdi')).not.toBeInTheDocument());
  });

  it('does not break when saving the dismissal fails', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({ data: [arrived] });
    const post = vi.spyOn(api, 'post').mockRejectedValue(new Error('ağ hatası'));
    renderNotice();

    await screen.findByText('Beklediğiniz 1 ürün stoğa girdi');
    fireEvent.click(screen.getByRole('button', { name: /close|kapat/i }));

    await waitFor(() => expect(post).toHaveBeenCalled());
    // Sunucu kaydetmediği için yeniden yüklenince bildirim tekrar görünür.
    expect(await screen.findByText('Beklediğiniz 1 ürün stoğa girdi')).toBeInTheDocument();
  });
});
