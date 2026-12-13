import { Button, Popconfirm } from 'antd';
import type { ReactNode } from 'react';
import { ActionLink } from './ActionLink';

interface StatusToggleProps {
  isActive: boolean;
  title: ReactNode;
  description?: ReactNode;
  onChange: (isActive: boolean) => void | Promise<void>;
  variant?: 'button' | 'link';
}

export function StatusToggle({ isActive, title, description, onChange, variant = 'button' }: StatusToggleProps) {
  const Trigger = variant === 'link' ? ActionLink : Button;

  if (!isActive) {
    return <Trigger onClick={() => onChange(true)}>Aktifleştir</Trigger>;
  }

  return (
    <Popconfirm
      title={title}
      description={description}
      okText="Pasife Al"
      cancelText="Vazgeç"
      okButtonProps={{ danger: true }}
      onConfirm={() => onChange(false)}
    >
      <Trigger danger>Pasife Al</Trigger>
    </Popconfirm>
  );
}
