import { fireEvent, render, screen } from '@testing-library/react';
import { StatusToggle } from './StatusToggle';

const props = {
  title: 'Kayıt pasife alınsın mı?',
  description: 'Pasif kayıt kullanılamaz.',
};

describe('StatusToggle', () => {
  it('shows activate button for inactive records', () => {
    render(<StatusToggle {...props} isActive={false} onChange={vi.fn()} />);

    expect(screen.getByRole('button', { name: 'Aktifleştir' })).toBeInTheDocument();
  });

  it('activates an inactive record', () => {
    const onChange = vi.fn();

    render(<StatusToggle {...props} isActive={false} onChange={onChange} />);

    fireEvent.click(screen.getByRole('button', { name: 'Aktifleştir' }));

    expect(onChange).toHaveBeenCalledWith(true);
  });

  it('requires confirmation before deactivation', async () => {
    const onChange = vi.fn();

    render(<StatusToggle {...props} isActive onChange={onChange} />);

    fireEvent.click(screen.getByRole('button', { name: 'Pasife Al' }));

    expect(await screen.findByText('Kayıt pasife alınsın mı?')).toBeInTheDocument();

    expect(onChange).not.toHaveBeenCalled();
  });

  it('deactivates a record after confirmation', async () => {
    const onChange = vi.fn();

    render(<StatusToggle {...props} isActive onChange={onChange} />);

    fireEvent.click(screen.getByRole('button', { name: 'Pasife Al' }));

    const buttons = await screen.findAllByRole('button', {
      name: 'Pasife Al',
    });

    fireEvent.click(buttons[buttons.length - 1]);

    expect(onChange).toHaveBeenCalledWith(false);
  });

  it('supports link variant', () => {
    render(<StatusToggle {...props} isActive={false} onChange={vi.fn()} variant="link" />);

    expect(screen.getByRole('button', { name: 'Aktifleştir' })).toHaveClass('ant-btn-link');
  });
});
