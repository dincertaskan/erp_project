import dayjs from 'dayjs';
import {
  formatAxisCurrency,
  formatCurrency,
  formatDate,
  formatDateTime,
  formatDecimal,
  formatNumber,
  formatRelative,
  formatWithMonthName,
} from './format';
import { getStockStatus } from './labels';

describe('formatCurrency', () => {
  it('formats amounts as "1.250,00 ₺"', () => {
    expect(formatCurrency(1250)).toBe('1.250,00 ₺');
    expect(formatCurrency('14990')).toBe('14.990,00 ₺');
    expect(formatCurrency(0.5)).toBe('0,50 ₺');
  });

  it('shows a dash for missing values', () => {
    expect(formatCurrency(null)).toBe('–');
    expect(formatCurrency('abc')).toBe('–');
  });
});

describe('date and number formatting', () => {
  it('uses DD.MM.YYYY HH:mm', () => {
    expect(formatDateTime('2026-11-12T14:30:00')).toBe('12.11.2026 14:30');
    expect(formatDate('2026-11-12T14:30:00')).toBe('12.11.2026');
  });

  it('groups thousands with dots', () => {
    expect(formatNumber(12500)).toBe('12.500');
  });
});

describe('getStockStatus', () => {
  it('treats stock below the minimum as critical', () => {
    expect(getStockStatus(4, 5)).toBe('critical');
    expect(getStockStatus(5, 5)).toBe('sufficient');
    expect(getStockStatus(0, 5)).toBe('out_of_stock');
  });
});

describe('locale-sensitive formats', () => {
  it('stay Turkish even if another library switches the global dayjs locale', () => {
    dayjs.locale('en');
    expect(formatWithMonthName('2026-11-21', 'D MMM')).toBe('21 Kas');
    expect(formatRelative(dayjs().subtract(5, 'minute').toDate())).toBe('5 dakika önce');
  });
});

describe('formatDecimal', () => {
  it('uses Turkish separators and at most two decimals', () => {
    expect(formatDecimal(10.25)).toBe('10,25');
    expect(formatDecimal(44.6549)).toBe('44,65');
    expect(formatDecimal(1250.5)).toBe('1.250,5');
    expect(formatDecimal(0)).toBe('0');
    expect(formatDecimal(null)).toBe('–');
  });
});

describe('formatAxisCurrency', () => {
  it('writes full Turkish numbers and spells out large units instead of "B"', () => {
    expect(formatAxisCurrency(0)).toBe('0 ₺');
    expect(formatAxisCurrency(1200)).toBe('1.200 ₺');
    expect(formatAxisCurrency(85000)).toBe('85.000 ₺');
    expect(formatAxisCurrency(250000)).toBe('250 bin ₺');
    expect(formatAxisCurrency(1250000)).toBe('1,3 mn ₺');
    expect(formatAxisCurrency(12000000)).toBe('12 mn ₺');
    expect(formatAxisCurrency(1200)).not.toMatch(/B/);
  });
});
