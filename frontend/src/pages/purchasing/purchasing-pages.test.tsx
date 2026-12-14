import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError } from '@/api/client';
import type { PurchaseOrderDetail, PurchaseOrderLine, Supplier } from '@/api/purchasing';
import type { CurrentUser, Product } from '@/api/types';
import type { AuthContextValue } from '@/auth/context';
import { renderRoutes } from '@/test/render';
import type { UserRole } from '@/utils/labels';
import { PurchaseOrderDetailPage } from './PurchaseOrderDetailPage';
import { PurchaseOrdersPage } from './PurchaseOrdersPage';
import { SuppliersPage } from './SuppliersPage';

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
    full_name: 'Ayşe Kaya',
    email: 'ayse@example.com',
    role,
    is_active: true,
    created_at: '2026-11-01T10:00:00Z',
    last_login_at: null,
    customer: null,
  } satisfies CurrentUser;
}

const anadolu: Supplier = {
  id: 4,
  name: 'Anadolu Elektronik',
  contact_name: 'Mehmet Yılmaz',
  phone: '0212 555 00 00',
  email: 'satis@anadolu.example',
  address: null,
  note: null,
  is_active: true,
  created_at: '2026-11-01T10:00:00Z',
  updated_at: '2026-11-01T10:00:00Z',
  product_count: 3,
};

const line = (id: number, name: string, quantity: number, received = 0): PurchaseOrderLine => ({
  id,
  product: { id: id * 10, sku: `SKU-${id}`, name },
  quantity,
  unit_cost: '10.00',
  line_total: (quantity * 10).toFixed(2),
  received_qty: received,
  remaining_qty: quantity - received,
});

function purchaseOrder(overrides: Partial<PurchaseOrderDetail> = {}): PurchaseOrderDetail {
  return {
    id: 12,
    code: 'SAT-2026-000012',
    status: 'ordered',
    supplier: { id: 4, name: 'Anadolu Elektronik' },
    order_date: '2026-12-01',
    expected_date: '2026-12-08',
    is_late: false,
    line_count: 2,
    total_cost: '140.00',
    created_at: '2026-12-01T09:00:00Z',
    note: 'Acil',
    created_by: { id: 1, full_name: 'Ayşe Kaya' },
    sent_at: '2026-12-01T09:05:00Z',
    received_at: null,
    cancelled_at: null,
    lines: [line(1, 'Kablosuz Mouse', 10), line(2, 'USB Kablo', 4)],
    history: [
      {
        from_status: null,
        to_status: 'draft',
        changed_by: { id: 1, full_name: 'Ayşe Kaya' },
        changed_at: '2026-12-01T09:00:00Z',
      },
      {
        from_status: 'draft',
        to_status: 'ordered',
        changed_by: { id: 1, full_name: 'Ayşe Kaya' },
        changed_at: '2026-12-01T09:05:00Z',
      },
    ],
    ...overrides,
  };
}

const page = <T,>(items: T[]) => ({ data: { items, total: items.length, page: 1, page_size: 20 } });

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('SuppliersPage', () => {
  it('lists suppliers with contact details for warehouse staff without edit actions', async () => {
    signIn('warehouse');
    vi.spyOn(api, 'get').mockResolvedValue(page([anadolu]));
    renderRoutes([{ path: '/suppliers', element: <SuppliersPage /> }], '/suppliers');

    const row = (await screen.findByText('Anadolu Elektronik')).closest('tr') as HTMLElement;
    expect(within(row).getByText('Mehmet Yılmaz')).toBeInTheDocument();
    expect(within(row).getByText('3')).toBeInTheDocument();
    expect(within(row).getByText('Aktif')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Yeni Tedarikçi/ })).not.toBeInTheDocument();
    expect(within(row).queryByRole('button', { name: 'Düzenle' })).not.toBeInTheDocument();
  });

  it('lets admins add a supplier and sends empty fields as null', async () => {
    signIn('admin');
    vi.spyOn(api, 'get').mockResolvedValue(page([]));
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: anadolu });
    renderRoutes([{ path: '/suppliers', element: <SuppliersPage /> }], '/suppliers');

    fireEvent.click(await screen.findByRole('button', { name: /Yeni Tedarikçi/ }));
    fireEvent.change(await screen.findByLabelText('Tedarikçi Adı'), { target: { value: 'Yeni Tedarik' } });
    fireEvent.change(screen.getByLabelText('Telefon'), { target: { value: '0216 000 00 00' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/suppliers', {
        name: 'Yeni Tedarik',
        contact_name: null,
        phone: '0216 000 00 00',
        email: null,
        address: null,
        note: null,
        is_active: true,
      }),
    );
  });

  it('shows a taken name under the name field', async () => {
    signIn('admin');
    vi.spyOn(api, 'get').mockResolvedValue(page([anadolu]));
    const message = 'Bu isimde bir tedarikçi zaten var.';
    vi.spyOn(api, 'put').mockRejectedValue(
      new ApiError(409, 'SUPPLIER_NAME_TAKEN', message, [{ field: 'name', message }]),
    );
    renderRoutes([{ path: '/suppliers', element: <SuppliersPage /> }], '/suppliers');

    const row = (await screen.findByText('Anadolu Elektronik')).closest('tr') as HTMLElement;
    fireEvent.click(within(row).getByRole('button', { name: 'Düzenle' }));
    expect(await screen.findByLabelText('Tedarikçi Adı')).toHaveValue('Anadolu Elektronik');
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    const error = await screen.findByText(message);
    expect(error.closest('.ant-form-item')).toHaveTextContent('Tedarikçi Adı');
  });

  it('deactivates a supplier after confirmation', async () => {
    signIn('admin');
    vi.spyOn(api, 'get').mockResolvedValue(page([anadolu]));
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: { ...anadolu, is_active: false } });
    renderRoutes([{ path: '/suppliers', element: <SuppliersPage /> }], '/suppliers');

    const row = (await screen.findByText('Anadolu Elektronik')).closest('tr') as HTMLElement;
    fireEvent.click(within(row).getByRole('button', { name: 'Pasife Al' }));
    const confirm = await screen.findByText('Pasif tedarikçiye yeni satın alma siparişi verilemez.');
    fireEvent.click(within(confirm.closest('.ant-popover') as HTMLElement).getByRole('button', { name: 'Pasife Al' }));

    await waitFor(() => expect(patch).toHaveBeenCalledWith('/suppliers/4/status', { is_active: false }));
  });
});

describe('PurchaseOrdersPage', () => {
  it('lists orders with status, total and a late marker', async () => {
    signIn('warehouse');
    const draft = purchaseOrder({
      id: 13,
      code: 'SAT-2026-000013',
      status: 'draft',
      order_date: null,
      expected_date: null,
    });
    const late = purchaseOrder({ is_late: true });
    vi.spyOn(api, 'get').mockResolvedValue(page([draft, late]));
    renderRoutes([{ path: '/purchase-orders', element: <PurchaseOrdersPage /> }], '/purchase-orders');

    const lateRow = (await screen.findByRole('link', { name: 'SAT-2026-000012' })).closest('tr') as HTMLElement;
    expect(within(lateRow).getByText('Sipariş Verildi')).toBeInTheDocument();
    expect(within(lateRow).getByText('140,00 ₺')).toBeInTheDocument();
    expect(within(lateRow).getByText('08.12.2026 · Gecikti')).toBeInTheDocument();
    const draftRow = screen.getByRole('link', { name: 'SAT-2026-000013' }).closest('tr') as HTMLElement;
    expect(within(draftRow).getByText('Gönderilince hesaplanır')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Yeni Satın Alma/ })).not.toBeInTheDocument();
  });

  it('creates a draft from the form and opens it', async () => {
    signIn('admin');
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/suppliers') return page([anadolu]);
      if (url === '/products') return page([{ id: 70, sku: 'ELK-0070', name: 'Monitör' } as Product]);
      return page([]);
    });
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: purchaseOrder({ id: 40, status: 'draft' }) });
    const { router } = renderRoutes(
      [
        { path: '/purchase-orders', element: <PurchaseOrdersPage /> },
        { path: '/purchase-orders/:id', element: <p>Taslak ekranı</p> },
      ],
      '/purchase-orders',
    );

    fireEvent.click(await screen.findByRole('button', { name: /Yeni Satın Alma/ }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.mouseDown(within(dialog).getAllByRole('combobox')[0]);
    fireEvent.click(await screen.findByTitle('Anadolu Elektronik'));
    const productSelect = within(dialog).getAllByRole('combobox')[1];
    fireEvent.focus(productSelect);
    fireEvent.mouseDown(productSelect);
    fireEvent.click(await screen.findByTitle('ELK-0070 · Monitör'));
    fireEvent.change(within(dialog).getByLabelText('Miktar 1'), { target: { value: '25' } });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Taslak ekranı')).toBeInTheDocument();
    expect(post).toHaveBeenCalledWith('/purchase-orders', {
      supplier_id: 4,
      expected_date: null,
      note: null,
      lines: [{ product_id: 70, quantity: 25, unit_cost: null }],
    });
    expect(router.state.location.pathname).toBe('/purchase-orders/40');
  });

  it('requires a supplier and a quantity', async () => {
    signIn('admin');
    vi.spyOn(api, 'get').mockResolvedValue(page([]));
    const post = vi.spyOn(api, 'post');
    renderRoutes([{ path: '/purchase-orders', element: <PurchaseOrdersPage /> }], '/purchase-orders');

    fireEvent.click(await screen.findByRole('button', { name: /Yeni Satın Alma/ }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.click(within(dialog).getByRole('button', { name: 'Kaydet' }));

    expect(await within(dialog).findByText('Tedarikçi seçin.')).toBeInTheDocument();
    expect(within(dialog).getByText('Miktar girin.')).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });
});

describe('PurchaseOrderDetailPage', () => {
  function renderDetail(initial: PurchaseOrderDetail) {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/purchase-orders/12') return { data: initial };
      if (url === '/suppliers') return page([anadolu]);
      throw new ApiError(404, 'NOT_FOUND', 'Satın alma siparişi bulunamadı.');
    });
    return renderRoutes(
      [
        { path: '/purchase-orders/:id', element: <PurchaseOrderDetailPage /> },
        { path: '/purchase-orders', element: <p>Liste</p> },
      ],
      '/purchase-orders/12',
    );
  }

  async function confirm(button: string) {
    fireEvent.click(await screen.findByRole('button', { name: button }));
    const dialog = await screen.findByRole('dialog');
    const buttons = within(dialog).getAllByRole('button');
    fireEvent.click(buttons[buttons.length - 1]);
  }

  it('shows lines, the status history and a late warning', async () => {
    signIn('warehouse');
    renderDetail(purchaseOrder({ is_late: true }));

    const mouse = (await screen.findByRole('link', { name: 'Kablosuz Mouse' })).closest('tr') as HTMLElement;
    expect(within(mouse).getByText('100,00 ₺')).toBeInTheDocument();
    expect(screen.getByText('Gecikti')).toBeInTheDocument();
    expect(screen.getByText(/Beklenen teslim tarihi \(08\.12\.2026\) geçti/)).toBeInTheDocument();
    expect(screen.getByText('Taslak')).toBeInTheDocument();
    expect(screen.getAllByText('Sipariş Verildi').length).toBeGreaterThan(1);
    expect(document.title).toBe('SAT-2026-000012 · Akıllı ERP');
  });

  it('lets warehouse staff receive everything that is left', async () => {
    signIn('warehouse');
    renderDetail(purchaseOrder());
    const post = vi.spyOn(api, 'post').mockResolvedValue({
      data: purchaseOrder({
        status: 'received',
        lines: [line(1, 'Kablosuz Mouse', 10, 10), line(2, 'USB Kablo', 4, 4)],
      }),
    });

    expect(screen.queryByRole('button', { name: 'Siparişi Gönder' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'İptal Et' })).not.toBeInTheDocument();
    fireEvent.click(await screen.findByRole('button', { name: 'Teslim Al' }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByText(/Tüm kalan miktarlar teslim alınacak/)).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole('button', { name: 'Teslim Al' }));

    await waitFor(() => expect(post).toHaveBeenCalledWith('/purchase-orders/12/receive', {}));
    expect(await screen.findByText('Sipariş teslim alındı; stok güncellendi.')).toBeInTheDocument();
  });

  it('sends only the changed quantities for a partial receipt', async () => {
    signIn('warehouse');
    renderDetail(purchaseOrder({ lines: [line(1, 'Kablosuz Mouse', 10, 4), line(2, 'USB Kablo', 4)] }));
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: purchaseOrder({ status: 'partially_received' }) });

    fireEvent.click(await screen.findByRole('button', { name: 'Teslim Al' }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByLabelText('Kablosuz Mouse gelen miktar')).toHaveValue('6');
    fireEvent.change(within(dialog).getByLabelText('USB Kablo gelen miktar'), { target: { value: '0' } });
    expect(within(dialog).getByText(/Toplam 6 adet teslim alınacak/)).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole('button', { name: 'Teslim Al' }));

    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/purchase-orders/12/receive', { lines: [{ line_id: 1, quantity: 6 }] }),
    );
    expect(await screen.findByText('Kısmi teslim stoğa işlendi.')).toBeInTheDocument();
  });

  it('keeps the receive dialog open and shows the server message when the receipt is rejected', async () => {
    signIn('warehouse');
    renderDetail(purchaseOrder());
    const post = vi
      .spyOn(api, 'post')
      .mockRejectedValue(new ApiError(409, 'PURCHASE_ORDER_ALREADY_RECEIVED', 'Bu sipariş zaten teslim alındı.'));

    fireEvent.click(await screen.findByRole('button', { name: 'Teslim Al' }));
    const dialog = await screen.findByRole('dialog', { name: 'SAT-2026-000012 Teslim Al' });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Teslim Al' }));

    await waitFor(() => expect(post).toHaveBeenCalledWith('/purchase-orders/12/receive', {}));
    expect(await screen.findByText('Bu sipariş zaten teslim alındı.')).toBeInTheDocument();
    expect(screen.getByRole('dialog', { name: 'SAT-2026-000012 Teslim Al' })).toBeInTheDocument();
    expect(screen.queryByText('Sipariş teslim alındı; stok güncellendi.')).not.toBeInTheDocument();
  });

  it('lets admins send a draft after confirmation', async () => {
    signIn('admin');
    renderDetail(purchaseOrder({ status: 'draft', order_date: null, expected_date: null }));
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: purchaseOrder() });

    expect(await screen.findByRole('button', { name: 'Düzenle' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Teslim Al' })).not.toBeInTheDocument();
    await confirm('Siparişi Gönder');

    await waitFor(() => expect(post).toHaveBeenCalledWith('/purchase-orders/12/send'));
    expect(await screen.findByText('Sipariş verildi.')).toBeInTheDocument();
  });

  it('lets admins cancel an open order', async () => {
    signIn('admin');
    renderDetail(purchaseOrder());
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: purchaseOrder({ status: 'cancelled' }) });

    await confirm('İptal Et');

    await waitFor(() => expect(post).toHaveBeenCalledWith('/purchase-orders/12/cancel'));
    expect(await screen.findByText('Sipariş iptal edildi.')).toBeInTheDocument();
  });

  it('opens the draft in the edit form', async () => {
    signIn('admin');
    renderDetail(purchaseOrder({ status: 'draft' }));
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: purchaseOrder({ status: 'draft', note: 'Yeni' }) });

    fireEvent.click(await screen.findByRole('button', { name: 'Düzenle' }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByLabelText('Miktar 1')).toHaveValue('10');
    fireEvent.click(within(dialog).getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(put).toHaveBeenCalled());
    expect(put.mock.calls[0][0]).toBe('/purchase-orders/12');
    expect(put.mock.calls[0][1]).toMatchObject({
      supplier_id: 4,
      expected_date: '2026-12-08',
      lines: [
        { product_id: 10, quantity: 10, unit_cost: '10.00' },
        { product_id: 20, quantity: 4, unit_cost: '10.00' },
      ],
    });
  });

  it('shows a not-found state', async () => {
    signIn('admin');
    vi.spyOn(api, 'get').mockRejectedValue(new ApiError(404, 'NOT_FOUND', 'Satın alma siparişi bulunamadı.'));
    renderRoutes([{ path: '/purchase-orders/:id', element: <PurchaseOrderDetailPage /> }], '/purchase-orders/99');

    expect(await screen.findByText('Satın alma siparişi bulunamadı')).toBeInTheDocument();
  });
});
