import { Area } from '@ant-design/plots';
import type { Granularity, TrendPoint } from '@/api/dashboard';
import { useTheme } from '@/hooks/useTheme';
import { colors, darkColors } from '@/theme';
import { formatCurrency, formatWithMonthName } from '@/utils/format';

const compactCurrency = new Intl.NumberFormat('tr-TR', {
  notation: 'compact',
  maximumFractionDigits: 1,
});

/** Tek seri: lejant yok, başlık seriyi adlandırır. */
export function SalesTrendChart({ data, granularity }: { data: TrendPoint[]; granularity: Granularity }) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  const chartColor = isDark ? darkColors.primaryText : colors.primary;
  const labelColor = isDark ? darkColors.textSecondary : colors.textSecondary;

  const points = data.map((point) => ({
    label: formatWithMonthName(point.date, granularity === 'day' ? 'D MMM' : 'MMM YY'),
    amount: Number(point.amount),
    orders: point.order_count,
  }));

  return (
    <Area
      data={points}
      xField="label"
      yField="amount"
      height={280}
      autoFit
      style={{ fill: chartColor, fillOpacity: 0.12 }}
      line={{ style: { stroke: chartColor, lineWidth: 2 } }}
      axis={{
        x: {
          labelFill: labelColor,
          tick: false,
          line: false,
          labelAutoRotate: false,
          tickFilter: (_: unknown, index: number) => granularity === 'month' || index % 5 === 0,
        },
        y: {
          labelFill: labelColor,
          labelFormatter: (value: number) => `${compactCurrency.format(value)} ₺`,
          gridStrokeOpacity: 0.4,
        },
      }}
      tooltip={{
        title: 'label',
        items: [
          { channel: 'y', name: 'Satış', valueFormatter: (value: number) => formatCurrency(value) },
          { field: 'orders', name: 'Sipariş', valueFormatter: (value: number) => `${value} adet` },
        ],
      }}
      interaction={{ tooltip: { crosshairs: true } }}
    />
  );
}
