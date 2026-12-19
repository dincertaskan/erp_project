import { fireEvent, screen, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError } from '@/api/client';
import type { Category, CurrentUser, Product } from '@/api/types';
import type { AuthContextValue } from '@/auth/context';
import { CategoriesPage } from '@/pages/categories/CategoriesPage';
import { clickRowMenuItem } from '@/test/rowActions';
import { renderRoutes } from '@/test/render';
import type { UserRole } from '@/utils/labels';
import { ProductFormModal } from './ProductFormModal';
import { ProductsPage } from './ProductsPage';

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
    id: 1,
    full_name: 'Test',
    email: 'test@example.com',
    role,
    is_active: true,
    created_at: '2026-11-01T10:00:00Z',
    last_login_at: null,
    customer: null,
  } satisfies CurrentUser;
}

const electronics: Category = {
  id: 1,
  name: 'Elektronik',
  color: '#6366F1',
  is_active: true,
  created_at: '2026-11-01T10:00:00Z',
  product_count: 12,
};

const mouse: Product = {
  id: 7,
  sku: 'ELK-0001',
  name: 'Kablosuz Mouse',
  description: null,
  category: { id: 1, name: 'Elektronik', color: '#6366F1' },
  sale_price: '349.90',
  cost_price: '420.00',
  stock: 3,
  min_stock: 10,
  reorder_point: null,
  critical_threshold: 10,
  stock_status: 'critical',
  image_url: null,
  is_active: true,
  created_at: '2026-11-01T10:00:00Z',
  updated_at: '2026-11-01T10:00:00Z',
};

function mockGet(products: Product[]) {
  return vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
    if (url === '/categories') return { data: [electronics] };
    if (url === '/products') return { data: { items: products, total: products.length, page: 1, page_size: 20 } };
    if (url === '/suppliers') {
      const items = [{ id: 4, name: 'Anadolu Elektronik', is_active: true }];
      return { data: { items, total: 1, page: 1, page_size: 100 } };
    }
    throw new Error(`unexpected GET ${url}`);
  });
}

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('ProductsPage', () => {
  it('shows cost and management actions to admins', async () => {
    signIn('admin');
    mockGet([mouse]);
    renderRoutes([{ path: '/products', element: <ProductsPage /> }], '/products');

    expect(await screen.findByText('Kablosuz Mouse')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: /Maliyet/ })).toBeInTheDocument();
    expect(screen.getByText('420,00 ₺')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Yeni Ürün/ })).toBeInTheDocument();
  });

  it('is read-only for warehouse staff and hides cost', async () => {
    signIn('warehouse');
    const { cost_price: _cost, ...withoutCost } = mouse;
    mockGet([withoutCost]);
    renderRoutes([{ path: '/products', element: <ProductsPage /> }], '/products');

    expect(await screen.findByText('Kablosuz Mouse')).toBeInTheDocument();
    expect(screen.queryByRole('columnheader', { name: /Maliyet/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Yeni Ürün/ })).not.toBeInTheDocument();
    expect(screen.queryByText('Düzenle')).not.toBeInTheDocument();
  });

  it('asks the API for active products sorted by name by default', async () => {
    signIn('admin');
    const get = mockGet([]);
    renderRoutes([{ path: '/products', element: <ProductsPage /> }], '/products');

    await waitFor(() => expect(get).toHaveBeenCalledWith('/products', expect.anything()));
    const call = get.mock.calls.find(([url]) => url === '/products');
    expect(call?.[1]?.params).toMatchObject({ page: 1, page_size: 20, is_active: 'true', sort: 'name' });
  });

  it('shows the SKU under the product name instead of a separate column', async () => {
    signIn('admin');
    mockGet([mouse]);
    renderRoutes([{ path: '/products', element: <ProductsPage /> }], '/products');

    const name = await screen.findByRole('link', { name: 'Kablosuz Mouse' });
    expect(name.closest('td')).toHaveTextContent('ELK-0001');
    expect(screen.queryByRole('columnheader', { name: /^SKU$/ })).not.toBeInTheDocument();
  });

  it('sorts by SKU when chosen in the Sıralama field', async () => {
    signIn('admin');
    const get = mockGet([]);
    renderRoutes([{ path: '/products', element: <ProductsPage /> }], '/products');
    await waitFor(() => expect(get).toHaveBeenCalledWith('/products', expect.anything()));

    fireEvent.mouseDown(screen.getByLabelText('Sıralama'));
    fireEvent.click(await screen.findByText('SKU (Z–A)'));
    fireEvent.click(screen.getByRole('button', { name: /Ara/ }));

    await waitFor(() => {
      const last = get.mock.calls.filter(([url]) => url === '/products').at(-1);
      expect(last?.[1]?.params).toMatchObject({ sort: '-sku' });
    });
  });
});

describe('ProductFormModal', () => {
  function renderModal(product: Product | null) {
    const onSaved = vi.fn();
    renderRoutes(
      [
        {
          path: '/',
          element: <ProductFormModal open product={product} onOpenChange={vi.fn()} onSaved={onSaved} />,
        },
      ],
      '/',
    );
    return onSaved;
  }

  it('warns when the sale price is below cost but still allows saving', async () => {
    signIn('admin');
    mockGet([]);
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: mouse });
    const onSaved = renderModal(mouse);

    expect(await screen.findByText('Satış fiyatı maliyetin altında (zararına satış).')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(put).toHaveBeenCalledWith(
      '/products/7',
      expect.objectContaining({ sku: 'ELK-0001', sale_price: '349.90', cost_price: '420.00' }),
    );
    expect(put.mock.calls[0][1]).not.toHaveProperty('initial_stock');
  });

  it('shows a taken SKU under the SKU field', async () => {
    signIn('admin');
    mockGet([]);
    vi.spyOn(api, 'put').mockRejectedValue(
      new ApiError(409, 'SKU_TAKEN', 'Bu SKU kullanılıyor.', [{ field: 'sku', message: 'Bu SKU kullanılıyor.' }]),
    );
    renderModal(mouse);

    fireEvent.click(await screen.findByRole('button', { name: 'Kaydet' }));

    const fieldError = await screen.findByText('Bu SKU kullanılıyor.');
    expect(fieldError.closest('.ant-form-item')).toHaveTextContent('SKU');
  });

  it('sends the default supplier and lead time', async () => {
    signIn('admin');
    mockGet([]);
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: mouse });
    const onSaved = renderModal({ ...mouse, supplier: { id: 4, name: 'Anadolu Elektronik' }, lead_time_days: 6 });

    expect(await screen.findByLabelText('Tedarik Süresi (gün)')).toHaveValue('6');
    await screen.findByTitle('Anadolu Elektronik');
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(put.mock.calls[0][1]).toMatchObject({ supplier_id: 4, lead_time_days: 6 });
  });

  it('keeps a deactivated supplier selectable on the product', async () => {
    signIn('admin');
    mockGet([]);
    renderModal({ ...mouse, supplier: { id: 9, name: 'Eski Tedarikçi' }, lead_time_days: null });

    expect(await screen.findByTitle('Eski Tedarikçi (pasif)')).toBeInTheDocument();
  });

  it.each(['http://cdn.example.com/a.jpg', '//cdn.example.com/a.jpg'])(
    'blocks saving a non-https image address (%s)',
    async (imageUrl) => {
      signIn('admin');
      mockGet([]);
      const put = vi.spyOn(api, 'put').mockResolvedValue({ data: mouse });
      renderModal(mouse);

      fireEvent.change(await screen.findByLabelText('Görsel Adresi'), { target: { value: imageUrl } });
      fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

      expect(await screen.findByText('Görsel adresi https:// ile başlamalıdır.')).toBeInTheDocument();
      expect(put).not.toHaveBeenCalled();
    },
  );

  it('saves an https image address', async () => {
    signIn('admin');
    mockGet([]);
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: mouse });
    const onSaved = renderModal(mouse);

    fireEvent.change(await screen.findByLabelText('Görsel Adresi'), {
      target: { value: 'https://cdn.example.com/a.jpg' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(screen.queryByText('Görsel adresi https:// ile başlamalıdır.')).not.toBeInTheDocument();
    expect(put.mock.calls[0][1]).toMatchObject({ image_url: 'https://cdn.example.com/a.jpg' });
  });

  it('keeps an unchanged legacy http image address editable', async () => {
    signIn('admin');
    mockGet([]);
    const legacy = { ...mouse, image_url: 'http://cdn.example.com/legacy.jpg' };
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: legacy });
    const onSaved = renderModal(legacy);

    fireEvent.change(await screen.findByLabelText('Ürün Adı'), { target: { value: 'Yeni Mouse' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(screen.queryByText('Görsel adresi https:// ile başlamalıdır.')).not.toBeInTheDocument();
    expect(put.mock.calls[0][1]).toMatchObject({
      name: 'Yeni Mouse',
      image_url: 'http://cdn.example.com/legacy.jpg',
    });
  });

  it('keeps a bundled demo photo path editable', async () => {
    signIn('admin');
    mockGet([]);
    const demo = { ...mouse, image_url: '/urun-gorselleri/elk-0001.webp' };
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: demo });
    const onSaved = renderModal(demo);

    fireEvent.change(await screen.findByLabelText('Ürün Adı'), { target: { value: 'Yeni Mouse' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(screen.queryByText('Geçerli bir adres girin.')).not.toBeInTheDocument();
    expect(put.mock.calls[0][1]).toMatchObject({ image_url: '/urun-gorselleri/elk-0001.webp' });
  });

  it('blocks changing a legacy http image address to another http address', async () => {
    signIn('admin');
    mockGet([]);
    const legacy = { ...mouse, image_url: 'http://cdn.example.com/legacy.jpg' };
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: legacy });
    renderModal(legacy);

    fireEvent.change(await screen.findByLabelText('Görsel Adresi'), {
      target: { value: 'http://cdn.example.com/other.jpg' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Görsel adresi https:// ile başlamalıdır.')).toBeInTheDocument();
    expect(put).not.toHaveBeenCalled();
  });

  it('blocks a non-https image address when adding', async () => {
    signIn('admin');
    mockGet([]);
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: mouse });
    renderModal(null);

    fireEvent.change(await screen.findByLabelText('Görsel Adresi'), {
      target: { value: 'http://cdn.example.com/a.jpg' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Görsel adresi https:// ile başlamalıdır.')).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('blocks a minimum stock above the server limit', async () => {
    signIn('admin');
    mockGet([]);
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: mouse });
    renderModal(mouse);

    fireEvent.change(await screen.findByLabelText('Minimum Stok'), { target: { value: '1000001' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    const fieldError = await screen.findByText('En fazla 1.000.000 olabilir.');
    expect(fieldError.closest('.ant-form-item')).toHaveTextContent('Minimum Stok');
    expect(put).not.toHaveBeenCalled();
  });

  it('accepts a minimum stock at the server limit', async () => {
    signIn('admin');
    mockGet([]);
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: mouse });
    const onSaved = renderModal(mouse);

    fireEvent.change(await screen.findByLabelText('Minimum Stok'), { target: { value: '1000000' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(screen.queryByText('En fazla 1.000.000 olabilir.')).not.toBeInTheDocument();
    expect(put.mock.calls[0][1]).toMatchObject({ min_stock: 1_000_000 });
  });

  it('blocks an initial stock above the server limit when adding', async () => {
    signIn('admin');
    mockGet([]);
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: mouse });
    renderModal(null);

    fireEvent.change(await screen.findByLabelText('Başlangıç Stoğu'), { target: { value: '1000001' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    const fieldError = await screen.findByText('En fazla 1.000.000 olabilir.');
    expect(fieldError.closest('.ant-form-item')).toHaveTextContent('Başlangıç Stoğu');
    expect(post).not.toHaveBeenCalled();
  });

  it('asks for the initial stock only when adding', async () => {
    signIn('admin');
    mockGet([]);
    renderModal(null);

    expect(await screen.findByLabelText('Başlangıç Stoğu')).toBeInTheDocument();
    expect(screen.getByText('Boş bırakılırsa otomatik üretilir.')).toBeInTheDocument();
  });
});

describe('CategoriesPage', () => {
  it('warns how many active products a category has before deactivating', async () => {
    signIn('admin');
    mockGet([]);
    renderRoutes([{ path: '/categories', element: <CategoriesPage /> }], '/categories');

    const row = (await screen.findByText('Elektronik')).closest('tr') as HTMLElement;
    await clickRowMenuItem(row, 'Pasife Al');

    expect(
      await screen.findByText('Bu kategoride 12 aktif ürün var. Ürünleri müşteri kataloğunda görünmez olur.'),
    ).toBeInTheDocument();
  });
});
