import { render, screen } from '@testing-library/react';
import { orderStatusLabels } from '@/utils/labels';
import { OrderTimeline } from './OrderTimeline';

const entries = [
  {
    status: 'pending' as const,
    at: '2026-11-28T10:00:00Z',
    actor: 'Test Personel',
  },
];

describe('OrderTimeline', () => {
  it('shows all stages of an active order', () => {
    render(<OrderTimeline status="pending" entries={entries} />);

    expect(screen.getByText(orderStatusLabels.pending)).toBeInTheDocument();
    expect(screen.getByText(orderStatusLabels.preparing)).toBeInTheDocument();
    expect(screen.getByText(orderStatusLabels.shipped)).toBeInTheDocument();
    expect(screen.getByText(orderStatusLabels.completed)).toBeInTheDocument();
  });

  it('shows cancellation for cancelled orders', () => {
    render(<OrderTimeline status="cancelled" entries={entries} />);

    expect(screen.getByText('İptal')).toBeInTheDocument();
    expect(screen.queryByText(orderStatusLabels.shipped)).not.toBeInTheDocument();
  });

  it('shows actor information when enabled', () => {
    render(<OrderTimeline status="pending" entries={entries} showActor />);

    expect(screen.getByText(/Test Personel/)).toBeInTheDocument();
  });

  it('hides actor information by default', () => {
    render(<OrderTimeline status="pending" entries={entries} />);

    expect(screen.queryByText(/Test Personel/)).not.toBeInTheDocument();
  });

  it('marks all stages as finished for completed orders', () => {
    const { container } = render(<OrderTimeline status="completed" entries={entries} />);

    expect(container.querySelectorAll('.ant-steps-item-finish')).toHaveLength(4);
  });
});
