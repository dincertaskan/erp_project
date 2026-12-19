import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { App, ConfigProvider } from 'antd';
import trTR from 'antd/locale/tr_TR';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from '@/api/client';
import { StockPage } from '@/pages/stock/StockPage';

vi.mock('@/api/client', async () => {
  const actual = await vi.importActual<typeof import('@/api/client')>('@/api/client');
  return {
    ...actual,
    api: {
      get: vi.fn(),
      post: vi.fn(),
    },
  };
});

vi.mock('@/api/catalog', () => ({
  toSortParam: vi.fn(() => undefined),
  useCategories: vi.fn(() => ({ data: [] })),
}));

vi.mock('@/api/stock', () => ({
  useStockSummary: vi.fn(() => ({
    data: { active_products: 1, critical_count: 0, today_movements: 0 },
  })),
}));

vi.mock('@/auth/useAuth', () => ({
  useAuth: vi.fn(() => ({
    user: { id: 1, full_name: 'Mert Taş', role: 'admin' },
  })),
}));

function renderStockPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <ConfigProvider locale={trTR}>
        <App>
          <MemoryRouter>
            <StockPage />
          </MemoryRouter>
        </App>
      </ConfigProvider>
    </QueryClientProvider>,
  );
}

describe('PBI-57 Barcode scanning on StockPage', () => {
  afterEach(() => {
    vi.clearAllMocks();
  });

  it('opens StockMovementModal when a barcode/SKU matches a single active product', async () => {
    const product = {
      id: 10,
      sku: 'BDM-001',
      name: 'Ferragnes Badem',
      stock: 45,
      min_stock: 10,
      critical_threshold: 15,
      stock_status: 'sufficient',
      image_url: null,
      category: { id: 1, name: 'Kuruyemiş' },
      last_movement_at: null,
    };

    vi.mocked(api.get).mockResolvedValue({
      data: { items: [product], total: 1 },
    });

    renderStockPage();

    fireEvent.click(screen.getByRole('button', { name: /barkod tara/i }));

    const manualInput = await screen.findByPlaceholderText(/örn: elk-0001/i);
    fireEvent.change(manualInput, { target: { value: 'BDM-001' } });
    fireEvent.click(screen.getByRole('button', { name: /^bul$/i }));

    await waitFor(() => {
      expect(screen.getByText('Stok İşlemi')).toBeInTheDocument();
      expect(screen.getByText(/ferragnes badem/i)).toBeInTheDocument();
    });
  });

  it('shows a fallback warning when camera is unavailable and keeps search working', async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: { items: [], total: 0 },
    });

    renderStockPage();

    fireEvent.click(screen.getByRole('button', { name: /barkod tara/i }));

    expect(await screen.findByText(/kamera erişimi desteklenmiyor|kamera başlatılamadı/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /kapat/i }));

    const searchInput = screen.getByPlaceholderText(/ürün adı veya ürün kodu \(sku\) ile arayın/i);
    fireEvent.change(searchInput, { target: { value: 'MANUEL-SKU' } });
    fireEvent.keyDown(searchInput, { key: 'Enter', code: 'Enter' });

    await waitFor(() => {
      expect(api.get).toHaveBeenCalled();
    });
  });
});
