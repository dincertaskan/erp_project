import type { TablePaginationConfig } from 'antd';
import { formatNumber } from './format';

/** "81–100 / 32.965 ürün" biçiminde toplam metni */
export const paginationTotal =
  (unit = 'kayıt') =>
  (total: number, [from, to]: [number, number]) =>
    `${formatNumber(from)}–${formatNumber(to)} / ${formatNumber(total)} ${unit}`;

/** Sunucu taraflı sayfalanan tabloların ortak ayarı (20 / 50 / 100) */
export const tablePagination: TablePaginationConfig = {
  defaultPageSize: 20,
  pageSizeOptions: [20, 50, 100],
  showSizeChanger: true,
  // Geçerli sayfanın iki yanında birer sayfa; uzun listelerde satır sade kalır
  showLessItems: true,
  showTotal: paginationTotal(),
  // Sayfa numaraları da binlik ayraçla: 1.649
  itemRender: (page, type, element) => (type === 'page' ? formatNumber(page) : element),
  // ProTable, antd'nin Türkçe sayfalama metnini kendi metniyle eziyor.
  locale: { items_per_page: '/ sayfa' },
};

/** Ortak ayar, toplam metninde tabloya özgü birimle ("ürün", "sipariş") */
export const tablePaginationOf = (unit: string): TablePaginationConfig => ({
  ...tablePagination,
  showTotal: paginationTotal(unit),
});
