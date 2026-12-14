import { AlertOutlined, BellOutlined, ClockCircleOutlined, ShoppingOutlined } from '@ant-design/icons';
import { useQueryClient } from '@tanstack/react-query';
import { Badge, Button, Empty, List, Popover, Spin, Typography } from 'antd';
import { useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '@/api/client';
import {
  notificationTypeLabels,
  useRecentNotifications,
  useUnreadNotificationCount,
  type AppNotification,
  type NotificationType,
} from '@/api/notifications';
import { queryKeys } from '@/api/queryKeys';
import { useApiMutation } from '@/hooks/useApiMutation';
import { formatRelative } from '@/utils/format';

const typeIcons: Record<NotificationType, ReactNode> = {
  critical_stock: <AlertOutlined style={{ color: 'var(--c-danger)' }} />,
  recommendation_pending: <ShoppingOutlined style={{ color: 'var(--c-primary)' }} />,
  purchase_order_late: <ClockCircleOutlined style={{ color: 'var(--c-warning)' }} />,
};

/** Üst çubuktaki bildirim zili (PBI-51): okunmamış sayısı rozette, son bildirimler açılır pencerede. */
export function NotificationBell() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const { data: unread = 0 } = useUnreadNotificationCount();
  const { data, isPending } = useRecentNotifications(open);

  const refresh = () => void queryClient.invalidateQueries({ queryKey: queryKeys.notifications.all });

  const markRead = useApiMutation({
    mutationFn: (notification: AppNotification) => api.post(`/notifications/${notification.id}/read`),
    onSettled: refresh,
  });

  const markAll = useApiMutation({
    mutationFn: () => api.post('/notifications/read-all'),
    successMessage: 'Tüm bildirimler okundu olarak işaretlendi.',
    onSettled: refresh,
  });

  const openNotification = (notification: AppNotification) => {
    if (!notification.read_at) markRead.mutate(notification);
    setOpen(false);
    if (notification.link) navigate(notification.link);
  };

  const items = data?.items ?? [];

  const content = (
    <div className="notification-panel">
      <div className="notification-panel__header">
        <Typography.Text strong>Bildirimler</Typography.Text>
        <Button type="link" size="small" disabled={unread === 0} onClick={() => markAll.mutate()}>
          Tümünü okundu işaretle
        </Button>
      </div>
      {isPending ? (
        <div style={{ textAlign: 'center', padding: 24 }}>
          <Spin />
        </div>
      ) : items.length === 0 ? (
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Bildirim yok." />
      ) : (
        <List<AppNotification>
          size="small"
          dataSource={items}
          renderItem={(item) => (
            <List.Item
              className={item.read_at ? 'notification-item' : 'notification-item notification-item--unread'}
              onClick={() => openNotification(item)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault();
                  openNotification(item);
                }
              }}
              tabIndex={0}
              role="button"
              aria-label={item.title}
            >
              <List.Item.Meta
                avatar={typeIcons[item.type]}
                title={item.title}
                description={
                  <>
                    {item.body ? <div>{item.body}</div> : null}
                    <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                      {notificationTypeLabels[item.type]} · {formatRelative(item.created_at)}
                    </Typography.Text>
                  </>
                }
              />
            </List.Item>
          )}
        />
      )}
    </div>
  );

  return (
    <Popover
      trigger="click"
      placement="bottomRight"
      rootClassName="notification-popover"
      open={open}
      onOpenChange={setOpen}
      content={content}
      arrow={false}
    >
      <Badge count={unread} size="small" overflowCount={99} offset={[-4, 4]}>
        <Button
          type="text"
          icon={<BellOutlined />}
          aria-label={unread > 0 ? `Bildirimler, ${unread} okunmamış` : 'Bildirimler'}
        />
      </Badge>
    </Popover>
  );
}
