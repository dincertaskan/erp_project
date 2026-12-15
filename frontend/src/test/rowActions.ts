import { fireEvent, screen, waitFor, within } from '@testing-library/react';

/** Satırdaki "⋯" menüsünü açar ve açık menüdeki öğeyi döndürür. */
export async function findRowMenuItem(row: HTMLElement, name: string) {
  fireEvent.click(within(row).getByRole('button', { name: 'Diğer işlemler' }));
  let menu: HTMLElement | undefined;
  await waitFor(() => {
    menu = document.querySelector<HTMLElement>('.ant-dropdown:not(.ant-dropdown-hidden)') ?? undefined;
    expect(menu).toBeDefined();
  });
  return within(menu!).getByRole('menuitem', { name });
}

/** Satırdaki "⋯" menüsünden bir işlemi çalıştırır. */
export async function clickRowMenuItem(row: HTMLElement, name: string) {
  fireEvent.click(await findRowMenuItem(row, name));
}

/** Açılan onay penceresinde onay düğmesine basar ve pencereyi döndürür. */
export async function confirmDialog(okText: string) {
  const dialog = await screen.findByRole('dialog');
  fireEvent.click(within(dialog).getByRole('button', { name: okText }));
  return dialog;
}
