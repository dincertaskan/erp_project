import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError } from '@/api/client';
import type { Product } from '@/api/types';
import type { AuthContextValue } from '@/auth/context';
import { StockMovementModal, type MovementProduct } from '@/components/StockMovementModal';
import { renderRoutes } from '@/test/render';
import { clickRowMenuItem } from '@/test/rowActions';
import { CriticalStockPage } from './CriticalStockPage';
import { StockPage } from './StockPage';
import { termHints } from '@/utils/labels';

const auth: AuthContextValue = {
  user: {
    id: 2,
    full_name: 'Ayşe Kaya',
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

const mouse: Product = {
  id: 7,
  sku: 'ELK-0001',
  name: 'Kablosuz Mouse',
  description: null,
  category: { id: 1, name: 'Elektronik', color: '#6366F1' },
  sale_price: '349.90',
  stock: 12,
  min_stock: 10,
  reorder_point: null,
  critical_threshold: 10,
  stock_status: 'sufficient',
  image_url: null,
  is_active: true,
  created_at: '2026-11-01T10:00:00Z',
  updated_at: '2026-11-01T10:00:00Z',
  last_movement_at: null,
};

beforeEach(() => {
  vi.restoreAllMocks();
});

function renderModal(product: MovementProduct, initialType: 'in' | 'out' = 'in', initialQuantity?: number) {
  const onClose = vi.fn();
  renderRoutes(
    [
      {
        path: '/',
        element: (
          <StockMovementModal
            product={product}
            initialType={initialType}
            initialQuantity={initialQuantity}
            onClose={onClose}
          />
        ),
      },
    ],
    '/',
  );
  return onClose;
}

const movementResult = (previous: number, next: number) => ({
  data: {
    movement: { previous_stock: previous, new_stock: next },
    product: { id: 7, stock: next, stock_status: 'sufficient' },
  },
});

describe('StockMovementModal', () => {
  it('previews the new stock and warns before falling below the minimum', async () => {
    renderModal(mouse, 'out');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '5' } });

    expect(await screen.findByText('İşlem sonrası ürün kritik stoka düşecek.')).toBeInTheDocument();
    expect(screen.getByText(/olacak/).textContent).toBe('Stok 12 → 7 olacak.');
    expect(screen.getByText('İşlemi yapan: Ayşe Kaya')).toBeInTheDocument();
  });

  it('warns that the product runs out instead of falling critical when stock reaches zero', async () => {
    renderModal(mouse, 'out');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '12' } });

    expect(await screen.findByText('İşlem sonrası ürün tükenecek.')).toBeInTheDocument();
    expect(screen.queryByText('İşlem sonrası ürün kritik stoka düşecek.')).not.toBeInTheDocument();
  });

  it('requires a reason for stock out', async () => {
    const post = vi.spyOn(api, 'post');
    renderModal(mouse, 'out');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '1' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Çıkış işlemlerinde açıklama zorunludur.')).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('sends stock in without a reason and closes', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue(movementResult(12, 62));
    const onClose = renderModal(mouse, 'in');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '50' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(onClose).toHaveBeenCalled());
    expect(await screen.findByText('Stok 12 adetten 62 adede çıktı.')).toBeInTheDocument();
    expect(post).toHaveBeenCalledWith('/stock/movements', {
      product_id: 7,
      movement_type: 'in',
      quantity: 50,
      description: null,
    });
  });

  it('shows the server stock when another user got there first', async () => {
    vi.spyOn(api, 'post').mockRejectedValue(
      new ApiError(409, 'INSUFFICIENT_STOCK', 'Yetersiz stok. Mevcut: 2.', [
        { product_id: 7, sku: 'ELK-0001', name: 'Kablosuz Mouse', requested: 10, available: 2 },
      ]),
    );
    renderModal(mouse, 'out');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '10' } });
    fireEvent.change(screen.getByLabelText('Açıklama'), { target: { value: 'Sayım farkı' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Yetersiz stok. Mevcut: 2.')).toBeInTheDocument();
    expect(screen.getByText(/Mevcut stok: 2/)).toBeInTheDocument();
  });
});

describe('StockMovementModal type and quantity', () => {
  it('names the dialog after the chosen type and highlights it', async () => {
    renderModal(mouse, 'in');

    const dialog = screen.getByRole('dialog', { name: 'Stok Girişi' });
    expect(dialog.querySelector('.movement-type-switch--in')).not.toBeNull();

    fireEvent.click(screen.getByText('Çıkış'));

    expect(await screen.findByRole('dialog', { name: 'Stok Çıkışı' })).toBeInTheDocument();
    expect(document.querySelector('.movement-type-switch--out')).not.toBeNull();
  });

  it('starts with an empty quantity and a hint', () => {
    renderModal(mouse, 'in');

    const quantity = screen.getByLabelText('Miktar');
    expect(quantity).toHaveValue('');
    expect(quantity).toHaveAttribute('placeholder', 'Miktar girin');
  });

  it('fills a suggested quantity', () => {
    renderModal(mouse, 'in', 2);

    expect(screen.getByLabelText('Miktar')).toHaveValue('2');
    expect(screen.getByText(/olacak/)).toHaveTextContent('Stok 12 → 14 olacak.');
  });

  it('tells how far the stock went down after a stock out', async () => {
    vi.spyOn(api, 'post').mockResolvedValue(movementResult(414, 413));
    const onClose = renderModal(mouse, 'out');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '1' } });
    fireEvent.change(screen.getByLabelText('Açıklama'), { target: { value: 'Sayım farkı' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(onClose).toHaveBeenCalled());
    expect(await screen.findByText('Stok 414 adetten 413 adede indi.')).toBeInTheDocument();
  });
});

describe('StockMovementModal validation', () => {
  it('requires a quantity', async () => {
    const post = vi.spyOn(api, 'post');
    renderModal(mouse, 'in');

    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Miktar zorunludur.')).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('rejects taking out more than the current stock', async () => {
    const post = vi.spyOn(api, 'post');
    renderModal(mouse, 'out');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '13' } });
    fireEvent.change(screen.getByLabelText('Açıklama'), { target: { value: 'Sayım farkı' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Yetersiz stok. Mevcut: 12.')).toBeInTheDocument();
    expect(screen.queryByText(/olacak/)).not.toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('allows taking out exactly the current stock', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({
      data: { movement: {}, product: { id: 7, stock: 0, stock_status: 'out_of_stock' } },
    });
    const onClose = renderModal(mouse, 'out');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '12' } });
    fireEvent.change(screen.getByLabelText('Açıklama'), { target: { value: '  Fire  ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(onClose).toHaveBeenCalled());
    expect(post).toHaveBeenCalledWith('/stock/movements', {
      product_id: 7,
      movement_type: 'out',
      quantity: 12,
      description: 'Fire',
    });
  });

  it('needs at least three characters of reason for stock out', async () => {
    const post = vi.spyOn(api, 'post');
    renderModal(mouse, 'out');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '1' } });
    fireEvent.change(screen.getByLabelText('Açıklama'), { target: { value: '  ab ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Çıkış işlemlerinde açıklama zorunludur.')).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('limits the reason to 500 characters', async () => {
    renderModal(mouse, 'in');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '1' } });
    fireEvent.change(screen.getByLabelText('Açıklama (isteğe bağlı)'), { target: { value: 'x'.repeat(501) } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Açıklama en fazla 500 karakter olabilir.')).toBeInTheDocument();
  });

  it('switches to stock out rules when the type changes', async () => {
    renderModal(mouse, 'in');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '20' } });
    expect(await screen.findByText(/olacak/)).toHaveTextContent('Stok 12 → 32 olacak.');

    fireEvent.click(screen.getByText('Çıkış'));

    expect(await screen.findByLabelText('Açıklama')).toHaveAttribute('placeholder', 'Örn: Sayım farkı, fire');
    expect(screen.queryByText(/olacak/)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));
    expect(await screen.findByText('Yetersiz stok. Mevcut: 12.')).toBeInTheDocument();
  });

  it('shows other server errors as a message and keeps the dialog open', async () => {
    vi.spyOn(api, 'post').mockRejectedValue(new ApiError(500, 'ERROR', 'İşlem sırasında bir hata oluştu.'));
    const onClose = renderModal(mouse, 'in');

    fireEvent.change(screen.getByLabelText('Miktar'), { target: { value: '5' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('İşlem sırasında bir hata oluştu.')).toBeInTheDocument();
    expect(onClose).not.toHaveBeenCalled();
  });

  it('renders nothing without a product', () => {
    renderRoutes([{ path: '/', element: <StockMovementModal product={null} onClose={vi.fn()} /> }], '/');

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.queryByText('Stok Girişi')).not.toBeInTheDocument();
  });
});

describe('StockPage', () => {
  it('opens the movement dialog when a scanned code matches one product', async () => {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/categories') return { data: [] };
      if (url === '/stock/summary') return { data: { active_products: 8, critical_count: 2, today_movements: 3 } };
      if (url === '/products') return { data: { items: [mouse], total: 1, page: 1, page_size: 20 } };
      throw new Error(`unexpected GET ${url}`);
    });
    renderRoutes([{ path: '/stock', element: <StockPage /> }], '/stock');

    const search = screen.getByPlaceholderText('Ürün adı veya ürün kodu (SKU) ile arayın');
    fireEvent.change(search, { target: { value: 'ELK-0001' } });
    fireEvent.keyDown(search, { key: 'Enter', code: 'Enter', keyCode: 13 });

    expect(await screen.findByRole('dialog')).toHaveTextContent('Kablosuz Mouse');
  });

  it('names the search box and filters for screen readers', async () => {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/categories') return { data: [] };
      if (url === '/stock/summary') return { data: { active_products: 8, critical_count: 2, today_movements: 3 } };
      if (url === '/products') return { data: { items: [mouse], total: 1, page: 1, page_size: 20 } };
      throw new Error(`unexpected GET ${url}`);
    });
    renderRoutes([{ path: '/stock', element: <StockPage /> }], '/stock');

    expect(screen.getByLabelText('Ürün adı veya ürün kodu (SKU) ile ara')).toHaveAttribute(
      'placeholder',
      'Ürün adı veya ürün kodu (SKU) ile arayın',
    );
    expect(await screen.findByRole('combobox', { name: 'Kategori' })).toBeInTheDocument();
    expect(screen.getByRole('combobox', { name: 'Stok durumu' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: /^Kritik eşik/ })).toContainElement(
      screen.getByRole('img', { name: termHints.criticalThreshold }),
    );
    expect(screen.getByRole('columnheader', { name: /^SKU/ })).toContainElement(
      screen.getByRole('img', { name: termHints.sku }),
    );
  });

  it('keeps stock in and out on the row and the history in the menu', async () => {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/categories') return { data: [] };
      if (url === '/stock/summary') return { data: { active_products: 8, critical_count: 2, today_movements: 3 } };
      if (url === '/products') return { data: { items: [mouse], total: 1, page: 1, page_size: 20 } };
      throw new Error(`unexpected GET ${url}`);
    });
    const { router } = renderRoutes(
      [
        { path: '/stock', element: <StockPage /> },
        { path: '/products/7', element: <p>Ürün detayı</p> },
      ],
      '/stock',
    );

    const row = (await screen.findByText('Kablosuz Mouse')).closest('tr') as HTMLElement;
    fireEvent.click(within(row).getByRole('button', { name: /Çıkış/ }));
    expect(await screen.findByRole('dialog')).toHaveTextContent('Kablosuz Mouse');

    await clickRowMenuItem(row, 'Hareket geçmişi');
    await waitFor(() => expect(router.state.location.pathname).toBe('/products/7'));
  });
});

describe('CriticalStockPage', () => {
  it('celebrates when nothing is critical', async () => {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/categories') return { data: [] };
      if (url === '/stock/critical/count') return { data: { count: 0 } };
      // Sayım yavaş gelirse tablo isteği de çıkabilir; boş sayfa döner.
      if (url === '/stock/critical') return { data: { items: [], total: 0, page: 1, page_size: 20 } };
      if (url === '/stock/out-of-stock') return { data: { items: [], total: 4, page: 1, page_size: 1 } };
      throw new Error(`unexpected GET ${url}`);
    });
    renderRoutes([{ path: '/stock/critical', element: <CriticalStockPage /> }], '/stock/critical');

    expect(await screen.findByText('Kritik stokta ürün yok.')).toBeInTheDocument();
    // Tükenenler kritik sayısına girmez ama ayrı sekmede sayısıyla görünür.
    expect(screen.getByRole('tab', { name: 'Kritik (0)' })).toBeInTheDocument();
    expect(await screen.findByRole('tab', { name: 'Tükenenler (4)' })).toBeInTheDocument();
    expect(screen.getByText('Stoğu tamamen biten ürünler Tükenenler sekmesindedir.')).toBeInTheDocument();
  });
});
