import { queryKeys } from '@/api/queryKeys';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { api } from '@/api/client';
import type { CustomerListItem } from '@/api/orders';
import type { Page, Product } from '@/api/types';
import { useDebouncedValue } from '@/hooks/useDebouncedValue';

/**
 * Yazdıkça arama: istek 300 ms bekledikten sonra atılır, sonuçlar arama terimine göre saklanır.
 * Geç dönen eski bir yanıt güncel terimin sonuçlarının üzerine yazamaz.
 */
export function useRemoteOptions<T>(key: string, load: (search: string) => Promise<T[]>) {
  const [term, setTerm] = useState('');
  const [active, setActive] = useState(false);
  const debouncedTerm = useDebouncedValue(term, 300);
  const query = useQuery({
    queryKey: queryKeys.newOrder.search(key, debouncedTerm),
    queryFn: () => load(debouncedTerm),
    enabled: active,
    placeholderData: (previous) => previous,
  });
  const search = (value: string) => {
    setActive(true);
    setTerm(value);
  };
  return { options: query.data ?? [], loading: active && (query.isFetching || term !== debouncedTerm), search };
}

export const loadCustomers = async (search: string) =>
  (
    await api.get<Page<CustomerListItem>>('/customers', {
      params: { search: search || undefined, is_active: true, page_size: 20 },
    })
  ).data.items;

export const loadProducts = async (search: string) =>
  (
    await api.get<Page<Product>>('/products', {
      params: { search: search || undefined, is_active: true, page_size: 20 },
    })
  ).data.items;
