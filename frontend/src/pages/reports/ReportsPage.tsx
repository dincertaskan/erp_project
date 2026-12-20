import { DownloadOutlined } from '@ant-design/icons';
import { FieldLabel } from '@/components/FieldLabel';
import { Column } from '@ant-design/plots';
import { PageContainer } from '@ant-design/pro-components';
import { useQuery } from '@tanstack/react-query';
import {
  Alert,
  App,
  Button,
  Card,
  Col,
  DatePicker,
  Empty,
  Row,
  Segmented,
  Select,
  Space,
  Statistic,
  Table,
  Tabs,
  Tooltip,
  Typography,
} from 'antd';
import { useState } from 'react';
import { useCategories } from '@/api/catalog';
import { api, errorMessage } from '@/api/client';
import { colors, darkColors } from '@/theme';
import { formatCurrency, formatNumber } from '@/utils/format';
import { termHints } from '@/utils/labels';
import { OrderReportTab } from './OrderReportTab';
import { ReportError } from './ReportError';
import { downloadReport, defaultRange, getRangePresets, rangeParams, type DateRange } from './reportShared';
import { StockReportTab } from './StockReportTab';
import { usePageTitle } from '@/hooks/usePageTitle';
import { useTheme } from '@/hooks/useTheme';
import { queryKeys } from '@/api/queryKeys';

type GroupBy = 'day' | 'week' | 'month' | 'product' | 'category';

interface SalesRow {
  period: string | null;
  label: string;
  order_count: number;
  quantity: number;
  revenue: string;
  cost: string;
  gross_profit: string;
}

interface SalesReport {
  rows: SalesRow[];
  totals: Omit<SalesRow, 'period' | 'label'>;
}

interface ReportFilters {
  range: DateRange;
  groupBy: GroupBy;
  categoryId?: number;
}

const groupOptions: { value: GroupBy; label: string }[] = [
  { value: 'day', label: 'Gün' },
  { value: 'week', label: 'Hafta' },
  { value: 'month', label: 'Ay' },
  { value: 'product', label: 'Ürün' },
  { value: 'category', label: 'Kategori' },
];

/** Tablonun ve Excel dosyasının başlığında kullanılan gruplama ifadesi */
const groupPhrases: Record<GroupBy, string> = {
  day: 'Güne göre',
  week: 'Haftaya göre',
  month: 'Aya göre',
  product: 'Ürüne göre',
  category: 'Kategoriye göre',
};

/** Ör. "Kategoriye göre, 01.11.2026 – 30.11.2026" */
const reportCaption = (filters: ReportFilters) =>
  `${groupPhrases[filters.groupBy]}, ${filters.range[0].format('DD.MM.YYYY')} – ${filters.range[1].format('DD.MM.YYYY')}`;

const toParams = (filters: ReportFilters) => ({
  ...rangeParams(filters.range),
  group_by: filters.groupBy,
  category_id: filters.categoryId,
});

const sameFilters = (a: ReportFilters, b: ReportFilters) => JSON.stringify(toParams(a)) === JSON.stringify(toParams(b));

const money = (value: string) => <span className="tabular-nums">{formatCurrency(value)}</span>;

/** E-25 Raporlar: satış, stok ve sipariş raporları. Ciro onaylanmış ve iptal edilmemiş siparişlerden hesaplanır. */
export function ReportsPage() {
  usePageTitle('Raporlar');
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  const chartColor = isDark ? darkColors.primaryText : colors.primary;
  const labelColor = isDark ? darkColors.textSecondary : colors.textSecondary;
  const { message } = App.useApp();
  const { data: categories = [] } = useCategories();
  const [draft, setDraft] = useState<ReportFilters>(() => ({ range: defaultRange(), groupBy: 'day' }));
  const [applied, setApplied] = useState<ReportFilters>(draft);
  const [downloading, setDownloading] = useState(false);

  const report = useQuery({
    queryKey: queryKeys.reports.sales(toParams(applied)),
    queryFn: async () => (await api.get<SalesReport>('/reports/sales', { params: toParams(applied) })).data,
  });

  const stale = !sameFilters(draft, applied);

  const download = async () => {
    setDownloading(true);
    try {
      await downloadReport('/reports/sales', toParams(applied), 'satis-raporu.xlsx');
      if (stale) {
        message.warning(
          `Son listelenen rapor indirildi (${reportCaption(applied)}). Yeni filtreler için önce Listele'ye basın.`,
        );
      }
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setDownloading(false);
    }
  };

  const timeGrouped = ['day', 'week', 'month'].includes(applied.groupBy);
  const rows = report.data?.rows ?? [];
  const hasData = rows.some((row) => row.order_count > 0);
  const totals = report.data?.totals;

  const salesTab = (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Card>
        <Space wrap size={[12, 8]} align="end" className="report-filters">
          <FieldLabel label="Tarih aralığı" layout="stacked">
            <DatePicker.RangePicker
              aria-label="Tarih aralığı"
              placeholder={['Başlangıç', 'Bitiş']}
              allowClear={false}
              value={draft.range}
              presets={getRangePresets()}
              format="DD.MM.YYYY"
              style={{ width: 220 }}
              onChange={(value) => value && setDraft((d) => ({ ...d, range: value as DateRange }))}
            />
          </FieldLabel>
          <FieldLabel label="Kategori filtresi" layout="stacked" hint={termHints.reportCategoryFilter}>
            <Select
              allowClear
              placeholder="Tümü"
              aria-label="Kategori filtresi"
              style={{ width: 120 }}
              popupMatchSelectWidth={false}
              value={draft.categoryId}
              options={categories.map((c) => ({ value: c.id, label: c.name }))}
              onChange={(categoryId?: number) => setDraft((d) => ({ ...d, categoryId }))}
            />
          </FieldLabel>
          <FieldLabel label="Gruplama (satırlar neye göre toplansın)" layout="stacked">
            <Segmented<GroupBy>
              aria-label="Gruplama (satırlar neye göre toplansın)"
              value={draft.groupBy}
              options={groupOptions}
              onChange={(groupBy) => setDraft((d) => ({ ...d, groupBy }))}
            />
          </FieldLabel>
          <Button type="primary" onClick={() => setApplied(draft)}>
            Listele
          </Button>
          <Button
            icon={<DownloadOutlined />}
            aria-label="Excel'e Aktar"
            loading={downloading}
            disabled={!hasData}
            onClick={download}
          >
            Excel&apos;e Aktar
          </Button>
        </Space>
        {draft.groupBy === 'category' && draft.categoryId !== undefined ? (
          <Alert
            type="info"
            showIcon
            className="report-filters__note"
            message="Kategori filtresi seçiliyken kategoriye göre gruplama tek satırlık bir rapor verir."
          />
        ) : null}
        {stale ? (
          <Typography.Paragraph type="warning" role="status" style={{ margin: '12px 0 0' }}>
            Filtreler değişti. Tablo ve Excel dosyası son listelenen raporu gösteriyor ({reportCaption(applied)}).
            Güncellemek için Listele&apos;ye basın.
          </Typography.Paragraph>
        ) : null}
      </Card>

      <Row gutter={[16, 16]}>
        <Col xs={12} lg={6}>
          <Card loading={report.isPending}>
            <Statistic title="Ciro" value={totals ? formatCurrency(totals.revenue) : '–'} />
          </Card>
        </Col>
        <Col xs={12} lg={6}>
          <Card loading={report.isPending}>
            <Statistic title="Brüt Kâr" value={totals ? formatCurrency(totals.gross_profit) : '–'} />
          </Card>
        </Col>
        <Col xs={12} lg={6}>
          <Card loading={report.isPending}>
            <Statistic title="Sipariş" value={totals?.order_count ?? '–'} groupSeparator="." />
          </Card>
        </Col>
        <Col xs={12} lg={6}>
          <Card loading={report.isPending}>
            <Statistic title="Satılan Adet" value={totals?.quantity ?? '–'} groupSeparator="." />
          </Card>
        </Col>
      </Row>

      {report.isError ? (
        <ReportError error={report.error} onRetry={() => void report.refetch()} retrying={report.isFetching} />
      ) : null}

      {timeGrouped && hasData ? (
        <Card title="Ciro">
          <Column
            data={rows.map((row) => ({ label: row.label, revenue: Number(row.revenue) }))}
            xField="label"
            yField="revenue"
            height={220}
            autoFit
            style={{ fill: chartColor, radiusTopLeft: 4, radiusTopRight: 4, maxWidth: 32 }}
            axis={{
              x: {
                labelFill: labelColor,
                labelAutoRotate: false,
                tickFilter: (_: unknown, i: number) => rows.length <= 12 || i % 5 === 0,
              },
              y: {
                labelFill: labelColor,
                labelFormatter: (v: number) => formatCurrency(v).replace(',00', ''),
                gridStrokeOpacity: 0.4,
              },
            }}
            tooltip={{ items: [{ channel: 'y', name: 'Ciro', valueFormatter: (v: number) => formatCurrency(v) }] }}
          />
        </Card>
      ) : null}

      {report.isError ? null : (
        <Card
          title={<span style={{ whiteSpace: 'normal' }}>{reportCaption(applied)}</span>}
          styles={{ body: { padding: 0 } }}
        >
          <Table<SalesRow>
            rowKey={(row) => row.period ?? row.label}
            loading={report.isPending}
            dataSource={hasData ? rows : []}
            pagination={rows.length > 50 ? { pageSize: 50, showSizeChanger: false } : false}
            locale={{ emptyText: <Empty description="Seçilen aralıkta kayıt yok." /> }}
            columns={[
              { title: groupOptions.find((o) => o.value === applied.groupBy)?.label, dataIndex: 'label' },
              { title: 'Sipariş Sayısı', dataIndex: 'order_count', align: 'right', render: formatNumber },
              { title: 'Satılan Adet', dataIndex: 'quantity', align: 'right', render: formatNumber },
              { title: 'Ciro', dataIndex: 'revenue', align: 'right', render: money },
              {
                title: (
                  <Tooltip title="Ürünlerin güncel maliyetiyle hesaplanır">
                    <span>Maliyet</span>
                  </Tooltip>
                ),
                dataIndex: 'cost',
                align: 'right',
                render: money,
              },
              { title: 'Brüt Kâr', dataIndex: 'gross_profit', align: 'right', render: money },
            ]}
            summary={() =>
              totals && hasData ? (
                <Table.Summary.Row style={{ fontWeight: 600 }}>
                  <Table.Summary.Cell index={0}>Toplam</Table.Summary.Cell>
                  <Table.Summary.Cell index={1} align="right">
                    {formatNumber(totals.order_count)}
                  </Table.Summary.Cell>
                  <Table.Summary.Cell index={2} align="right">
                    {formatNumber(totals.quantity)}
                  </Table.Summary.Cell>
                  <Table.Summary.Cell index={3} align="right">
                    {money(totals.revenue)}
                  </Table.Summary.Cell>
                  <Table.Summary.Cell index={4} align="right">
                    {money(totals.cost)}
                  </Table.Summary.Cell>
                  <Table.Summary.Cell index={5} align="right">
                    {money(totals.gross_profit)}
                  </Table.Summary.Cell>
                </Table.Summary.Row>
              ) : null
            }
          />
        </Card>
      )}
    </Space>
  );

  return (
    <PageContainer title="Raporlar">
      <Tabs
        defaultActiveKey="sales"
        items={[
          { key: 'sales', label: 'Satış Raporu', children: salesTab },
          { key: 'stock', label: 'Stok Raporu', children: <StockReportTab /> },
          { key: 'orders', label: 'Sipariş Raporu', children: <OrderReportTab /> },
        ]}
      />
    </PageContainer>
  );
}
