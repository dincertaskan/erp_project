import { screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api } from '@/api/client';
import type { AuditLog } from '@/api/audit';
import type { Page } from '@/api/types';
import { renderRoutes } from '@/test/render';
import { AuditLogsPage } from './AuditLogsPage';

const admin = { id: 1, full_name: 'Elif Yılmaz', email: 'yonetici@example.com' };

const base = { actor: admin, entity_id: null, old_value: null, new_value: null, ip_address: null };

const logs: AuditLog[] = [
  {
    ...base,
    id: 6,
    created_at: '2026-11-27T10:05:00Z',
    event_type: 'login_failed',
    actor: null,
    entity_type: 'user',
    entity_label: 'saldirgan@example.com',
    new_value: { reason: 'unknown_email' },
    ip_address: '203.0.113.7',
  },
  {
    ...base,
    id: 5,
    created_at: '2026-11-27T10:04:00Z',
    event_type: 'role_changed',
    entity_type: 'user',
    entity_id: 3,
    entity_label: 'depo@example.com',
    old_value: { role: 'customer' },
    new_value: { role: 'warehouse' },
  },
  {
    ...base,
    id: 4,
    created_at: '2026-11-27T10:03:00Z',
    event_type: 'product_price_changed',
    entity_type: 'product',
    entity_id: 7,
    entity_label: 'ELK-0001',
    old_value: { sale_price: '100.00', cost_price: '60.00' },
    new_value: { sale_price: '120.00', cost_price: '65.00' },
  },
  {
    ...base,
    id: 3,
    created_at: '2026-11-27T10:02:00Z',
    event_type: 'order_cancelled',
    entity_type: 'order',
    entity_id: 12,
    entity_label: 'SIP-2026-0012',
    old_value: { status: 'pending' },
    new_value: { status: 'cancelled' },
  },
  {
    ...base,
    id: 2,
    created_at: '2026-11-27T10:01:00Z',
    event_type: 'customer_status_changed',
    entity_type: 'customer',
    entity_id: 9,
    entity_label: 'deniz@firma.com',
    old_value: { is_active: true },
    new_value: { is_active: false },
  },
];

const page = <T,>(items: T[]): Page<T> => ({ items, total: items.length, page: 1, page_size: 20 });

function mockGet(items: AuditLog[] = logs) {
  return vi.spyOn(api, 'get').mockImplementation(async (url: string) => {
    if (url === '/audit-logs') return { data: page(items) };
    if (url === '/users') return { data: page([]) };
    throw new Error(`unexpected GET ${url}`);
  });
}

function renderPage() {
  return renderRoutes([{ path: '/audit-logs', element: <AuditLogsPage /> }], '/audit-logs');
}

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('AuditLogsPage', () => {
  it('shows who did what to which record with old and new values', async () => {
    mockGet();
    renderPage();

    expect(await screen.findByText('Rol: Müşteri → Depo Personeli')).toBeInTheDocument();
    expect(screen.getByText('Satış fiyatı: 100,00 ₺ → 120,00 ₺')).toBeInTheDocument();
    expect(screen.getByText('Maliyet: 60,00 ₺ → 65,00 ₺')).toBeInTheDocument();
    expect(screen.getByText('Durum: Onay Bekliyor → İptal')).toBeInTheDocument();
    expect(screen.getByText('Durum: Aktif → Pasif')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'SIP-2026-0012' })).toHaveAttribute('href', '/orders/12');
    expect(screen.getByRole('link', { name: 'ELK-0001' })).toHaveAttribute('href', '/products/7');
    expect(screen.getByRole('link', { name: 'deniz@firma.com' })).toHaveAttribute('href', '/customers/9');
    expect(screen.getAllByText('Elif Yılmaz').length).toBe(4);
    expect(document.title).toBe('İşlem Geçmişi · Akıllı ERP');
  });

  it('shows failed logins with the tried e-mail, reason and IP but no user', async () => {
    mockGet([logs[0]]);
    renderPage();

    const row = (await screen.findByText('saldirgan@example.com')).closest('tr') as HTMLElement;
    expect(within(row).getByText('Başarısız Giriş')).toBeInTheDocument();
    expect(within(row).getByText('Bilinmiyor')).toBeInTheDocument();
    expect(within(row).getByText('Neden: Kayıtlı olmayan e-posta')).toBeInTheDocument();
    expect(within(row).getByText('203.0.113.7')).toBeInTheDocument();
  });

  it('asks for the last seven days and shows an empty state', async () => {
    const get = mockGet([]);
    renderPage();

    expect(await screen.findByText('Seçilen aralıkta kayıt yok.')).toBeInTheDocument();
    const lastParams = () => {
      const calls = get.mock.calls.filter(([url]) => url === '/audit-logs');
      return calls[calls.length - 1]?.[1]?.params as Record<string, unknown> | undefined;
    };
    await waitFor(() => expect(lastParams()).toMatchObject({ page: 1, page_size: 20 }));
    expect(typeof lastParams()?.from).toBe('string');
    expect(typeof lastParams()?.to).toBe('string');
  });

  it('shows stock recommendation runs and decisions with readable values', async () => {
    mockGet([
      {
        ...base,
        id: 10,
        created_at: '2026-12-14T10:01:00Z',
        event_type: 'recommendation_decided',
        entity_type: 'recommendation',
        entity_id: 41,
        entity_label: 'ELK-0001',
        old_value: { status: 'pending', order_quantity: 15 },
        new_value: {
          action: 'adjust',
          status: 'adjusted',
          order_quantity: 20,
          purchase_order_id: 12,
          purchase_order_code: 'SAT-2026-000012',
        },
      },
      {
        ...base,
        id: 9,
        created_at: '2026-12-14T10:00:00Z',
        event_type: 'recommendations_generated',
        entity_type: 'recommendation',
        entity_label: 'Stok önerileri',
        new_value: {
          created: 1250,
          skipped: 3,
          skipped_pending: 1,
          skipped_open_order: 2,
          skipped_recently_rejected: 0,
          category_id: null,
        },
      },
      {
        ...base,
        id: 10,
        created_at: '2026-12-14T10:30:00Z',
        event_type: 'recommendations_generated',
        entity_type: 'recommendation',
        entity_label: 'Stok önerileri',
        new_value: { created: 2, skipped: 0, category_id: 7, category_name: 'Elektronik' },
      },
      {
        ...base,
        id: 12,
        created_at: '2026-12-14T10:40:00Z',
        event_type: 'recommendations_generated',
        entity_type: 'recommendation',
        entity_label: 'Stok önerileri',
        new_value: { created: 4, skipped: 0, category_id: 8 },
      },
    ]);
    renderPage();

    expect(await screen.findByText('Öneri Kararı')).toBeInTheDocument();
    expect(screen.getAllByText('Öneri Üretimi')).toHaveLength(3);
    expect(screen.getByText('Karar: Düzelt')).toBeInTheDocument();
    expect(screen.getByText('Durum: Beklemede → Düzeltildi')).toBeInTheDocument();
    expect(screen.getByText('Sipariş miktarı: 15 → 20')).toBeInTheDocument();
    expect(screen.getByText('Satın alma taslağı: SAT-2026-000012')).toBeInTheDocument();
    expect(screen.getByText('Yeni öneri: 1.250')).toBeInTheDocument();
    expect(screen.getByText('Atlanan ürün: 3')).toBeInTheDocument();
    expect(screen.getByText('Açık satın alma siparişi olan: 2')).toBeInTheDocument();
    expect(screen.getByText('Kategori: Tümü')).toBeInTheDocument();
    expect(screen.getByText('Kategori: Elektronik')).toBeInTheDocument();
    expect(screen.getByText('Kategori: #8')).toBeInTheDocument();
    expect(screen.queryByText(/category_name/)).not.toBeInTheDocument();
    expect(screen.queryByText(/purchase_order_id/)).not.toBeInTheDocument();
  });

  it('shows the stock recommendation cleanup counts', async () => {
    mockGet([
      {
        ...base,
        id: 11,
        created_at: '2026-12-14T11:00:00Z',
        actor: null,
        event_type: 'recommendations_cleaned',
        entity_type: 'recommendation',
        entity_label: 'Stok önerileri',
        new_value: { ineligible: 33012, duplicates: 4, notifications: 66024, before: '2026-12-01' },
      },
    ]);
    renderPage();

    expect(await screen.findByText('Öneri Temizliği')).toBeInTheDocument();
    expect(screen.getByText('Kurala uymayan öneri: 33.012')).toBeInTheDocument();
    expect(screen.getByText('Mükerrer öneri: 4')).toBeInTheDocument();
    expect(screen.getByText('Eski bildirim: 66.024')).toBeInTheDocument();
    expect(screen.getByText('Şu tarihten önce oluşanlar: 01.12.2026')).toBeInTheDocument();
  });

  it('shows purchase order receipts and sends with readable values', async () => {
    mockGet([
      {
        ...base,
        id: 8,
        created_at: '2026-12-02T10:00:00Z',
        event_type: 'purchase_order_received',
        entity_type: 'purchase_order',
        entity_id: 12,
        entity_label: 'SAT-2026-000012',
        new_value: { status: 'partially_received', lines: [{ sku: 'ELK-0001', quantity: 6 }], quantity: 6 },
      },
      {
        ...base,
        id: 7,
        created_at: '2026-12-01T10:00:00Z',
        event_type: 'purchase_order_sent',
        entity_type: 'purchase_order',
        entity_id: 12,
        entity_label: 'SAT-2026-000012',
        new_value: { order_date: '2026-12-01', expected_date: '2026-12-08' },
      },
    ]);
    renderPage();

    expect(await screen.findByText('Durum: Kısmen Teslim Alındı')).toBeInTheDocument();
    expect(screen.getByText('Teslim alınan: ELK-0001 × 6')).toBeInTheDocument();
    expect(screen.getByText('Beklenen teslim: 08.12.2026')).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: 'SAT-2026-000012' })[0]).toHaveAttribute('href', '/purchase-orders/12');
    expect(screen.getByText('Satın Alma Teslimi')).toBeInTheDocument();
  });
});
