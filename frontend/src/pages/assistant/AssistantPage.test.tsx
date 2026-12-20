import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchAssistantSampleQueries, sendAssistantQuery, type AssistantQueryResponse } from '@/api/assistant';
import type { CurrentUser } from '@/api/types';
import type { UserRole } from '@/utils/labels';
import { AssistantPage } from './AssistantPage';

const authState: { user: CurrentUser | null } = { user: null };

vi.mock('@/auth/useAuth', () => ({
  useAuth: () => authState,
}));

vi.mock('@/api/assistant', () => ({
  sendAssistantQuery: vi.fn(),
  fetchAssistantSampleQueries: vi.fn(),
  confirmAssistantQuery: vi.fn(),
  validateAssistantSuite: vi.fn(),
}));

function userWithRole(role: UserRole): CurrentUser {
  return {
    id: 1,
    full_name: 'Test Kullanıcı',
    email: 'test@example.com',
    role,
    is_active: true,
    created_at: '2026-11-01T10:00:00Z',
    last_login_at: null,
    customer: null,
  };
}

describe('AssistantPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(fetchAssistantSampleQueries).mockResolvedValue([]);
  });

  it('shows only the sample questions the server allows for the role', async () => {
    authState.user = userWithRole('warehouse');
    vi.mocked(fetchAssistantSampleQueries).mockResolvedValue([
      'Genel stok özeti nedir?',
      'Kritik stoktaki ürünleri listele',
    ]);
    vi.mocked(sendAssistantQuery).mockResolvedValue({
      status: 'ok',
      requires_confirmation: false,
      tool: 'critical_stock',
      message: 'Kritik stokta toplam 3 kayıt bulundu.',
      data: { total: 3 },
    });
    render(<AssistantPage />);

    fireEvent.click(await screen.findByRole('button', { name: 'Kritik stoktaki ürünleri listele' }));

    expect(screen.getByRole('button', { name: 'Genel stok özeti nedir?' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /satış raporu/ })).not.toBeInTheDocument();
    await waitFor(() => expect(sendAssistantQuery).toHaveBeenCalledWith('Kritik stoktaki ürünleri listele'));
  });

  it('still lets the user type a question when sample questions cannot be loaded', async () => {
    authState.user = userWithRole('warehouse');
    vi.mocked(fetchAssistantSampleQueries).mockRejectedValue(new Error('ağ hatası'));
    render(<AssistantPage />);

    await waitFor(() => expect(fetchAssistantSampleQueries).toHaveBeenCalled());
    expect(screen.getByRole('textbox', { name: 'Asistana sorunuz' })).toBeEnabled();
  });

  it('shows the validation suite button to admins', () => {
    authState.user = userWithRole('admin');
    render(<AssistantPage />);
    expect(screen.getByRole('textbox', { name: 'Asistana sorunuz' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Sistem Doğrulama' })).toBeInTheDocument();
  });

  it('hides the validation suite button from warehouse staff', () => {
    authState.user = userWithRole('warehouse');
    render(<AssistantPage />);
    expect(screen.queryByRole('button', { name: 'Sistem Doğrulama' })).not.toBeInTheDocument();
  });

  async function ask(response: AssistantQueryResponse) {
    authState.user = userWithRole('admin');
    vi.mocked(sendAssistantQuery).mockResolvedValue(response);
    render(<AssistantPage />);
    fireEvent.change(screen.getByRole('textbox', { name: 'Asistana sorunuz' }), { target: { value: 'soru' } });
    fireEvent.click(screen.getByRole('button', { name: /Sor/ }));
    await screen.findByText(response.message);
  }

  it('formats summary numbers in Turkish and labels the tool and status', async () => {
    await ask({
      status: 'ok',
      requires_confirmation: false,
      tool: 'stock_summary',
      message: 'Stok özeti hazır.',
      data: { active_products: 32959, critical_count: 7376, today_movements: 0 },
    });

    expect(screen.getByText('32.959')).toBeInTheDocument();
    expect(screen.getByText('7.376')).toBeInTheDocument();
    expect(screen.queryByText(/32,959/)).not.toBeInTheDocument();
    expect(screen.getByText('Stok Özeti')).toBeInTheDocument();
    expect(screen.getByText('Tamamlandı')).toBeInTheDocument();
    expect(screen.queryByText('stock_summary')).not.toBeInTheDocument();
  });

  it('renders nested objects, money, numbers and statuses in table cells', async () => {
    await ask({
      status: 'ok',
      requires_confirmation: false,
      tool: 'critical_stock',
      message: 'Kritik stokta toplam 1 kayıt bulundu.',
      data: {
        total: 1,
        items: [
          {
            id: 5,
            sku: 'EL-0001',
            name: 'Kulaklık',
            description: 'Kablosuz',
            category: { id: 3, name: 'Elektronik' },
            sale_price: '1250.00',
            stock: 1500,
            min_stock: 2000,
            reorder_point: null,
            critical_threshold: 2000,
            stock_status: 'critical',
          },
        ],
      },
    });

    expect(screen.getByText('Elektronik')).toBeInTheDocument();
    expect(screen.queryByText(/"id"/)).not.toBeInTheDocument();
    expect(screen.getByText('1.250,00 ₺')).toBeInTheDocument();
    expect(screen.getByText('1.500')).toBeInTheDocument();
    expect(screen.getByText('Kritik')).toBeInTheDocument();
    expect(screen.getByText('Kritik Stok')).toBeInTheDocument();
    expect(screen.queryByText('critical_stock')).not.toBeInTheDocument();
    // Eşik tek sütunda ve ekranlardaki adla görünür.
    expect(screen.getByRole('columnheader', { name: 'Kritik eşik' })).toBeInTheDocument();
    expect(screen.getByText('2.000')).toBeInTheDocument();
    expect(screen.queryByRole('columnheader', { name: /Asgari|Min/ })).not.toBeInTheDocument();
  });

  it('labels write actions that need confirmation in Turkish', async () => {
    await ask({
      status: 'confirmation_required',
      requires_confirmation: true,
      tool: 'create_purchase_draft',
      message: 'Bu işlem veri değiştirir.',
      data: null,
    });

    expect(screen.getByText('Onay Gerekli')).toBeInTheDocument();
    expect(screen.getByText('Satın Alma Taslağı Oluştur')).toBeInTheDocument();
    expect(screen.queryByText('confirmation_required')).not.toBeInTheDocument();
  });
});
