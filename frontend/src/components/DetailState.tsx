import { Button, Result, Space, Spin } from 'antd';
import { ApiError, errorMessage } from '@/api/client';
import { FullPageSpinner } from '@/auth/guards';

interface DetailStateProps {
  isPending?: boolean;
  error?: unknown;
  notFoundTitle: string;
  backLabel: string;
  onBack: () => void;
  errorTitle?: string;
  onRetry?: () => void;
  isFetching?: boolean;
  compact?: boolean;
  showForbidden?: boolean;
}

export function DetailState({
  isPending,
  error,
  notFoundTitle,
  backLabel,
  onBack,
  errorTitle,
  onRetry,
  isFetching,
  compact = false,
  showForbidden = false,
}: DetailStateProps) {
  if (isPending) {
    return compact ? (
      <div style={{ textAlign: 'center', padding: 64 }}>
        <Spin size="large" />
      </div>
    ) : (
      <FullPageSpinner />
    );
  }

  const status = error instanceof ApiError ? error.status : 0;
  const notFound = status === 404;
  const forbidden = showForbidden && status === 403;

  return (
    <Result
      status={notFound ? '404' : forbidden ? '403' : 'error'}
      title={notFound ? notFoundTitle : (errorTitle ?? errorMessage(error))}
      subTitle={!notFound && errorTitle ? errorMessage(error) : undefined}
      extra={
        <Space>
          {!notFound && onRetry && (
            <Button type="primary" onClick={onRetry} loading={isFetching}>
              Tekrar Dene
            </Button>
          )}
          <Button onClick={onBack}>{backLabel}</Button>
        </Space>
      }
    />
  );
}
