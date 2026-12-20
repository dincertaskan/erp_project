import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError, tokenStorage } from '@/api/client';
import type { CurrentUser } from '@/api/types';
import type { AuthContextValue } from '@/auth/context';
import { renderRoutes } from '@/test/render';
import { ChangePasswordPage } from './ChangePasswordPage';
import { ProfilePage } from './ProfilePage';

const auth: AuthContextValue = {
  user: null,
  isLoading: false,
  sessionExpired: false,
  signedOut: false,
  login: vi.fn(),
  logout: vi.fn(),
};

vi.mock('@/auth/useAuth', () => ({ useAuth: () => auth }));

const baseUser: CurrentUser = {
  id: 1,
  full_name: 'Elif Yılmaz',
  email: 'yonetici@example.com',
  role: 'admin',
  is_active: true,
  created_at: '2026-10-02T09:00:00Z',
  last_login_at: null,
  customer: null,
};

const routes = [
  { path: '/profile', element: <ProfilePage /> },
  { path: '/profile/password', element: <ChangePasswordPage /> },
];

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('ProfilePage', () => {
  it('shows only the name field for staff accounts', () => {
    auth.user = baseUser;
    renderRoutes(routes, '/profile');

    expect(screen.getByLabelText('Ad Soyad')).toHaveValue('Elif Yılmaz');
    expect(screen.queryByLabelText('Telefon')).not.toBeInTheDocument();
  });

  it('lets customers edit contact details and sends empty fields as null', async () => {
    auth.user = {
      ...baseUser,
      role: 'customer',
      customer: { id: 5, phone: '0532 555 01 23', company_name: null, address: null, city: 'İstanbul' },
    };
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: auth.user });
    renderRoutes(routes, '/profile');

    fireEvent.change(screen.getByLabelText('Telefon'), { target: { value: '' } });
    fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }));

    await waitFor(() =>
      expect(patch).toHaveBeenCalledWith('/auth/me', {
        full_name: 'Elif Yılmaz',
        phone: null,
        company_name: null,
        city: 'İstanbul',
        address: null,
      }),
    );
  });
});

describe('ChangePasswordPage', () => {
  it('shows red crosses on unmet password rules only after a submit attempt', async () => {
    auth.user = baseUser;
    renderRoutes(routes, '/profile/password');
    const states = () =>
      within(screen.getByRole('list', { name: 'Şifre kuralları' }))
        .getAllByRole('listitem')
        .map((item) => item.getAttribute('data-state'));

    expect(states()).toEqual(['pending', 'pending', 'pending', 'pending']);
    fireEvent.change(screen.getByLabelText('Yeni Şifre'), { target: { value: 'yeni' } });
    expect(states()).toEqual(['pending', 'pending', 'met', 'pending']);
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(screen.queryByText('Şifre en az 8 karakter olmalıdır.')).toBeNull();

    fireEvent.click(screen.getByRole('button', { name: 'Şifreyi Güncelle' }));
    await waitFor(() => expect(states()).toEqual(['failed', 'failed', 'met', 'failed']));
    expect(await screen.findByText('Şifre en az 8 karakter olmalıdır.')).toBeInTheDocument();
  });

  it('shows a wrong current password under that field', async () => {
    auth.user = baseUser;
    vi.spyOn(api, 'post').mockRejectedValue(
      new ApiError(400, 'INVALID_PASSWORD', 'Mevcut şifre hatalı.', [
        { field: 'current_password', message: 'Mevcut şifre hatalı.' },
      ]),
    );
    renderRoutes(routes, '/profile/password');

    fireEvent.change(screen.getByLabelText('Mevcut Şifre'), { target: { value: 'Eski1234' } });
    fireEvent.change(screen.getByLabelText('Yeni Şifre'), { target: { value: 'Yeni1234' } });
    fireEvent.change(screen.getByLabelText('Yeni Şifre Tekrarı'), { target: { value: 'Yeni1234' } });
    fireEvent.click(screen.getByRole('button', { name: 'Şifreyi Güncelle' }));

    const fieldError = await screen.findByText('Mevcut şifre hatalı.');
    expect(fieldError.closest('.ant-form-item')).toHaveTextContent('Mevcut Şifre');
  });

  it('shows the throttle message above the form and keeps the form usable', async () => {
    auth.user = baseUser;
    const message = 'Çok fazla hatalı deneme yapıldı. 15 dakika sonra tekrar deneyin.';
    const post = vi
      .spyOn(api, 'post')
      .mockRejectedValue(new ApiError(429, 'TOO_MANY_REQUESTS', message, { retry_after: 900 }));
    renderRoutes(routes, '/profile/password');

    fireEvent.change(screen.getByLabelText('Mevcut Şifre'), { target: { value: 'Eski1234' } });
    fireEvent.change(screen.getByLabelText('Yeni Şifre'), { target: { value: 'Yeni1234' } });
    fireEvent.change(screen.getByLabelText('Yeni Şifre Tekrarı'), { target: { value: 'Yeni1234' } });
    fireEvent.click(screen.getByRole('button', { name: 'Şifreyi Güncelle' }));

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(message);
    // Mesaj bir alana bağlanmaz; girilen değerler kalır ve form yeniden gönderilebilir.
    expect(alert.closest('.ant-form-item')).toBeNull();
    expect(screen.getByLabelText('Mevcut Şifre')).toHaveValue('Eski1234');
    const submit = screen.getByRole('button', { name: 'Şifreyi Güncelle' });
    await waitFor(() => expect(submit).toBeEnabled());
    fireEvent.click(submit);
    await waitFor(() => expect(post).toHaveBeenCalledTimes(2));
  });

  it('keeps this session with the new token after changing the password', async () => {
    auth.user = baseUser;
    tokenStorage.set('eski-token');
    const post = vi
      .spyOn(api, 'post')
      .mockResolvedValue({ data: { access_token: 'yeni-token', token_type: 'bearer', user: baseUser } });
    renderRoutes(routes, '/profile/password');

    fireEvent.change(screen.getByLabelText('Mevcut Şifre'), { target: { value: 'Eski1234' } });
    fireEvent.change(screen.getByLabelText('Yeni Şifre'), { target: { value: 'Yeni1234' } });
    fireEvent.change(screen.getByLabelText('Yeni Şifre Tekrarı'), { target: { value: 'Yeni1234' } });
    fireEvent.click(screen.getByRole('button', { name: 'Şifreyi Güncelle' }));

    expect(
      await screen.findByText('Şifreniz güncellendi. Diğer cihazlardaki oturumlarınız kapatıldı.'),
    ).toBeInTheDocument();
    expect(post).toHaveBeenCalledWith('/auth/me/password', { current_password: 'Eski1234', new_password: 'Yeni1234' });
    expect(tokenStorage.get()).toBe('yeni-token');
  });
});
