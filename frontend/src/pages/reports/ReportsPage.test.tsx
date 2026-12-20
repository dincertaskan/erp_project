import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api } from '@/api/client';
import { renderRoutes } from '@/test/render';
import { ReportsPage } from './ReportsPage';
import * as shared from './reportShared';

vi.mock('@ant-design/plots', () => ({
  Column: ({ data }: { data: unknown[] }) => <div data-testid="column-chart">{data.length} dönem</div>,
}));

const report = {
  rows: [
    {
      period: '2026-11-01',
      label: '01.11.2026',
      order_count: 0,
      quantity: 0,
      revenue: '0',
      cost: '0',
      gross_profit: '0',
    },
    {
      period: '2026-11-02',
      label: '02.11.2026',
      order_count: 2,
      quantity: 16,
      revenue: '250.00',
      cost: '160.00',
      gross_profit: '90.00',
    },
  ],
  totals: { order_count: 2, quantity: 16, revenue: '250.00', cost: '160.00', gross_profit: '90.00' },
};

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('ReportsPage', () => {
  it('shows totals, a chart for time groups and only lists after pressing Listele', async () => {
    const get = vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/categories') return { data: [] };
      return { data: report };
    });
    renderRoutes([{ path: '/reports', element: <ReportsPage /> }], '/reports');

    expect(await screen.findByText('Toplam')).toBeInTheDocument();
    expect(screen.getAllByText('250,00 ₺').length).toBeGreaterThan(0);
    expect(screen.getByTestId('column-chart')).toHaveTextContent('2 dönem');
    const salesCalls = () => get.mock.calls.filter(([url]) => url === '/reports/sales').length;
    const before = salesCalls();

    expect(screen.getByText('Gruplama (satırlar neye göre toplansın)')).toBeInTheDocument();
    const grouping = screen.getByRole('radiogroup', { name: 'Gruplama (satırlar neye göre toplansın)' });
    expect(
      within(grouping)
        .getAllByRole('radio')
        .map((r) => r.parentElement?.textContent),
    ).toEqual(['Gün', 'Hafta', 'Ay', 'Ürün', 'Kategori']);
    expect(screen.getByText(/^Güne göre, /)).toBeInTheDocument();
    expect(screen.queryByText(/Filtreler değişti/)).not.toBeInTheDocument();

    fireEvent.click(within(grouping).getByText('Kategori'));
    expect(salesCalls()).toBe(before);
    expect(screen.getByRole('status')).toHaveTextContent(
      /Filtreler değişti\. Tablo ve Excel dosyası son listelenen raporu gösteriyor \(Güne göre, /,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Listele' }));

    await waitFor(() =>
      expect(get).toHaveBeenLastCalledWith('/reports/sales', {
        params: expect.objectContaining({ group_by: 'category' }),
      }),
    );
    expect(await screen.findByText(/^Kategoriye göre, \d{2}\.\d{2}\.\d{4} – \d{2}\.\d{2}\.\d{4}$/)).toBeInTheDocument();
    expect(screen.queryByText(/Filtreler değişti/)).not.toBeInTheDocument();
  });

  it('exports the last listed report and says so when the filters changed since', async () => {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/categories') return { data: [] };
      return { data: report };
    });
    const download = vi.spyOn(shared, 'downloadReport').mockResolvedValue(undefined);
    renderRoutes([{ path: '/reports', element: <ReportsPage /> }], '/reports');
    await screen.findByText('Toplam');

    fireEvent.click(screen.getByRole('button', { name: "Excel'e Aktar" }));
    await waitFor(() => expect(download).toHaveBeenCalledTimes(1));
    expect(download).toHaveBeenLastCalledWith(
      '/reports/sales',
      expect.objectContaining({ group_by: 'day' }),
      'satis-raporu.xlsx',
    );
    expect(screen.queryByText(/Son listelenen rapor indirildi/)).not.toBeInTheDocument();

    fireEvent.click(
      within(screen.getByRole('radiogroup', { name: 'Gruplama (satırlar neye göre toplansın)' })).getByText('Ay'),
    );
    fireEvent.click(screen.getByRole('button', { name: "Excel'e Aktar" }));
    await waitFor(() => expect(download).toHaveBeenCalledTimes(2));
    expect(download).toHaveBeenLastCalledWith(
      '/reports/sales',
      expect.objectContaining({ group_by: 'day' }),
      'satis-raporu.xlsx',
    );
    expect(
      await screen.findByText(
        /Son listelenen rapor indirildi \(Güne göre, .*\)\. Yeni filtreler için önce Listele'ye basın\./,
      ),
    ).toBeInTheDocument();
  });

  it('shows an empty state when the range has no sales', async () => {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/categories') return { data: [] };
      return { data: { rows: [report.rows[0]], totals: { ...report.totals, order_count: 0 } } };
    });
    renderRoutes([{ path: '/reports', element: <ReportsPage /> }], '/reports');

    expect(await screen.findByText('Seçilen aralıkta kayıt yok.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Excel'e Aktar/ })).toBeDisabled();
  });
  it('gives the filters accessible names without changing their placeholders', async () => {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/categories') return { data: [] };
      return { data: report };
    });
    renderRoutes([{ path: '/reports', element: <ReportsPage /> }], '/reports');

    await screen.findByText('Toplam');
    expect(screen.getAllByLabelText('Tarih aralığı')).toHaveLength(2);
    expect(screen.getByRole('combobox', { name: 'Kategori filtresi' })).toBeInTheDocument();
    expect(screen.getByText('Kategori filtresi')).toBeInTheDocument();
    expect(screen.getByLabelText('Yalnızca seçilen kategorinin satışlarını gösterir')).toBeInTheDocument();
    expect(screen.getByRole('radiogroup', { name: 'Gruplama (satırlar neye göre toplansın)' })).toBeInTheDocument();
    expect(screen.getByText('Tümü')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: "Excel'e Aktar" })).toHaveTextContent("Excel'e Aktar");
  });

  it('notes that a category filter grouped by category gives a single row', async () => {
    vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
      if (url === '/categories') return { data: [{ id: 4, name: 'Elektronik', color: '#1677ff', is_active: true }] };
      return { data: report };
    });
    renderRoutes([{ path: '/reports', element: <ReportsPage /> }], '/reports');
    await screen.findByText('Toplam');
    const note = 'Kategori filtresi seçiliyken kategoriye göre gruplama tek satırlık bir rapor verir.';
    const grouping = screen.getByRole('radiogroup', { name: 'Gruplama (satırlar neye göre toplansın)' });

    fireEvent.click(within(grouping).getByText('Kategori'));
    expect(screen.queryByText(note)).not.toBeInTheDocument();

    fireEvent.mouseDown(screen.getByRole('combobox', { name: 'Kategori filtresi' }));
    fireEvent.click(await screen.findByTitle('Elektronik'));
    expect(screen.getByText(note)).toBeInTheDocument();

    fireEvent.click(within(grouping).getByText('Ürün'));
    expect(screen.queryByText(note)).not.toBeInTheDocument();
  });
});
