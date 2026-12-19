import { render, screen } from '@testing-library/react';
import { Select } from 'antd';
import { FieldLabel } from './FieldLabel';

describe('FieldLabel', () => {
  it('shows a visible label while the control keeps the same accessible name', () => {
    render(
      <FieldLabel label="Kategori">
        <Select aria-label="Kategori" placeholder="Tümü" options={[]} />
      </FieldLabel>,
    );

    expect(screen.getByText('Kategori:')).toBeVisible();
    expect(screen.getByRole('combobox', { name: 'Kategori' })).toBeInTheDocument();
  });

  it('puts the label above the control in the stacked layout', () => {
    const { container } = render(
      <FieldLabel label="Asistana sorunuz" layout="stacked">
        <input aria-label="Asistana sorunuz" />
      </FieldLabel>,
    );

    expect(screen.getByText('Asistana sorunuz')).toBeInTheDocument();
    expect(container.firstElementChild).toHaveClass('field-label--stacked');
  });
});
