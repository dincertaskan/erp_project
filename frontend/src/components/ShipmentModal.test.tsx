import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { vi } from 'vitest';
import { api, ApiError } from '@/api/client';
import type { OrderListItem } from '@/api/orders';
import { renderRoutes } from '@/test/render';
import { OrderActions } from './OrderActions';
import { formatDeliveryRange, lastCarrier } from '@/utils/shipment';
import { ShipmentInfo } from './ShipmentInfo';
import { ShipmentModal } from './ShipmentModal';

const order: OrderListItem = {
  id: 41,
  order_code: 'SIP-2026-000041',
  created_at: '2026-11-20T09:00:00Z',
  status: 'preparing',
  customer: { id: 3, full_name: 'Can Demir' },
  item_count: 2,
  total_amount: '1250.00',
  payment_method: 'bank_transfer',
  source: 'app',
  stock_sufficient: null,
  allowed_actions: ['ship'],
};

function renderShip(onDone = vi.fn()) {
  renderRoutes([{ path: '/', element: <OrderActions order={order} onDone={onDone} /> }], '/');
  return onDone;
}

async function openShipDialog() {
  fireEvent.click(screen.getByRole('button', { name: 'Kargoya Ver' }));
  const dialog = await screen.findByRole('dialog');
  expect(dialog).toHaveTextContent('SIP-2026-000041 · Kargoya Ver');
  return dialog;
}

const submit = (dialog: HTMLElement) => fireEvent.click(within(dialog).getByRole('button', { name: 'Kargoya Ver' }));

beforeEach(() => {
  vi.restoreAllMocks();
});

describe('ship dialog', () => {
  it('explains the tracking number format and marks the carrier optional', async () => {
    renderShip();
    const dialog = await openShipDialog();

    expect(
      within(dialog).getByText('5 ile 40 karakter arası, harf, rakam ve tire. Örnek: YK-123456789'),
    ).toBeInTheDocument();
    expect(within(dialog).getByLabelText('Kargo Firması (isteğe bağlı)')).toBeInTheDocument();
  });

  it('requires a tracking number before shipping', async () => {
    const post = vi.spyOn(api, 'post');
    renderShip();
    const dialog = await openShipDialog();

    submit(dialog);

    expect(await within(dialog).findByText('Takip numarasını girin.')).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it.each(['AB12', 'AB 12345', 'ŞÇ-12345'])('rejects the tracking number %s', async (number) => {
    const post = vi.spyOn(api, 'post');
    renderShip();
    const dialog = await openShipDialog();

    fireEvent.change(within(dialog).getByLabelText('Takip Numarası'), { target: { value: number } });
    submit(dialog);

    expect(
      await within(dialog).findByText('Takip numarası 5-40 karakter olmalı; yalnızca harf, rakam ve tire içerebilir.'),
    ).toBeInTheDocument();
    expect(post).not.toHaveBeenCalled();
  });

  it('sends the trimmed tracking number with the carrier and reports success', async () => {
    const updated = { ...order, status: 'shipped', tracking_number: 'YK-123456789' };
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: updated });
    const onDone = renderShip();
    const dialog = await openShipDialog();

    fireEvent.change(within(dialog).getByLabelText('Takip Numarası'), { target: { value: '  YK-123456789 ' } });
    fireEvent.change(within(dialog).getByLabelText('Kargo Firması (isteğe bağlı)'), {
      target: { value: 'Aras Kargo' },
    });
    submit(dialog);

    await waitFor(() => expect(onDone).toHaveBeenCalledWith(updated));
    expect(post).toHaveBeenCalledWith('/orders/41/ship', { tracking_number: 'YK-123456789', carrier: 'Aras Kargo' });
    expect(await screen.findByText('SIP-2026-000041: Sipariş kargoya verildi.')).toBeInTheDocument();
  });

  it('sends no carrier when it is left empty', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: { ...order, status: 'shipped' } });
    renderShip();
    const dialog = await openShipDialog();

    fireEvent.change(within(dialog).getByLabelText('Takip Numarası'), { target: { value: '1234567' } });
    submit(dialog);

    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/orders/41/ship', { tracking_number: '1234567', carrier: null }),
    );
  });

  it('opens with the carrier used for the last shipment', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: { ...order, status: 'shipped' } });
    renderShip();
    let dialog = await openShipDialog();
    expect(within(dialog).getByLabelText('Kargo Firması (isteğe bağlı)')).toHaveValue('');

    fireEvent.change(within(dialog).getByLabelText('Takip Numarası'), { target: { value: 'YK-123456789' } });
    fireEvent.change(within(dialog).getByLabelText('Kargo Firması (isteğe bağlı)'), {
      target: { value: 'Aras Kargo' },
    });
    submit(dialog);
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    dialog = await openShipDialog();
    expect(within(dialog).getByLabelText('Kargo Firması (isteğe bağlı)')).toHaveValue('Aras Kargo');
    fireEvent.change(within(dialog).getByLabelText('Takip Numarası'), { target: { value: 'YK-987654321' } });
    submit(dialog);
    await waitFor(() =>
      expect(post).toHaveBeenLastCalledWith('/orders/41/ship', {
        tracking_number: 'YK-987654321',
        carrier: 'Aras Kargo',
      }),
    );
  });

  it('does not remember the carrier when shipping fails', async () => {
    vi.spyOn(api, 'post').mockRejectedValue(new ApiError(409, 'INVALID_TRANSITION', 'Olmadı.'));
    renderShip();
    const dialog = await openShipDialog();

    fireEvent.change(within(dialog).getByLabelText('Takip Numarası'), { target: { value: 'YK-123456789' } });
    fireEvent.change(within(dialog).getByLabelText('Kargo Firması (isteğe bağlı)'), { target: { value: 'MNG Kargo' } });
    submit(dialog);

    expect(await screen.findByText('Olmadı.')).toBeInTheDocument();
    expect(lastCarrier.get()).toBeUndefined();
  });

  it('keeps the order carrier when editing existing shipment details', async () => {
    lastCarrier.remember('PTT Kargo');
    renderRoutes(
      [
        {
          path: '/',
          element: (
            <ShipmentModal
              open
              title="Kargo Bilgisi"
              okText="Kaydet"
              initial={{ tracking_number: 'YK-123456789', carrier: 'Yurtiçi Kargo' }}
              onSubmit={vi.fn()}
              onClose={vi.fn()}
            />
          ),
        },
      ],
      '/',
    );

    expect(await screen.findByLabelText('Kargo Firması (isteğe bağlı)')).toHaveValue('Yurtiçi Kargo');
  });

  it('keeps the dialog open and shows the server error under the field', async () => {
    vi.spyOn(api, 'post').mockRejectedValue(
      new ApiError(422, 'VALIDATION_ERROR', 'Girilen bilgileri kontrol edin.', [
        { field: 'tracking_number', message: 'Sunucu bu numarayı kabul etmedi.' },
      ]),
    );
    const onDone = renderShip();
    const dialog = await openShipDialog();

    fireEvent.change(within(dialog).getByLabelText('Takip Numarası'), { target: { value: 'YK-123456789' } });
    submit(dialog);

    expect(await within(dialog).findByText('Sunucu bu numarayı kabul etmedi.')).toBeInTheDocument();
    expect(onDone).not.toHaveBeenCalled();
  });

  it('shows other server errors as a message', async () => {
    vi.spyOn(api, 'post').mockRejectedValue(
      new ApiError(409, 'INVALID_TRANSITION', 'Sipariş bu durumdayken bu işlem yapılamaz.'),
    );
    renderShip();
    const dialog = await openShipDialog();

    fireEvent.change(within(dialog).getByLabelText('Takip Numarası'), { target: { value: 'YK-123456789' } });
    submit(dialog);

    expect(await screen.findByText('Sipariş bu durumdayken bu işlem yapılamaz.')).toBeInTheDocument();
  });
});

describe('ShipmentInfo', () => {
  it('shows the carrier, tracking number and delivery range', () => {
    renderRoutes(
      [
        {
          path: '/',
          element: (
            <ShipmentInfo
              shipment={{
                tracking_number: 'YK-123456789',
                carrier: 'Yurtiçi Kargo',
                estimated_delivery: { earliest: '2026-11-25', latest: '2026-11-27' },
              }}
            />
          ),
        },
      ],
      '/',
    );

    expect(screen.getByText('Yurtiçi Kargo')).toBeInTheDocument();
    expect(screen.getByText('YK-123456789')).toBeInTheDocument();
    expect(screen.getByText('25.11.2026 – 27.11.2026')).toBeInTheDocument();
  });

  it('explains a missing tracking number and hides the estimate when there is none', () => {
    renderRoutes(
      [
        {
          path: '/',
          element: <ShipmentInfo shipment={{ tracking_number: null, carrier: null, estimated_delivery: null }} />,
        },
      ],
      '/',
    );

    expect(screen.getByText('Takip numarası girilmemiş')).toBeInTheDocument();
    expect(screen.queryByText('Tahmini Teslim')).not.toBeInTheDocument();
  });

  it('formats the delivery range', () => {
    expect(formatDeliveryRange({ earliest: '2026-11-30', latest: '2026-12-02' })).toBe('30.11.2026 – 02.12.2026');
  });
});
