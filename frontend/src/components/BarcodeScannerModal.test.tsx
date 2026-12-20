import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { App, ConfigProvider } from 'antd';
import trTR from 'antd/locale/tr_TR';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { api } from '@/api/client';
import { StockPage } from '@/pages/stock/StockPage';
import { BarcodeScannerModal } from './BarcodeScannerModal';

const cameraUnavailableMessages = {
  unsupported:
    'Kamera kullanılamıyor: bu tarayıcı ya da bağlantı kamerayı desteklemiyor. Barkodu elle yazıp Ara’ya basın.',
  denied: 'Kamera izni verilmedi. Barkodu elle yazıp Ara’ya basın.',
  failed: 'Kamera açılamadı. Barkodu elle yazıp Ara’ya basın.',
  noDetector: 'Bu tarayıcı kamerayla barkod okumayı desteklemiyor. Barkodu elle yazıp Ara’ya basın.',
};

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
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: /^ara$/i }));

    await waitFor(() => {
      expect(screen.getByText('Stok Girişi')).toBeInTheDocument();
      expect(screen.getByText(/ferragnes badem/i)).toBeInTheDocument();
    });
  });

  it('shows a fallback warning when camera is unavailable and keeps search working', async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: { items: [], total: 0 },
    });

    renderStockPage();

    fireEvent.click(screen.getByRole('button', { name: /barkod tara/i }));

    expect(await screen.findByText(cameraUnavailableMessages.unsupported)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /kapat/i }));

    const searchInput = screen.getByPlaceholderText(/ürün adı veya ürün kodu \(sku\) ile arayın/i);
    fireEvent.change(searchInput, { target: { value: 'MANUEL-SKU' } });
    fireEvent.keyDown(searchInput, { key: 'Enter', code: 'Enter' });

    await waitFor(() => {
      expect(api.get).toHaveBeenCalled();
    });
  });
});

describe('BarcodeScannerModal camera fallback', () => {
  const originalMediaDevices = Object.getOwnPropertyDescriptor(navigator, 'mediaDevices');
  const originalSecure = Object.getOwnPropertyDescriptor(window, 'isSecureContext');

  function setMediaDevices(value: unknown) {
    Object.defineProperty(navigator, 'mediaDevices', { value, configurable: true });
  }

  function setSecureContext(value: boolean) {
    Object.defineProperty(window, 'isSecureContext', { value, configurable: true });
  }

  beforeEach(() => {
    // Kamera akışını sınamak için barkod algılayıcısı olan bir tarayıcı varsayılır.
    (window as unknown as Record<string, unknown>).BarcodeDetector = class {
      detect = vi.fn().mockResolvedValue([]);
    };
  });

  afterEach(() => {
    delete (window as unknown as Record<string, unknown>).BarcodeDetector;
    vi.restoreAllMocks();
    if (originalMediaDevices) Object.defineProperty(navigator, 'mediaDevices', originalMediaDevices);
    else delete (navigator as unknown as Record<string, unknown>).mediaDevices;
    if (originalSecure) Object.defineProperty(window, 'isSecureContext', originalSecure);
    else delete (window as unknown as Record<string, unknown>).isSecureContext;
  });

  function renderScanner(onDetected = vi.fn()) {
    render(
      <ConfigProvider locale={trTR}>
        <BarcodeScannerModal open onClose={vi.fn()} onDetected={onDetected} />
      </ConfigProvider>,
    );
    return onDetected;
  }

  async function expectManualEntry(message: string) {
    expect(await screen.findByText(message)).toBeInTheDocument();
    expect(screen.queryByTestId('camera-preview')).not.toBeInTheDocument();
    const input = screen.getByLabelText('Barkodu elle yazın');
    await waitFor(() => expect(input).toHaveFocus());
    return input;
  }

  it('goes straight to manual entry when the browser has no camera API', async () => {
    setMediaDevices(undefined);
    const onDetected = renderScanner();

    const input = await expectManualEntry(cameraUnavailableMessages.unsupported);
    fireEvent.change(input, { target: { value: ' ELK-0001 ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Ara' }));

    expect(onDetected).toHaveBeenCalledWith('ELK-0001');
  });

  it('goes straight to manual entry without asking for the camera when barcode detection is unsupported', async () => {
    delete (window as unknown as Record<string, unknown>).BarcodeDetector;
    const getUserMedia = vi.fn();
    setMediaDevices({ getUserMedia });
    renderScanner();

    await expectManualEntry(cameraUnavailableMessages.noDetector);
    expect(getUserMedia).not.toHaveBeenCalled();
  });

  it('treats a browser without getUserMedia as unsupported', async () => {
    setMediaDevices({});
    renderScanner();

    await expectManualEntry(cameraUnavailableMessages.unsupported);
  });

  it('does not ask for the camera outside a secure context', async () => {
    const getUserMedia = vi.fn();
    setMediaDevices({ getUserMedia });
    setSecureContext(false);
    renderScanner();

    await expectManualEntry(cameraUnavailableMessages.unsupported);
    expect(getUserMedia).not.toHaveBeenCalled();
  });

  it('explains a refused camera permission', async () => {
    setMediaDevices({
      getUserMedia: vi.fn().mockRejectedValue(Object.assign(new Error('denied'), { name: 'NotAllowedError' })),
    });
    renderScanner();

    await expectManualEntry(cameraUnavailableMessages.denied);
  });

  it('explains a camera that cannot be opened', async () => {
    setMediaDevices({
      getUserMedia: vi.fn().mockRejectedValue(Object.assign(new Error('busy'), { name: 'NotReadableError' })),
    });
    renderScanner();

    await expectManualEntry(cameraUnavailableMessages.failed);
  });

  it('keeps the camera area while the permission is pending and shows the video once it starts', async () => {
    let resolve: (stream: MediaStream) => void = () => {};
    const stop = vi.fn();
    vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue(undefined);
    setMediaDevices({
      getUserMedia: vi.fn(
        () =>
          new Promise<MediaStream>((r) => {
            resolve = r;
          }),
      ),
    });
    renderScanner();

    expect(await screen.findByText('Kamera açılıyor…')).toBeInTheDocument();
    expect(screen.getByTestId('camera-preview')).toBeInTheDocument();
    expect(screen.getByLabelText('Barkod / SKU Kodu (manuel veya okuyucu ile)')).toBeInTheDocument();

    await act(async () => {
      resolve({ getTracks: () => [{ stop }] } as unknown as MediaStream);
    });

    await waitFor(() => expect(screen.queryByText('Kamera açılıyor…')).not.toBeInTheDocument());
    expect(screen.getByTestId('camera-preview')).toBeInTheDocument();
    expect(screen.queryByText(cameraUnavailableMessages.failed)).not.toBeInTheDocument();
  });
});
