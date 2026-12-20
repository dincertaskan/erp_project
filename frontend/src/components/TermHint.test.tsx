import { fireEvent, render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import { getStockStatus, termHints } from '@/utils/labels';
import { TermTitle } from './TermHint';

describe('TermTitle', () => {
  it('shows the title with a focusable hint icon that explains the term', async () => {
    render(<TermTitle title="SKU" hint={termHints.sku} />);

    expect(screen.getByText('SKU')).toBeInTheDocument();
    const icon = screen.getByRole('img', { name: termHints.sku });
    expect(icon).toHaveAttribute('tabindex', '0');
    fireEvent.focus(icon);
    expect(await screen.findByRole('tooltip')).toHaveTextContent('SKU: ürün kodu');
  });

  it('does not pass icon clicks to the column header (sorting)', () => {
    const onHeaderClick = vi.fn();
    render(
      <div onClick={onHeaderClick}>
        <TermTitle title="Kritik eşik" hint={termHints.criticalThreshold} />
      </div>,
    );

    fireEvent.click(screen.getByRole('img', { name: termHints.criticalThreshold }));
    expect(onHeaderClick).not.toHaveBeenCalled();
    fireEvent.click(screen.getByText('Kritik eşik'));
    expect(onHeaderClick).toHaveBeenCalledTimes(1);
  });
});

describe('termHints', () => {
  it('describes the critical threshold the way stock status is computed', () => {
    // "altına inen": eşiğe eşit stok yeterlidir, eşiğin altı kritiktir, 0 stokta yoktur.
    expect(termHints.criticalThreshold).toMatch(
      /^Kritik eşik: stoğu bu miktarın altına inen ürün kritik stokta sayılır/,
    );
    expect(termHints.criticalThreshold).toContain('stoğu 0 olan ürün tükenmiş sayılır');
    expect(termHints.criticalThreshold).toContain('Ürün kartında girilir');
    expect(getStockStatus(10, 10)).toBe('sufficient');
    expect(getStockStatus(9, 10)).toBe('critical');
    expect(getStockStatus(0, 10)).toBe('out_of_stock');
    expect(termHints.shortage).toContain('kritik eşik − mevcut stok');
  });
});
