import { render, screen } from '@testing-library/react';
import iconDark from '@/assets/brand/amberp-icon-dark.svg';
import horizontalDark from '@/assets/brand/amberp-yatay-dark.svg';
import horizontal from '@/assets/brand/amberp-yatay.svg';
import { ThemeContext, type ResolvedTheme } from '@/hooks/useTheme';
import { Logo } from './Logo';

function renderWithTheme(ui: React.ReactElement, resolvedTheme: ResolvedTheme) {
  return render(
    <ThemeContext.Provider value={{ mode: resolvedTheme, resolvedTheme, setMode: () => {} }}>
      {ui}
    </ThemeContext.Provider>,
  );
}

describe('Logo', () => {
  it('has the accessible name Amberp', () => {
    renderWithTheme(<Logo />, 'light');

    expect(screen.getByRole('img', { name: 'Amberp' })).toBeInTheDocument();
  });

  it('uses the light-background horizontal logo in the light theme', () => {
    renderWithTheme(<Logo />, 'light');

    expect(screen.getByRole('img', { name: 'Amberp' })).toHaveAttribute('src', horizontal);
  });

  it('uses the dark-background logo in the dark theme', () => {
    expect(horizontalDark).not.toBe(horizontal);
    renderWithTheme(<Logo />, 'dark');

    expect(screen.getByRole('img', { name: 'Amberp' })).toHaveAttribute('src', horizontalDark);
  });

  it('shows only the icon and lets tone override the theme', () => {
    renderWithTheme(<Logo layout="icon" tone="dark" />, 'light');

    expect(screen.getByRole('img', { name: 'Amberp' })).toHaveAttribute('src', iconDark);
  });

  it('is smaller when compact', () => {
    renderWithTheme(<Logo compact />, 'light');

    expect(screen.getByRole('img', { name: 'Amberp' })).toHaveAttribute('height', '32');
  });
});
