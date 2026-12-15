import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { renderRoutes } from '@/test/render';
import { clickRowMenuItem, findRowMenuItem } from '@/test/rowActions';
import { RowActionButton, RowActions, type RowActionItem } from './RowActions';
import { statusActionItem } from './statusActionItem';

function renderRow(items: RowActionItem[], primary = <RowActionButton>Düzenle</RowActionButton>) {
  const view = renderRoutes(
    [
      {
        path: '/',
        element: (
          <div data-testid="row">
            <RowActions primary={primary} items={items} />
          </div>
        ),
      },
      { path: '/products/7', element: <p>Ürün detayı</p> },
    ],
    '/',
  );
  return { ...view, row: screen.getByTestId('row') };
}

describe('RowActions', () => {
  it('shows the primary action with the shared filled style and keeps the row on one line', () => {
    const { row } = renderRow([{ key: 'detail', label: 'Detay', to: '/products/7' }]);

    const primary = within(row).getByRole('button', { name: 'Düzenle' });
    expect(primary).toHaveClass('ant-btn-color-primary', 'ant-btn-variant-filled', 'ant-btn-sm');
    expect(row.firstElementChild).toHaveStyle({ display: 'flex', flexWrap: 'nowrap', whiteSpace: 'nowrap' });
  });

  it('runs a menu item from the overflow menu', async () => {
    const onClick = vi.fn();
    const { row } = renderRow([{ key: 'role', label: 'Rol Ata', onClick }]);

    await clickRowMenuItem(row, 'Rol Ata');

    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it('navigates for items with an address', async () => {
    const { row, router } = renderRow([{ key: 'detail', label: 'Detay', to: '/products/7' }]);

    await clickRowMenuItem(row, 'Detay');

    await waitFor(() => expect(router.state.location.pathname).toBe('/products/7'));
  });

  it('asks before running a confirmed danger item', async () => {
    const onChange = vi.fn();
    const { row } = renderRow([
      statusActionItem({ isActive: true, title: 'Ürün pasife alınsın mı?', description: 'Açıklama', onChange }),
    ]);

    const item = await findRowMenuItem(row, 'Pasife Al');
    expect(item).toHaveClass('ant-dropdown-menu-item-danger');
    fireEvent.click(item);

    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveTextContent('Ürün pasife alınsın mı?');
    expect(dialog).toHaveTextContent('Açıklama');
    expect(onChange).not.toHaveBeenCalled();
    expect(within(dialog).getByRole('button', { name: 'Vazgeç' })).toBeInTheDocument();
    const ok = within(dialog).getByRole('button', { name: 'Pasife Al' });
    expect(ok).toHaveClass('ant-btn-dangerous');
    fireEvent.click(ok);

    await waitFor(() => expect(onChange).toHaveBeenCalledWith(false));
  });

  it('activates without asking', async () => {
    const onChange = vi.fn();
    const { row } = renderRow([statusActionItem({ isActive: false, title: 'Pasife alınsın mı?', onChange })]);

    const item = await findRowMenuItem(row, 'Aktifleştir');
    expect(item).not.toHaveClass('ant-dropdown-menu-item-danger');
    fireEvent.click(item);

    expect(onChange).toHaveBeenCalledWith(true);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('hides the overflow button when there are no other actions', () => {
    const { row } = renderRow([]);

    expect(within(row).getByRole('button', { name: 'Düzenle' })).toBeInTheDocument();
    expect(within(row).queryByRole('button', { name: 'Diğer işlemler' })).not.toBeInTheDocument();
  });

  it('renders a linked primary action as a link', async () => {
    const { row, router } = renderRow([], <RowActionButton to="/products/7">Detay</RowActionButton>);

    const link = within(row).getByRole('link', { name: 'Detay' });
    expect(link).toHaveAttribute('href', '/products/7');
    fireEvent.click(link);

    await waitFor(() => expect(router.state.location.pathname).toBe('/products/7'));
  });
});
