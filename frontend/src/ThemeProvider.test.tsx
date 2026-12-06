import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { ThemeProvider } from './ThemeProvider';
import { useTheme } from '@/hooks/useTheme';
function TestComponent() {
  const { mode, resolvedTheme, setMode } = useTheme();

  return (
    <>
      <span data-testid="mode">{mode}</span>
      <span data-testid="theme">{resolvedTheme}</span>
      <button onClick={() => setMode('light')}>Açık</button>
      <button onClick={() => setMode('dark')}>Koyu</button>
      <button onClick={() => setMode('system')}>Sistem</button>
    </>
  );
}

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  cleanup();
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});

describe('ThemeProvider', () => {
  it('defaults to system mode', () => {
    render(
      <ThemeProvider>
        <TestComponent />
      </ThemeProvider>,
    );

    expect(screen.getByTestId('mode')).toHaveTextContent('system');
  });

  it('switches to dark mode and saves the preference', () => {
    render(
      <ThemeProvider>
        <TestComponent />
      </ThemeProvider>,
    );

    fireEvent.click(screen.getByText('Koyu'));

    expect(screen.getByTestId('theme')).toHaveTextContent('dark');
    expect(localStorage.getItem('erp-theme')).toBe('dark');
    expect(document.documentElement.dataset.theme).toBe('dark');
  });

  it('restores the saved theme', () => {
    localStorage.setItem('erp-theme', 'dark');

    render(
      <ThemeProvider>
        <TestComponent />
      </ThemeProvider>,
    );

    expect(screen.getByTestId('theme')).toHaveTextContent('dark');
  });

  it('switches back to light mode', () => {
    localStorage.setItem('erp-theme', 'dark');

    render(
      <ThemeProvider>
        <TestComponent />
      </ThemeProvider>,
    );

    fireEvent.click(screen.getByText('Açık'));

    expect(screen.getByTestId('theme')).toHaveTextContent('light');
    expect(localStorage.getItem('erp-theme')).toBe('light');
  });
});
it('follows system theme changes', () => {
  const originalMatchMedia = window.matchMedia;
  let listener: ((event: MediaQueryListEvent) => void) | undefined;
  window.matchMedia = vi.fn().mockImplementation(() => ({
    matches: false,
    media: '(prefers-color-scheme: dark)',
    addEventListener: (_: string, callback: (event: MediaQueryListEvent) => void) => {
      listener = callback;
    },
    removeEventListener: vi.fn(),
  }));

  try {
    render(
      <ThemeProvider>
        <TestComponent />
      </ThemeProvider>,
    );

    expect(screen.getByTestId('theme')).toHaveTextContent('light');

    act(() => {
      listener?.({ matches: true } as MediaQueryListEvent);
    });

    expect(screen.getByTestId('theme')).toHaveTextContent('dark');
    expect(document.documentElement.dataset.theme).toBe('dark');
    expect(localStorage.getItem('erp-theme')).toBe('system');
  } finally {
    cleanup();
    window.matchMedia = originalMatchMedia;
  }
});

it('still works when storage is blocked', () => {
  const getItem = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
    throw new DOMException('blocked', 'SecurityError');
  });
  const setItem = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
    throw new DOMException('blocked', 'SecurityError');
  });

  render(
    <ThemeProvider>
      <TestComponent />
    </ThemeProvider>,
  );
  fireEvent.click(screen.getByText('Koyu'));

  expect(screen.getByTestId('theme')).toHaveTextContent('dark');
  getItem.mockRestore();
  setItem.mockRestore();
});
