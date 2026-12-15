import type { ReactNode } from 'react';
import type { RowActionItem } from './RowActions';

interface StatusActionOptions {
  isActive: boolean;
  title: ReactNode;
  description?: ReactNode;
  onChange: (isActive: boolean) => unknown;
}

/** "⋯" menüsü için Pasife Al / Aktifleştir öğesi: pasife alma onay ister, aktifleştirme doğrudan çalışır. */
export function statusActionItem({ isActive, title, description, onChange }: StatusActionOptions): RowActionItem {
  return isActive
    ? {
        key: 'status',
        label: 'Pasife Al',
        danger: true,
        confirm: { title, description, okText: 'Pasife Al' },
        onClick: () => onChange(false),
      }
    : { key: 'status', label: 'Aktifleştir', onClick: () => onChange(true) };
}
