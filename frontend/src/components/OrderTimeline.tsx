import { Steps } from 'antd';
import { formatDateTime } from '@/utils/format';
import { orderStatusLabels, type OrderStatus } from '@/utils/labels';

const FLOW: OrderStatus[] = ['pending', 'preparing', 'shipped', 'completed'];

interface TimelineEntry {
  status: OrderStatus;
  at: string;
  actor?: string;
}

interface OrderTimelineProps {
  status: OrderStatus;
  entries: TimelineEntry[];
  showActor?: boolean;
}

export function OrderTimeline({ status, entries, showActor = false }: OrderTimelineProps) {
  const reached = (value: OrderStatus) => entries.find((entry) => entry.status === value);

  const describe = (value: OrderStatus) => {
    const entry = reached(value);

    if (!entry) return undefined;

    return `${formatDateTime(entry.at)}${showActor && entry.actor ? ` · ${entry.actor}` : ''}`;
  };

  if (status === 'cancelled') {
    const items = [
      ...FLOW.filter((value) => reached(value)).map((value) => ({
        title: orderStatusLabels[value],
        description: describe(value),
        status: 'finish' as const,
      })),
      {
        title: 'İptal',
        description: describe('cancelled'),
        status: 'error' as const,
      },
    ];

    return <Steps size="small" items={items} />;
  }

  const current = FLOW.indexOf(status);

  const items = FLOW.map((value, index) => ({
    title: orderStatusLabels[value],
    description: describe(value),
    status:
      index < current || status === 'completed'
        ? ('finish' as const)
        : index === current
          ? ('process' as const)
          : ('wait' as const),
  }));

  return <Steps size="small" items={items} />;
}
