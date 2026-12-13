import { fireEvent, render, screen } from '@testing-library/react';
import { DetailState } from './DetailState';
import { ApiError } from '@/api/client';

const props = {
  notFoundTitle: 'Kayıt bulunamadı',
  backLabel: 'Listeye Dön',
  onBack: vi.fn(),
};

describe('DetailState', () => {
  it('shows an error title', () => {
    render(<DetailState {...props} errorTitle="Kayıt yüklenemedi" error={new Error('Bağlantı hatası')} />);

    expect(screen.getByText('Kayıt yüklenemedi')).toBeInTheDocument();
  });

  it('calls onBack when the back button is clicked', () => {
    const onBack = vi.fn();

    render(<DetailState {...props} onBack={onBack} />);

    fireEvent.click(screen.getByRole('button', { name: 'Listeye Dön' }));

    expect(onBack).toHaveBeenCalledTimes(1);
  });

  it('calls onRetry when retry is clicked', () => {
    const onRetry = vi.fn();

    render(<DetailState {...props} onRetry={onRetry} />);

    fireEvent.click(screen.getByRole('button', { name: 'Tekrar Dene' }));

    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('does not show retry when no retry callback exists', () => {
    render(<DetailState {...props} />);

    expect(screen.queryByRole('button', { name: 'Tekrar Dene' })).not.toBeInTheDocument();
  });
});
describe('DetailState loading states', () => {
  it('shows the full page spinner while loading', () => {
    const { container } = render(<DetailState {...props} isPending />);

    expect(container.querySelector('.ant-spin')).toBeInTheDocument();
    expect(screen.queryByText('Listeye Dön')).not.toBeInTheDocument();
  });

  it('shows a compact spinner while loading', () => {
    const { container } = render(<DetailState {...props} isPending compact />);

    expect(container.querySelector('.ant-spin')).toBeInTheDocument();
  });
});
describe('DetailState API errors', () => {
  it('shows the not found title for a 404 error', () => {
    render(<DetailState {...props} error={new ApiError(404, 'NOT_FOUND', 'Kayıt bulunamadı')} />);

    expect(screen.getByText('Kayıt bulunamadı')).toBeInTheDocument();
  });

  it('hides retry for a 404 error', () => {
    render(<DetailState {...props} error={new ApiError(404, 'NOT_FOUND', 'Kayıt bulunamadı')} onRetry={vi.fn()} />);

    expect(screen.queryByRole('button', { name: 'Tekrar Dene' })).not.toBeInTheDocument();
  });

  it('shows forbidden state for a 403 error', () => {
    const { container } = render(
      <DetailState {...props} error={new ApiError(403, 'FORBIDDEN', 'Yetkisiz erişim')} showForbidden />,
    );

    expect(container.querySelector('.ant-result-403')).toBeInTheDocument();
  });
});
