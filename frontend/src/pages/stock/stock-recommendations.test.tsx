import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/api/client';
import { recommendationsApi, type StockRecommendationItem } from '@/api/recommendations';
import { StockRecommendationsPage } from './StockRecommendationsPage';

vi.mock('@/api/recommendations', () => ({
  recommendationsApi: { list: vi.fn(), generate: vi.fn(), decide: vi.fn() },
}));

describe('StockRecommendationsPage', () => {
  beforeEach(() => vi.clearAllMocks());
  it('renders band, quantity, reason, rate and approves', async () => {
    vi.mocked(recommendationsApi.list).mockResolvedValue({
      items: [
        {
          id: 1,
          product_id: 10,
          product_name: 'Mouse',
          product_sku: 'MS-1',
          image_url: null,
          category_id: 2,
          category_name: 'Elektronik',
          forecast_week: '2026-12-14',
          recommended_quantity: 20,
          adjusted_quantity: null,
          final_quantity: 20,
          reason: 'Talep ve tedarik süresine göre 20 adet önerildi.',
          status: 'pending',
          decision_note: null,
          decided_at: null,
          created_at: '2026-12-06T10:00:00Z',
          forecast_band: [
            { forecast_week: '2026-12-14', q10: 10.25, q50: 18, q90: 1250.5, model_name: 'moving_average_4w' },
          ],
        },
      ],
      metrics: {
        total_decided: 1,
        approved_count: 1,
        adjusted_count: 0,
        rejected_count: 0,
        accepted_count: 1,
        acceptance_rate: 100,
      },
    });
    vi.mocked(recommendationsApi.decide).mockResolvedValue({
      recommendation: {
        id: 1,
        product_id: 10,
        product_name: 'Mouse',
        product_sku: 'MS-1',
        image_url: null,
        category_id: 2,
        category_name: 'Elektronik',
        forecast_week: '2026-12-14',
        recommended_quantity: 20,
        adjusted_quantity: null,
        final_quantity: 20,
        reason: 'Talep ve tedarik süresine göre 20 adet önerildi.',
        status: 'approved',
        decision_note: null,
        decided_at: '2026-12-06T10:05:00Z',
        created_at: '2026-12-06T10:00:00Z',
        forecast_band: [],
      },
      drafts_created: 1,
      draft_codes: ['PO-0001'],
      skipped: [],
      metrics: {
        total_decided: 2,
        approved_count: 2,
        adjusted_count: 0,
        rejected_count: 0,
        accepted_count: 2,
        acceptance_rate: 100,
      },
    });
    render(<StockRecommendationsPage />);
    expect(await screen.findByText('Mouse')).toBeInTheDocument();
    expect(screen.getByRole('img', { name: 'Tahmin bandı grafiği' })).toBeInTheDocument();
    expect(screen.getByText('14.12.2026')).toBeInTheDocument();
    expect(screen.getByText(/10,25/)).toHaveTextContent('10,25 / 18 / 1.250,5');
    fireEvent.click(screen.getByRole('button', { name: 'Onayla' }));
    await waitFor(() =>
      expect(recommendationsApi.decide).toHaveBeenCalledWith(1, { action: 'approve', quantity: undefined }),
    );
  });

  it('shows the server message and reloads when the recommendation was already decided', async () => {
    const pending: StockRecommendationItem = {
      id: 7,
      product_id: 10,
      product_name: 'Klavye',
      product_sku: 'KB-1',
      image_url: null,
      category_id: null,
      category_name: null,
      forecast_week: '2026-12-14',
      recommended_quantity: 5,
      adjusted_quantity: null,
      final_quantity: 5,
      reason: 'Test',
      status: 'pending',
      decision_note: null,
      decided_at: null,
      created_at: '2026-12-06T10:00:00Z',
      forecast_band: [],
    };
    const metrics = {
      total_decided: 1,
      approved_count: 1,
      adjusted_count: 0,
      rejected_count: 0,
      accepted_count: 1,
      acceptance_rate: 100,
    };
    vi.mocked(recommendationsApi.list)
      .mockResolvedValueOnce({ items: [pending], metrics })
      .mockResolvedValueOnce({ items: [{ ...pending, status: 'approved' }], metrics });
    vi.mocked(recommendationsApi.decide).mockRejectedValue(
      new ApiError(409, 'RECOMMENDATION_ALREADY_DECIDED', 'Bu öneri için zaten karar verilmiş.'),
    );
    render(<StockRecommendationsPage />);
    fireEvent.click(await screen.findByRole('button', { name: 'Reddet' }));
    expect(await screen.findByText('Bu öneri için zaten karar verilmiş.')).toBeInTheDocument();
    await waitFor(() => expect(recommendationsApi.list).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Reddet' })).not.toBeInTheDocument());
  });

  it('reports how many recommendations were created and skipped', async () => {
    const metrics = {
      total_decided: 0,
      approved_count: 0,
      adjusted_count: 0,
      rejected_count: 0,
      accepted_count: 0,
      acceptance_rate: 0,
    };
    vi.mocked(recommendationsApi.list).mockResolvedValue({ items: [], metrics });
    vi.mocked(recommendationsApi.generate).mockResolvedValue({
      created: 1250,
      skipped: 1003,
      skipped_pending: 1000,
      skipped_open_order: 0,
      skipped_recently_rejected: 3,
    });
    render(<StockRecommendationsPage />);
    fireEvent.click(await screen.findByRole('button', { name: 'Öneri Üret' }));
    expect(
      await screen.findByText(
        '1.250 yeni öneri oluşturuldu; 1.003 ürün atlandı (bekleyen önerisi var: 1.000, önerisi son 7 günde reddedildi: 3).',
      ),
    ).toBeInTheDocument();
  });

  it('says so when no product needs reordering', async () => {
    const metrics = {
      total_decided: 0,
      approved_count: 0,
      adjusted_count: 0,
      rejected_count: 0,
      accepted_count: 0,
      acceptance_rate: 0,
    };
    vi.mocked(recommendationsApi.list).mockResolvedValue({ items: [], metrics });
    vi.mocked(recommendationsApi.generate).mockResolvedValue({
      created: 0,
      skipped: 0,
      skipped_pending: 0,
      skipped_open_order: 0,
      skipped_recently_rejected: 0,
    });
    render(<StockRecommendationsPage />);
    fireEvent.click(await screen.findByRole('button', { name: 'Öneri Üret' }));
    expect(
      await screen.findByText('Yeni öneri oluşturulmadı: stoğu kritik eşiğin altında olan ürün yok.'),
    ).toBeInTheDocument();
  });

  describe('decisions', () => {
    const pending: StockRecommendationItem = {
      id: 9,
      product_id: 11,
      product_name: 'Monitör',
      product_sku: 'MN-1',
      image_url: null,
      category_id: null,
      category_name: null,
      forecast_week: '2026-12-14',
      recommended_quantity: 8,
      adjusted_quantity: null,
      final_quantity: 8,
      reason: 'Test',
      status: 'pending',
      decision_note: null,
      decided_at: null,
      created_at: '2026-12-06T10:00:00Z',
      forecast_band: [],
    };
    const metrics = {
      total_decided: 1,
      approved_count: 0,
      adjusted_count: 0,
      rejected_count: 0,
      accepted_count: 0,
      acceptance_rate: 0,
    };

    it('orders the adjusted quantity when the manager corrects it', async () => {
      vi.mocked(recommendationsApi.list).mockResolvedValue({ items: [pending], metrics });
      vi.mocked(recommendationsApi.decide).mockResolvedValue({
        recommendation: { ...pending, status: 'adjusted', adjusted_quantity: 12, final_quantity: 12 },
        drafts_created: 1,
        draft_codes: ['SAT-2026-000031'],
        skipped: [],
        metrics: { ...metrics, adjusted_count: 1, accepted_count: 1, acceptance_rate: 100 },
      });
      render(<StockRecommendationsPage />);

      const quantity = await screen.findByRole('spinbutton');
      expect(quantity).toHaveValue('8');
      fireEvent.change(quantity, { target: { value: '12' } });
      fireEvent.click(screen.getByRole('button', { name: 'Düzelt' }));

      await waitFor(() =>
        expect(recommendationsApi.decide).toHaveBeenCalledWith(9, { action: 'adjust', quantity: 12 }),
      );
      expect(await screen.findByText('Karar kaydedildi (Taslak: 1, Atlanan: 0).')).toBeInTheDocument();
      expect(screen.getByText('Düzeltildi')).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: 'Düzelt' })).not.toBeInTheDocument();
    });

    it('rejects without a quantity and opens no draft', async () => {
      vi.mocked(recommendationsApi.list).mockResolvedValue({ items: [pending], metrics });
      vi.mocked(recommendationsApi.decide).mockResolvedValue({
        recommendation: { ...pending, status: 'rejected' },
        drafts_created: 0,
        draft_codes: [],
        skipped: [],
        metrics: { ...metrics, rejected_count: 1 },
      });
      render(<StockRecommendationsPage />);

      fireEvent.click(await screen.findByRole('button', { name: 'Reddet' }));

      await waitFor(() =>
        expect(recommendationsApi.decide).toHaveBeenCalledWith(9, { action: 'reject', quantity: undefined }),
      );
      expect(await screen.findByText('Karar kaydedildi (Taslak: 0, Atlanan: 0).')).toBeInTheDocument();
      expect(screen.getByText('Reddedildi')).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: 'Reddet' })).not.toBeInTheDocument();
    });
  });

  it('shows the server message when generating fails and names the page and filter', async () => {
    const metrics = {
      total_decided: 0,
      approved_count: 0,
      adjusted_count: 0,
      rejected_count: 0,
      accepted_count: 0,
      acceptance_rate: 0,
    };
    vi.mocked(recommendationsApi.list).mockResolvedValue({ items: [], metrics });
    vi.mocked(recommendationsApi.generate).mockRejectedValue(
      new ApiError(503, 'FORECAST_UNAVAILABLE', 'Tahmin verisi henüz hazır değil.'),
    );
    render(<StockRecommendationsPage />);
    expect(document.title).toBe('Stok Önerileri · Amberp');
    expect(screen.getByRole('combobox', { name: 'Durum filtresi' })).toBeInTheDocument();
    fireEvent.click(await screen.findByRole('button', { name: 'Öneri Üret' }));
    expect(await screen.findByText('Tahmin verisi henüz hazır değil.')).toBeInTheDocument();
    expect(screen.queryByText('Üretim başarısız.')).not.toBeInTheDocument();
  });

  it('falls back to a fixed message for unexpected generate errors', async () => {
    const metrics = {
      total_decided: 0,
      approved_count: 0,
      adjusted_count: 0,
      rejected_count: 0,
      accepted_count: 0,
      acceptance_rate: 0,
    };
    vi.mocked(recommendationsApi.list).mockResolvedValue({ items: [], metrics });
    vi.mocked(recommendationsApi.generate).mockRejectedValue(new Error('network'));
    render(<StockRecommendationsPage />);
    fireEvent.click(await screen.findByRole('button', { name: 'Öneri Üret' }));
    expect(await screen.findByText('Üretim başarısız.')).toBeInTheDocument();
  });
  it('keeps the latest filter result when an earlier request finishes last', async () => {
    const metrics = {
      total_decided: 0,
      approved_count: 0,
      adjusted_count: 0,
      rejected_count: 0,
      accepted_count: 0,
      acceptance_rate: 0,
    };
    const item = (id: number, product_name: string): StockRecommendationItem => ({
      id,
      product_id: id,
      product_name,
      product_sku: `SKU-${id}`,
      image_url: null,
      category_id: null,
      category_name: null,
      forecast_week: '2026-12-14',
      recommended_quantity: 5,
      adjusted_quantity: null,
      final_quantity: 5,
      reason: 'Test',
      status: 'pending',
      decision_note: null,
      decided_at: null,
      created_at: '2026-12-06T10:00:00Z',
      forecast_band: [],
    });
    type ListResult = Awaited<ReturnType<typeof recommendationsApi.list>>;
    const resolvers: ((value: ListResult) => void)[] = [];
    vi.mocked(recommendationsApi.list).mockImplementation(
      () => new Promise<ListResult>((resolve) => resolvers.push(resolve)),
    );
    render(<StockRecommendationsPage />);
    await waitFor(() => expect(recommendationsApi.list).toHaveBeenCalledTimes(1));

    fireEvent.mouseDown(screen.getByRole('combobox', { name: 'Durum filtresi' }));
    fireEvent.click(await screen.findByTitle('Beklemede'));
    await waitFor(() => expect(recommendationsApi.list).toHaveBeenCalledTimes(2));
    expect(recommendationsApi.list).toHaveBeenLastCalledWith({ status: 'pending' });

    await act(async () => resolvers[1]({ items: [item(2, 'Yeni Sonuç')], metrics }));
    await act(async () => resolvers[0]({ items: [item(1, 'Eski Sonuç')], metrics }));

    expect(await screen.findByText('Yeni Sonuç')).toBeInTheDocument();
    expect(screen.queryByText('Eski Sonuç')).not.toBeInTheDocument();
  });

  it('shows a Turkish empty message when there are no recommendations', async () => {
    vi.mocked(recommendationsApi.list).mockResolvedValue({
      items: [],
      metrics: {
        total_decided: 0,
        approved_count: 0,
        adjusted_count: 0,
        rejected_count: 0,
        accepted_count: 0,
        acceptance_rate: 0,
      },
    });
    render(<StockRecommendationsPage />);
    expect(await screen.findByText('Öneri yok. Yeni öneri için "Öneri Üret" düğmesini kullanın.')).toBeInTheDocument();
    expect(screen.queryByText('No data')).not.toBeInTheDocument();
  });

  it('renders top 3 forecast feature contributions', async () => {
    vi.mocked(recommendationsApi.list).mockResolvedValue({
      items: [
        {
          id: 99,
          product_id: 10,
          product_name: 'Klavye',
          product_sku: 'KL-1',
          image_url: null,
          category_id: 2,
          category_name: 'Elektronik',
          forecast_week: '2026-12-14',
          recommended_quantity: 15,
          adjusted_quantity: null,
          final_quantity: 15,
          reason: 'Talep tahmini',
          status: 'pending',
          decision_note: null,
          decided_at: null,
          created_at: '2026-12-06T10:00:00Z',
          forecast_band: [{ forecast_week: '2026-12-14', q10: 10, q50: 20, q90: 30, model_name: 'lgbm' }],
          top_features: [
            { feature: 'trend', label: 'Talep trendi', contribution: 8.5, direction: 'up' },
            { feature: 'season', label: 'Mevsim etkisi', contribution: -4.2, direction: 'down' },
            { feature: 'last_month', label: 'Geçen ay satışı', contribution: 0, direction: 'neutral' },
            { feature: 'extra', label: 'Dördüncü özellik', contribution: 1.1, direction: 'up' },
          ],
        },
      ],
      metrics: {
        total_decided: 0,
        approved_count: 0,
        adjusted_count: 0,
        rejected_count: 0,
        accepted_count: 0,
        acceptance_rate: 0,
      },
    });

    render(<StockRecommendationsPage />);

    await waitFor(() => {
      expect(screen.getByTestId('top-features')).toBeTruthy();
    });
    expect(screen.getByText('Tahmin Açıklaması (En Etkili 3 Özellik)')).toBeTruthy();
    expect(screen.getByText('Talep trendi')).toBeTruthy();
    expect(screen.getByText('Mevsim etkisi')).toBeTruthy();
    expect(screen.getByText('Geçen ay satışı')).toBeTruthy();
    expect(screen.getByText('Artırıcı')).toBeTruthy();
    expect(screen.getByText('Azaltıcı')).toBeTruthy();
    expect(screen.getByText('Nötr')).toBeTruthy();
    expect(screen.queryByText('Dördüncü özellik')).toBeNull();
  });
});
