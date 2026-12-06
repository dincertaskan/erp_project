import { render, screen } from '@testing-library/react';
import { MovementQuantity, MovementTypeTag, OrderStatusTag, PurchaseOrderStatusTag, StockStatusTag } from './StatusTag';

describe('status tags', () => {
  it('labels order statuses in Turkish', () => {
    render(<OrderStatusTag status="pending" />);

    expect(screen.getByText('Onay Bekliyor')).toBeInTheDocument();
  });

  it('marks products below the minimum stock as critical', () => {
    render(<StockStatusTag stock={3} threshold={10} />);

    expect(screen.getByText('Kritik')).toBeInTheDocument();
  });

  it('prefixes outgoing movements with a minus sign', () => {
    render(<MovementQuantity type="order_out" quantity={2} />);

    expect(screen.getByText('−2')).toBeInTheDocument();
  });

  it.each([
    ['count_in', '+3', 'Sayım Fazlası'],
    ['count_out', '−3', 'Sayım Eksiği'],
    ['purchase_in', '+3', 'Satın Alma Girişi'],
  ] as const)('signs %s count adjustments by direction', (type, quantity, label) => {
    render(
      <>
        <MovementTypeTag type={type} />
        <MovementQuantity type={type} quantity={3} />
      </>,
    );

    expect(screen.getByText(label)).toBeInTheDocument();
    expect(screen.getByText(quantity)).toBeInTheDocument();
  });

  it.each([
    ['draft', 'Taslak'],
    ['ordered', 'Sipariş Verildi'],
    ['partially_received', 'Kısmen Teslim Alındı'],
    ['received', 'Teslim Alındı'],
    ['cancelled', 'İptal'],
  ] as const)('labels the %s purchase order status', (status, label) => {
    render(<PurchaseOrderStatusTag status={status} />);

    expect(screen.getByText(label)).toBeInTheDocument();
  });
});
