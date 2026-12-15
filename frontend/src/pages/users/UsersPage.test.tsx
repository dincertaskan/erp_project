import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError } from '@/api/client';
import type { User } from '@/api/types';
import type { AuthContextValue } from '@/auth/context';
import { clickRowMenuItem, confirmDialog, findRowMenuItem } from '@/test/rowActions';
import { renderRoutes } from '@/test/render';
import { UsersPage } from './UsersPage';

const me: User = {
  id: 1,
  full_name: 'Elif Yılmaz',
  email: 'yonetici@example.com',
  role: 'admin',
  is_active: true,
  created_at: '2026-11-01T10:00:00Z',
  last_login_at: '2026-11-21T09:00:00Z',
};
const staff: User = { ...me, id: 2, full_name: 'Ayşe Kaya', email: 'depo@example.com', role: 'warehouse' };

const auth: AuthContextValue = {
  user: { ...me, customer: null },
  isLoading: false,
  sessionExpired: false,
  signedOut: false,
  login: vi.fn(),
  logout: vi.fn(),
};

vi.mock('@/auth/useAuth', () => ({ useAuth: () => auth }));

describe('UsersPage', () => {
  it('lists users and blocks actions on the signed-in admin', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({ data: { items: [me, staff], total: 2, page: 1, page_size: 20 } });
    renderRoutes([{ path: '/users', element: <UsersPage /> }], '/users');

    const ownRow = (await screen.findByText('yonetici@example.com')).closest('tr') as HTMLElement;
    const staffRow = screen.getByText('depo@example.com').closest('tr') as HTMLElement;

    expect(within(ownRow).getByRole('button', { name: 'Rol Ata' })).toBeDisabled();
    expect(within(ownRow).queryByRole('button', { name: 'Diğer işlemler' })).not.toBeInTheDocument();
    expect(within(staffRow).getByText('Depo Personeli')).toBeInTheDocument();
    expect(within(staffRow).getByRole('button', { name: 'Rol Ata' })).toBeEnabled();
    expect(await findRowMenuItem(staffRow, 'Pasife Al')).toBeInTheDocument();
  });

  const renderPage = () => {
    const get = vi
      .spyOn(api, 'get')
      .mockResolvedValue({ data: { items: [me, staff], total: 2, page: 1, page_size: 20 } });
    renderRoutes([{ path: '/users', element: <UsersPage /> }], '/users');
    return get;
  };
  const findStaffRow = async () => (await screen.findByText('depo@example.com')).closest('tr') as HTMLElement;
  const usersRequests = (get: ReturnType<typeof renderPage>) => get.mock.calls.filter(([url]) => url === '/users');

  it('changes a role after saving the role dialog and reloads the list', async () => {
    const get = renderPage();
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: { ...staff, role: 'admin' } });

    fireEvent.click(within(await findStaffRow()).getByRole('button', { name: 'Rol Ata' }));
    const dialog = await screen.findByRole('dialog', { name: 'Rol Ata · Ayşe Kaya' });
    expect(within(dialog).getByRole('radio', { name: 'Depo Personeli' })).toBeChecked();
    fireEvent.click(within(dialog).getByRole('radio', { name: 'Yönetici' }));
    expect(patch).not.toHaveBeenCalled();
    fireEvent.click(within(dialog).getByRole('button', { name: 'Kaydet' }));

    await waitFor(() => expect(patch).toHaveBeenCalledWith('/users/2/role', { role: 'admin' }));
    expect(await screen.findByText('Rol güncellendi.')).toBeInTheDocument();
    await waitFor(() => expect(usersRequests(get).length).toBeGreaterThan(1));
  });

  it('deactivates an account after confirmation', async () => {
    const get = renderPage();
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: { ...staff, is_active: false } });

    await clickRowMenuItem(await findStaffRow(), 'Pasife Al');
    expect(await screen.findByRole('dialog')).toHaveTextContent('Hesap pasife alınsın mı?');
    expect(patch).not.toHaveBeenCalled();
    await confirmDialog('Pasife Al');

    await waitFor(() => expect(patch).toHaveBeenCalledWith('/users/2/status', { is_active: false }));
    expect(await screen.findByText('Hesap pasife alındı; kullanıcı giriş yapamaz.')).toBeInTheDocument();
    await waitFor(() => expect(usersRequests(get).length).toBeGreaterThan(1));
  });

  it('shows the server message and keeps the role dialog open when the change is rejected', async () => {
    renderPage();
    vi.spyOn(api, 'patch').mockRejectedValue(
      new ApiError(409, 'LAST_ADMIN', 'Sistemdeki son aktif yönetici değiştirilemez.'),
    );

    fireEvent.click(within(await findStaffRow()).getByRole('button', { name: 'Rol Ata' }));
    const dialog = await screen.findByRole('dialog', { name: 'Rol Ata · Ayşe Kaya' });
    fireEvent.click(within(dialog).getByRole('radio', { name: 'Müşteri' }));
    fireEvent.click(within(dialog).getByRole('button', { name: 'Kaydet' }));

    expect(await screen.findByText('Sistemdeki son aktif yönetici değiştirilemez.')).toBeInTheDocument();
    expect(screen.getByRole('dialog', { name: 'Rol Ata · Ayşe Kaya' })).toBeInTheDocument();
    expect(screen.queryByText('Rol güncellendi.')).not.toBeInTheDocument();
  });
});
