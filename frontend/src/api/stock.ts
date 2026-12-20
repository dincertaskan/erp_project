import { useQuery, type QueryClient } from '@tanstack/react-query';
import { api } from './client';
import type { Page, StockSummary } from './types';
import { queryKeys } from './queryKeys';

/** Menü rozeti ve özet şeridi; stok değişince birlikte yenilenir */
export function useCriticalCount(enabled = true) {
  return useQuery({
    queryKey: queryKeys.stock.criticalCount(),
    queryFn: async () => (await api.get<{ count: number }>('/stock/critical/count')).data.count,
    enabled,
    staleTime: 30 * 1000,
    // Başka kullanıcıların işlemleri de rozete yansısın.
    refetchInterval: 60 * 1000,
    refetchOnWindowFocus: true,
  });
}

/** Stoğu tükenmiş aktif ürün sayısı (Kritik Stok sayfasının Tükenenler sekmesi); kritik sayısından ayrıdır */
export function useOutOfStockCount() {
  return useQuery({
    queryKey: queryKeys.stock.outOfStockCount(),
    queryFn: async () =>
      (await api.get<Page<unknown>>('/stock/out-of-stock', { params: { page: 1, page_size: 1 } })).data.total,
    staleTime: 30 * 1000,
  });
}

export function useStockSummary() {
  return useQuery({
    queryKey: queryKeys.stock.summary(),
    queryFn: async () => (await api.get<StockSummary>('/stock/summary')).data,
    staleTime: 30 * 1000,
  });
}

/** Stok değiştiren her işlemden sonra: özet, rozet ve ürün detayları yenilenir */
export function invalidateStock(queryClient: QueryClient) {
  void queryClient.invalidateQueries({
    queryKey: queryKeys.stock.all,
  });
  void queryClient.invalidateQueries({
    queryKey: queryKeys.products.all,
  });
}

/** 409 INSUFFICIENT_STOCK ayrıntısındaki güncel stok; beklenen biçimde değilse undefined */
export function availableFromDetails(details: unknown): number | undefined {
  if (!Array.isArray(details)) return undefined;
  const first: unknown = details[0];
  if (typeof first !== 'object' || first === null || !('available' in first)) return undefined;
  const { available } = first;
  return typeof available === 'number' && Number.isFinite(available) ? available : undefined;
}
