import { ProConfigProvider, trTRIntl } from '@ant-design/pro-components';
import { QueryClientProvider, type QueryClient } from '@tanstack/react-query';
import { App as AntApp, ConfigProvider } from 'antd';
import trTR from 'antd/locale/tr_TR';
import dayjs from 'dayjs';
import 'dayjs/locale/tr';
import type { ReactNode } from 'react';
import { AuthProvider } from '@/auth/AuthProvider';
import { useTheme } from '@/hooks/useTheme';
import { darkTheme, theme } from '@/theme';
import { ThemeProvider } from '@/ThemeProvider';

dayjs.locale('tr');

function ThemedApp({ children }: { children: ReactNode }) {
  const { resolvedTheme } = useTheme();

  return (
    <ConfigProvider locale={trTR} theme={resolvedTheme === 'dark' ? darkTheme : theme}>
      <ProConfigProvider intl={trTRIntl}>
        {/* Bildirimler üst çubuğun altında açılır, sepet rozeti görünür kalır */}
        <AntApp notification={{ top: 84 }}>
          <AuthProvider>{children}</AuthProvider>
        </AntApp>
      </ProConfigProvider>
    </ConfigProvider>
  );
}

export function AppProviders({ children, queryClient }: { children: ReactNode; queryClient: QueryClient }) {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ThemedApp>{children}</ThemedApp>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
