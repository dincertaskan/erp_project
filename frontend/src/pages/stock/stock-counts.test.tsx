import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError } from '@/api/client';
import type { StockCountDetail, StockCountLine, StockCountListItem } from '@/api/stockCounts';
import type { Product } from '@/api/types';
import { renderRoutes } from '@/test/render';
import { StockCountDetailPage } from './StockCountDetailPage';
import { StockCountsPage } from './StockCountsPage';

const user = { id: 2, full_name: 'Ayşe Kaya' };

const line = (id: number, name: string, system: number, counted: number, reserved = 0): StockCountLine => ({
  id,
  product: { id: id * 10, sku: `SKU-${id}`, name },
  counted_qty: counted,
  system_qty: system,
  reserved_qty: reserved,
  expected_qty: system + reserved,
  difference: counted - system - reserved,
  counted_at: '2026-11-28T09:00:00Z',
  movement_id: null,
});

function draft(lines: StockCountLine[]): StockCountDetail {
  return {
    id: 5,
    status: 'draft',
    note: 'A rafı',
    created_by: user,
    closed_by: null,
    created_at: '2026-11-28T08:00:00Z',
    completed_at: null,
    cancelled_at: null,
    line_count: lines.length,
    difference_count: lines.filter((l) => l.difference !== 0).length,
    lines,
  };
}

const sampleLines = () => [line(1, 'Kablosuz Mouse', 10, 13), line(2, 'USB Kablo', 10, 6), line(3, 'Klavye', 4, 4)];

function renderDetail(initial: StockCountDetail) {
  let current = initial;
  const get = vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
    if (url === '/stock/counts/5') return { data: current };
    if (url === '/products') {
      const items = [{ id: 70, sku: 'ELK-0070', name: 'Monitör', stock: 3 } as Product];
      return { data: { items, total: 1, page: 1, page_size: 20 } };
    }
    throw new ApiError(404, 'NOT_FOUND', 'Sayım bulunamadı.');
  });
  const view = renderRoutes(
    [
      { path: '/stock/counts/:id', element: <StockCountDetailPage /> },
      { path: '/stock/counts', element: <p>Sayım listesi</p> },
    ],
    '/stock/counts/5',
  );
  return { ...view, get, update: (next: StockCountDetail) => (current = next) };
}

async function confirmDialog(button: string) {
  fireEvent.click(screen.getByRole('button', { name: button }));
  const dialog = await screen.findByRole('dialog');
  fireEvent.click(within(dialog).getByRole('button', { name: button }));
  return dialog;
}

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('StockCountsPage', () => {
  const sessions: StockCountListItem[] = [
    { ...draft([]), line_count: 4, difference_count: 0 },
    {
      ...draft([]),
      id: 3,
      status: 'completed',
      note: null,
      closed_by: user,
      completed_at: '2026-11-27T17:00:00Z',
      line_count: 12,
      difference_count: 2,
    },
  ];

  it('lists sessions with their status and differences', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({ data: { items: sessions, total: 2, page: 1, page_size: 20 } });
    renderRoutes([{ path: '/stock/counts', element: <StockCountsPage /> }], '/stock/counts');

    expect(await screen.findByRole('link', { name: 'Sayım #5' })).toHaveAttribute('href', '/stock/counts/5');
    const completed = screen.getByRole('link', { name: 'Sayım #3' }).closest('tr') as HTMLElement;
    expect(within(completed).getByText('Tamamlandı')).toBeInTheDocument();
    expect(within(completed).getByText('12')).toBeInTheDocument();
    expect(within(completed).getByText('2')).toBeInTheDocument();
    expect(screen.getAllByText('Açık').length).toBeGreaterThan(0);
  });

  it('opens a new session with a note and goes to it', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({ data: { items: [], total: 0, page: 1, page_size: 20 } });
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: draft([]) });
    const { router } = renderRoutes(
      [
        { path: '/stock/counts', element: <StockCountsPage /> },
        { path: '/stock/counts/:id', element: <p>Sayım ekranı</p> },
      ],
      '/stock/counts',
    );

    fireEvent.click(screen.getByRole('button', { name: /Yeni Sayım/ }));
    fireEvent.change(await screen.findByLabelText('Not'), { target: { value: ' A rafı ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Sayımı Başlat' }));

    expect(await screen.findByText('Sayım ekranı')).toBeInTheDocument();
    expect(post).toHaveBeenCalledWith('/stock/counts', { note: 'A rafı' });
    expect(router.state.location.pathname).toBe('/stock/counts/5');
  });
});

describe('StockCountDetailPage', () => {
  it('shows system stock, counted quantity and the signed difference', async () => {
    renderDetail(draft(sampleLines()));

    const mouse = (await screen.findByRole('link', { name: 'Kablosuz Mouse' })).closest('tr') as HTMLElement;
    expect(within(mouse).getByText('+3')).toBeInTheDocument();
    const cable = screen.getByRole('link', { name: 'USB Kablo' }).closest('tr') as HTMLElement;
    expect(within(cable).getByText('−4')).toBeInTheDocument();
    expect(screen.getByLabelText('USB Kablo sayılan miktar')).toHaveValue('6');
  });

  it('expects the units of preparing orders on the shelf', async () => {
    renderDetail(draft([line(1, 'Kablosuz Mouse', 7, 10, 3)]));

    const row = (await screen.findByRole('link', { name: 'Kablosuz Mouse' })).closest('tr') as HTMLElement;
    const cells = within(row)
      .getAllByRole('cell')
      .map((cell) => cell.textContent);
    // SKU, Ürün, Sistem Stoğu, Hazırlanan Siparişlerde, Beklenen, Sayılan, Fark
    expect(cells.slice(2, 5)).toEqual(['7', '3', '10']);
    expect(within(row).getByText('0')).toBeInTheDocument();
    expect(screen.getAllByText('Hazırlanan Siparişlerde').length).toBeGreaterThan(0);
    expect(screen.getByText(/Beklenen = sistem stoğu \+ hazırlanan siparişlerdeki ürünler/)).toBeInTheDocument();
  });

  it('explains when approved orders need more than was counted', async () => {
    renderDetail(draft([line(1, 'Kablosuz Mouse', 1, 2, 5)]));
    const text =
      'Onaylanmış ve henüz kargolanmamış siparişler sayılandan fazla ürün gerektiriyor: SKU-1 (sayılan 2, siparişlerde 5).';
    vi.spyOn(api, 'post').mockRejectedValue(
      new ApiError(409, 'STOCK_COUNT_BELOW_RESERVED', text, [
        { product_id: 10, sku: 'SKU-1', name: 'Kablosuz Mouse', counted: 2, reserved: 5 },
      ]),
    );
    await screen.findByRole('link', { name: 'Kablosuz Mouse' });

    await confirmDialog('Sayımı Tamamla');

    expect(await screen.findByText(text)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Sayımı Tamamla' })).toBeInTheDocument();
  });

  it('adds a searched product with its counted quantity', async () => {
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: {} });
    const { get } = renderDetail(draft([]));
    expect(await screen.findByText('Henüz ürün sayılmadı.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Sayımı Tamamla' })).toBeDisabled();

    const select = screen.getByRole('combobox');
    fireEvent.focus(select);
    fireEvent.mouseDown(select);
    fireEvent.change(select, { target: { value: 'mon' } });
    fireEvent.click(await screen.findByTitle('ELK-0070 · Monitör', {}, { timeout: 2000 }));
    fireEvent.change(screen.getByLabelText('Sayılan miktar'), { target: { value: '7' } });
    fireEvent.click(screen.getByRole('button', { name: /Ekle/ }));

    await waitFor(() => expect(put).toHaveBeenCalledWith('/stock/counts/5/lines', { product_id: 70, counted_qty: 7 }));
    expect(get).toHaveBeenCalledWith(
      '/products',
      expect.objectContaining({ params: expect.objectContaining({ search: 'mon' }) }),
    );
  });

  it('saves an edited row quantity on Enter and removes a row', async () => {
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: {} });
    const del = vi.spyOn(api, 'delete').mockResolvedValue({ data: null });
    renderDetail(draft(sampleLines()));

    const input = await screen.findByLabelText('Klavye sayılan miktar');
    fireEvent.change(input, { target: { value: '2' } });
    fireEvent.keyDown(input, { key: 'Enter', code: 'Enter', keyCode: 13 });
    await waitFor(() => expect(put).toHaveBeenCalledWith('/stock/counts/5/lines', { product_id: 30, counted_qty: 2 }));

    fireEvent.click(screen.getByRole('button', { name: 'USB Kablo sayımdan çıkar' }));
    await waitFor(() => expect(del).toHaveBeenCalledWith('/stock/counts/5/lines/20'));
  });

  it('confirms before completing and then shows the closed session read-only', async () => {
    const { update } = renderDetail(draft(sampleLines()));
    const completed: StockCountDetail = {
      ...draft(sampleLines()),
      status: 'completed',
      closed_by: user,
      completed_at: '2026-11-28T10:00:00Z',
    };
    const post = vi.spyOn(api, 'post').mockImplementation(async () => {
      update(completed);
      return { data: completed };
    });
    await screen.findByRole('link', { name: 'Kablosuz Mouse' });

    const dialog = await confirmDialog('Sayımı Tamamla');

    expect(dialog).toHaveTextContent('3 ürün sayıldı, 2 üründe fark var.');
    await waitFor(() => expect(post).toHaveBeenCalledWith('/stock/counts/5/complete'));
    expect(await screen.findByText(/üründeki fark stoğa işlendi/)).toBeInTheDocument();
    expect(screen.queryByLabelText('Klavye sayılan miktar')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Sayımı Tamamla' })).not.toBeInTheDocument();
    expect(screen.getByText('Tamamlayan')).toBeInTheDocument();
  });

  it('shows the server message when completion is rejected', async () => {
    renderDetail(draft(sampleLines()));
    vi.spyOn(api, 'post').mockRejectedValue(
      new ApiError(409, 'STOCK_COUNT_CLOSED', 'Tamamlanmış ya da iptal edilmiş sayım değiştirilemez.'),
    );
    await screen.findByRole('link', { name: 'Kablosuz Mouse' });

    await confirmDialog('Sayımı Tamamla');

    expect(await screen.findByText('Tamamlanmış ya da iptal edilmiş sayım değiştirilemez.')).toBeInTheDocument();
  });

  it('cancels a session after confirmation', async () => {
    const cancelled: StockCountDetail = { ...draft(sampleLines()), status: 'cancelled', closed_by: user };
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: cancelled });
    renderDetail(draft(sampleLines()));
    await screen.findByRole('link', { name: 'Kablosuz Mouse' });

    await confirmDialog('Sayımı İptal Et');

    await waitFor(() => expect(post).toHaveBeenCalledWith('/stock/counts/5/cancel'));
    expect(await screen.findByText('İptal Eden')).toBeInTheDocument();
  });

  it('tells when the session does not exist', async () => {
    vi.spyOn(api, 'get').mockRejectedValue(new ApiError(404, 'NOT_FOUND', 'Sayım bulunamadı.'));
    renderRoutes([{ path: '/stock/counts/:id', element: <StockCountDetailPage /> }], '/stock/counts/99');

    expect(await screen.findByText('Sayım bulunamadı')).toBeInTheDocument();
  });
});
