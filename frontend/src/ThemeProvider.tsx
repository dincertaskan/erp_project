import { useEffect, useState, type ReactNode } from 'react';
import { ThemeContext, type ThemeMode } from '@/hooks/useTheme';

const STORAGE_KEY = 'erp-theme';
const MEDIA_QUERY = '(prefers-color-scheme: dark)';

function getSavedMode(): ThemeMode {
  const saved = localStorage.getItem(STORAGE_KEY);
  return saved === 'light' || saved === 'dark' || saved === 'system' ? saved : 'system';
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<ThemeMode>(getSavedMode);

  const [systemDark, setSystemDark] = useState(() => window.matchMedia?.(MEDIA_QUERY).matches ?? false);

  const resolvedTheme = mode === 'system' ? (systemDark ? 'dark' : 'light') : mode;

  useEffect(() => {
    const media = window.matchMedia?.(MEDIA_QUERY);
    if (!media) return;

    const onChange = (event: MediaQueryListEvent) => {
      setSystemDark(event.matches);
    };

    media.addEventListener('change', onChange);
    return () => media.removeEventListener('change', onChange);
  }, []);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, mode);
    document.documentElement.dataset.theme = resolvedTheme;
  }, [mode, resolvedTheme]);

  return <ThemeContext.Provider value={{ mode, resolvedTheme, setMode }}>{children}</ThemeContext.Provider>;
}
