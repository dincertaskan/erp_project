import { createContext, useContext } from 'react';

export type ThemeMode = 'light' | 'dark' | 'system';

export type ResolvedTheme = 'light' | 'dark';

export const ThemeContext = createContext<{
  mode: ThemeMode;
  resolvedTheme: ResolvedTheme;
  setMode: (mode: ThemeMode) => void;
}>({
  mode: 'system',
  resolvedTheme: 'light',
  setMode: () => {},
});

export function useTheme() {
  return useContext(ThemeContext);
}
