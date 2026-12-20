import {
  CarOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CloseCircleOutlined,
  EditOutlined,
  SyncOutlined,
  WarningOutlined,
} from '@ant-design/icons';
import { Tag } from 'antd';
import type { ReactNode } from 'react';
import {
  getStockStatus,
  incomingMovementTypes,
  movementTypeLabels,
  orderStatusLabels,
  purchaseOrderStatusLabels,
  roleLabels,
  stockCountStatusLabels,
  stockStatusLabels,
  type OrderStatus,
  type PurchaseOrderStatus,
  type StockCountStatus,
  type StockMovementType,
  type StockStatus,
  type UserRole,
} from '@/utils/labels';
import { formatNumber } from '@/utils/format';
import { useTheme } from '@/hooks/useTheme';

interface Tone {
  color: string;
  background: string;
  border: string;
}

// Yazı renkleri kendi zeminlerinde en az 4,5:1 kontrastta (WCAG AA).
const tones = {
  amber: { color: '#B45309', background: '#FEF3C7', border: '#FDE68A' },
  blue: { color: '#2563EB', background: '#EFF6FF', border: '#BFDBFE' },
  purple: { color: '#7C3AED', background: '#F5F3FF', border: '#DDD6FE' },
  green: { color: '#047857', background: '#ECFDF5', border: '#A7F3D0' },
  red: { color: '#B91C1C', background: '#FEF2F2', border: '#FECACA' },
  darkRed: { color: '#991B1B', background: '#FEE2E2', border: '#FCA5A5' },
  orange: { color: '#C2410C', background: '#FFF7ED', border: '#FED7AA' },
  gray: { color: '#475569', background: '#F1F5F9', border: '#E2E8F0' },
  navy: { color: '#1E40AF', background: '#DBEAFE', border: '#BFDBFE' },
  cyan: { color: '#0E7490', background: '#ECFEFF', border: '#A5F3FC' },
} satisfies Record<string, Tone>;
const darkTones: Record<string, Tone> = {
  amber: { color: '#FCD34D', background: '#422006', border: '#92400E' },
  blue: { color: '#93C5FD', background: '#172554', border: '#1E40AF' },
  purple: { color: '#C4B5FD', background: '#2E1065', border: '#6D28D9' },
  green: { color: '#6EE7B7', background: '#052E16', border: '#166534' },
  red: { color: '#FCA5A5', background: '#450A0A', border: '#991B1B' },
  darkRed: { color: '#FECACA', background: '#450A0A', border: '#B91C1C' },
  orange: { color: '#FDBA74', background: '#431407', border: '#9A3412' },
  gray: { color: '#D3D8DE', background: '#3B4148', border: '#5A626C' },
  navy: { color: '#BFDBFE', background: '#172554', border: '#1E40AF' },
  cyan: { color: '#67E8F9', background: '#083344', border: '#155E75' },
};

function resolveTone(tone: Tone, dark: boolean): Tone {
  if (!dark) return tone;
  const key = Object.keys(tones).find((key) => tones[key as keyof typeof tones] === tone);
  return key ? darkTones[key] : tone;
}

function ToneTag({ tone, icon, children }: { tone: Tone; icon?: ReactNode; children: ReactNode }) {
  const { resolvedTheme } = useTheme();
  const activeTone = resolveTone(tone, resolvedTheme === 'dark');

  return (
    <Tag
      icon={icon}
      bordered
      style={{
        color: activeTone.color,
        background: activeTone.background,
        borderColor: activeTone.border,
        marginInlineEnd: 0,
      }}
    >
      {children}
    </Tag>
  );
}

const orderStatusStyle: Record<OrderStatus, { tone: Tone; icon: ReactNode }> = {
  pending: { tone: tones.amber, icon: <ClockCircleOutlined /> },
  preparing: { tone: tones.blue, icon: <SyncOutlined /> },
  shipped: { tone: tones.purple, icon: <CarOutlined /> },
  completed: { tone: tones.green, icon: <CheckCircleOutlined /> },
  cancelled: { tone: tones.red, icon: <CloseCircleOutlined /> },
};

export function OrderStatusTag({ status }: { status: OrderStatus }) {
  const { tone, icon } = orderStatusStyle[status];
  return (
    <ToneTag tone={tone} icon={icon}>
      {orderStatusLabels[status]}
    </ToneTag>
  );
}

/** Onay bekleyen siparişin stok durumu: bütün kalemlerin stoğu yetiyor mu. */
export function OrderStockTag({ sufficient }: { sufficient: boolean }) {
  return sufficient ? (
    <ToneTag tone={tones.green} icon={<CheckCircleOutlined />}>
      Yeterli
    </ToneTag>
  ) : (
    <ToneTag tone={tones.red} icon={<WarningOutlined />}>
      Eksik
    </ToneTag>
  );
}

const stockStatusStyle: Record<StockStatus, { tone: Tone; icon?: ReactNode }> = {
  sufficient: { tone: tones.green },
  critical: { tone: tones.red, icon: <WarningOutlined /> },
  out_of_stock: { tone: tones.darkRed },
};

/** threshold: ürünün critical_threshold değeri (min_stock ya da dinamik yeniden sipariş noktası) */
export function StockStatusTag({ stock, threshold }: { stock: number; threshold: number }) {
  return <StockStatusLabel status={getStockStatus(stock, threshold)} />;
}

export function StockStatusLabel({ status }: { status: StockStatus }) {
  const { tone, icon } = stockStatusStyle[status];
  return (
    <ToneTag tone={tone} icon={icon}>
      {stockStatusLabels[status]}
    </ToneTag>
  );
}

const movementTone: Record<StockMovementType, Tone> = {
  in: tones.green,
  out: tones.red,
  order_out: tones.orange,
  cancel_return: tones.blue,
  count_in: tones.cyan,
  count_out: tones.purple,
  purchase_in: tones.navy,
};

export function MovementTypeTag({ type }: { type: StockMovementType }) {
  return <ToneTag tone={movementTone[type]}>{movementTypeLabels[type]}</ToneTag>;
}

/** Hareket miktarı: girişler "+50", çıkışlar "−3" */
export function MovementQuantity({ type, quantity }: { type: StockMovementType; quantity: number }) {
  const { resolvedTheme } = useTheme();
  const tone = resolveTone(movementTone[type], resolvedTheme === 'dark');
  const incoming = incomingMovementTypes.has(type);

  return (
    <span style={{ color: tone.color, fontVariantNumeric: 'tabular-nums', fontWeight: 500 }}>
      {incoming ? '+' : '−'}
      {formatNumber(quantity)}
    </span>
  );
}

const stockCountTone: Record<StockCountStatus, Tone> = {
  draft: tones.amber,
  completed: tones.green,
  cancelled: tones.gray,
};

export function StockCountStatusTag({ status }: { status: StockCountStatus }) {
  return <ToneTag tone={stockCountTone[status]}>{stockCountStatusLabels[status]}</ToneTag>;
}

const purchaseOrderStyle: Record<PurchaseOrderStatus, { tone: Tone; icon: ReactNode }> = {
  draft: { tone: tones.gray, icon: <EditOutlined /> },
  ordered: { tone: tones.blue, icon: <ClockCircleOutlined /> },
  partially_received: { tone: tones.amber, icon: <SyncOutlined /> },
  received: { tone: tones.green, icon: <CheckCircleOutlined /> },
  cancelled: { tone: tones.red, icon: <CloseCircleOutlined /> },
};

export function PurchaseOrderStatusTag({ status }: { status: PurchaseOrderStatus }) {
  const { tone, icon } = purchaseOrderStyle[status];
  return (
    <ToneTag tone={tone} icon={icon}>
      {purchaseOrderStatusLabels[status]}
    </ToneTag>
  );
}

export function ActiveTag({ active }: { active: boolean }) {
  return <ToneTag tone={active ? tones.green : tones.gray}>{active ? 'Aktif' : 'Pasif'}</ToneTag>;
}

const roleTone: Record<UserRole, Tone> = {
  admin: tones.navy,
  warehouse: tones.cyan,
  customer: tones.green,
};

export function RoleTag({ role }: { role: UserRole }) {
  return <ToneTag tone={roleTone[role]}>{roleLabels[role]}</ToneTag>;
}
