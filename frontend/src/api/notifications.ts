import { useQuery } from '@tanstack/react-query';
import { api } from './client';
import { queryKeys } from './queryKeys';
import type { Page } from './types';

export type NotificationType = 'critical_stock' | 'recommendation_pending' | 'purchase_order_late';

export interface AppNotification {
  id: number;
  type: NotificationType;
  title: string;
  body: string | null;
  /** Önyüz rotası, ör. /products/12 */
  link: string | null;
  entity_type: string;
  entity_id: number;
  created_at: string;
  read_at: string | null;
}

export const notificationTypeLabels: Record<NotificationType, string> = {
  critical_stock: 'Kritik Stok',
  recommendation_pending: 'Onay Bekleyen Öneri',
  purchase_order_late: 'Geciken Satın Alma',
};

/** Okunmamış bildirim sayısı; üst çubuktaki zil rozetinde dakikada bir yenilenir. */
export function useUnreadNotificationCount(enabled = true) {
  return useQuery({
    queryKey: queryKeys.notifications.unreadCount(),
    queryFn: async () => (await api.get<{ count: number }>('/notifications/unread-count')).data.count,
    enabled,
    staleTime: 30 * 1000,
    refetchInterval: 60 * 1000,
    refetchOnWindowFocus: true,
  });
}

/** Son bildirimler (zil açıldığında) */
export function useRecentNotifications(enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.notifications.recent(),
    queryFn: async () => (await api.get<Page<AppNotification>>('/notifications', { params: { page_size: 10 } })).data,
    enabled,
  });
}
