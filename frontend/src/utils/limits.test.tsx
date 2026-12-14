import { fireEvent, screen, waitForElementToBeRemoved } from '@testing-library/react';
import type { ReactElement } from 'react';
import { vi } from 'vitest';
import type { AuthContextValue } from '@/auth/context';
import { CustomerFormModal } from '@/components/CustomerFormModal';
import { RegisterPage } from '@/pages/auth/RegisterPage';
import { ProfilePage } from '@/pages/profile/ProfilePage';
import { renderRoutes } from '@/test/render';
import { FULL_NAME_MAX_LENGTH, FULL_NAME_MAX_MESSAGE } from './limits';

const auth: AuthContextValue = {
  user: {
    id: 1,
    full_name: 'Deniz Ak',
    email: 'deniz@example.com',
    role: 'customer',
    is_active: true,
    created_at: '2026-10-02T09:00:00Z',
    last_login_at: null,
    customer: { id: 5, phone: null, company_name: null, address: null, city: null },
  },
  isLoading: false,
  sessionExpired: false,
  signedOut: false,
  login: vi.fn(),
  logout: vi.fn(),
};

vi.mock('@/auth/useAuth', () => ({ useAuth: () => auth }));

const tooLong = 'a'.repeat(FULL_NAME_MAX_LENGTH + 1);

describe('full name limit', () => {
  it('is 100 characters with a single message', () => {
    expect(FULL_NAME_MAX_LENGTH).toBe(100);
    expect(FULL_NAME_MAX_MESSAGE).toBe('Ad soyad en fazla 100 karakter olabilir.');
  });

  const forms: Record<string, { path: string; render: () => ReactElement }> = {
    'register form': { path: '/register', render: () => <RegisterPage /> },
    'profile form': { path: '/profile', render: () => <ProfilePage /> },
    'customer form': {
      path: '/customers',
      render: () => <CustomerFormModal open customer={null} onOpenChange={vi.fn()} onSaved={vi.fn()} />,
    },
  };

  it.each(Object.keys(forms))('rejects a 101-character name in the %s', async (name) => {
    const { path, render } = forms[name];
    renderRoutes([{ path, element: render() }], path);

    fireEvent.change(await screen.findByLabelText('Ad Soyad'), { target: { value: tooLong } });

    expect(await screen.findByText(FULL_NAME_MAX_MESSAGE)).toBeInTheDocument();
  });

  it('accepts a 100-character name', async () => {
    renderRoutes([{ path: '/register', element: <RegisterPage /> }], '/register');
    const input = await screen.findByLabelText('Ad Soyad');

    // Önce sınırı aşan ad hatayı gösterir; 100 karaktere inince doğrulama yeniden çalışır ve hata kalkar.
    fireEvent.change(input, { target: { value: tooLong } });
    const error = await screen.findByText(FULL_NAME_MAX_MESSAGE);
    fireEvent.change(input, { target: { value: 'a'.repeat(FULL_NAME_MAX_LENGTH) } });

    await waitForElementToBeRemoved(error);
  });
});
