import dayjs from 'dayjs';
import 'dayjs/locale/tr';
import relativeTime from 'dayjs/plugin/relativeTime';

dayjs.extend(relativeTime);

// ProComponents dayjs'in genel dilini kendi ayarına çekebiliyor; dile bağlı çıktılarda Türkçe açıkça verilir.
const tr = (value: string | Date) => dayjs(value).locale('tr');

const numberFormat = new Intl.NumberFormat('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const integerFormat = new Intl.NumberFormat('tr-TR');
const decimalFormat = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 2 });

/** 1250 -> "1.250,00 ₺" */
export function formatCurrency(value: number | string | null | undefined): string {
  if (value === null || value === undefined || value === '') return '–';
  const amount = typeof value === 'string' ? Number(value) : value;
  if (Number.isNaN(amount)) return '–';
  return `${numberFormat.format(amount)} ₺`;
}

/** 12500 -> "12.500" */
export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return '–';
  return integerFormat.format(value);
}

/** 10.25 -> "10,25", 1250.5 -> "1.250,5" (en fazla iki ondalık) */
export function formatDecimal(value: number | null | undefined): string {
  if (value === null || value === undefined) return '–';
  return decimalFormat.format(value);
}

/** ISO tarih -> "12.11.2026 14:30" */
export function formatDateTime(value: string | Date | null | undefined): string {
  if (!value) return '–';
  return dayjs(value).format('DD.MM.YYYY HH:mm');
}

/** ISO tarih -> "12.11.2026" */
export function formatDate(value: string | Date | null | undefined): string {
  if (!value) return '–';
  return dayjs(value).format('DD.MM.YYYY');
}

/** "5 dakika önce" */
export function formatRelative(value: string | Date | null | undefined): string {
  if (!value) return '–';
  return tr(value).fromNow();
}

/** Ay adı içeren biçimler: "21 Kas", "Kas 26" */
export function formatWithMonthName(value: string | Date, pattern: string): string {
  return tr(value).format(pattern);
}

const percentFormat = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 1 });

/** 12.5 -> "%12,5" (Türkçede yüzde işareti sayıdan önce yazılır) */
export function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '–';
  const sign = value < 0 ? '-' : '';
  return `${sign}%${percentFormat.format(Math.abs(value))}`;
}

const shortFormat = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 1 });

/**
 * Grafik ekseni için tutar: 1200 -> "1.200 ₺", 250000 -> "250 bin ₺", 1250000 -> "1,3 mn ₺".
 * Kısa gösterim "B" (milyar ile karışıyor) yerine açık "bin" / "mn" ekleriyle yazılır.
 */
export function formatAxisCurrency(value: number): string {
  const abs = Math.abs(value);
  if (abs >= 1_000_000) return `${shortFormat.format(value / 1_000_000)} mn ₺`;
  if (abs >= 100_000) return `${shortFormat.format(value / 1_000)} bin ₺`;
  return `${integerFormat.format(value)} ₺`;
}
