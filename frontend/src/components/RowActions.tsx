import { MoreOutlined } from '@ant-design/icons';
import { App, Button, Dropdown, Tooltip, type ButtonProps, type MenuProps } from 'antd';
import { forwardRef, type CSSProperties, type MouseEvent, type ReactNode } from 'react';
import { useHref, useNavigate } from 'react-router-dom';

export interface RowActionItem {
  key: string;
  label: ReactNode;
  onClick?: () => unknown;
  /** Verilirse öğe bu adrese gider */
  to?: string;
  danger?: boolean;
  disabled?: boolean;
  /** Verilirse işlem onay penceresinden sonra çalışır */
  confirm?: { title: ReactNode; description?: ReactNode; okText: string };
}

interface RowActionsProps {
  primary?: ReactNode;
  items: RowActionItem[];
}

/** Tablo satırı işlemleri: asıl işlem görünür, diğerleri "⋯" menüsünde; satır hiçbir zaman alta kaymaz. */
export function RowActions({ primary, items }: RowActionsProps) {
  const { modal } = App.useApp();
  const navigate = useNavigate();

  const run = (item: RowActionItem) => {
    if (item.to) {
      navigate(item.to);
      return;
    }
    if (!item.confirm) {
      void item.onClick?.();
      return;
    }
    modal.confirm({
      title: item.confirm.title,
      content: item.confirm.description,
      okText: item.confirm.okText,
      cancelText: 'Vazgeç',
      okButtonProps: item.danger ? { danger: true } : undefined,
      onOk: async () => {
        await item.onClick?.();
      },
    });
  };

  const menuItems: MenuProps['items'] = items.map((item) => ({
    key: item.key,
    label: item.label,
    danger: item.danger,
    disabled: item.disabled,
  }));

  return (
    <div className="row-actions" style={rowStyle}>
      {primary}
      {items.length > 0 ? (
        // "⋯" sağa yaslanır; ana işlem genişliği farklı olsa da satırlarda aynı hizada durur
        <span style={{ marginLeft: 'auto' }}>
          <Dropdown
            trigger={['click']}
            placement="bottomRight"
            menu={{
              items: menuItems,
              onClick: ({ key, domEvent }) => {
                domEvent.stopPropagation();
                const item = items.find((candidate) => candidate.key === key);
                if (item) run(item);
              },
            }}
          >
            <Tooltip title="Diğer işlemler">
              <Button type="text" size="small" icon={<MoreOutlined />} aria-label="Diğer işlemler" />
            </Tooltip>
          </Dropdown>
        </span>
      ) : null}
    </div>
  );
}

const rowStyle: CSSProperties = {
  display: 'flex',
  flexWrap: 'nowrap',
  alignItems: 'center',
  gap: 4,
  width: '100%',
  whiteSpace: 'nowrap',
};

type RowActionButtonProps = Omit<ButtonProps, 'href'> & { to?: string };

/** Satırdaki asıl işlem düğmesi: her tabloda aynı görünüm. `to` verilirse bağlantı olarak çalışır. */
export const RowActionButton = forwardRef<HTMLButtonElement | HTMLAnchorElement, RowActionButtonProps>(
  function RowActionButton({ to, ...props }, ref) {
    if (to) return <RowActionLink ref={ref} to={to} {...props} />;
    return (
      <Button ref={ref as never} size="small" color="primary" variant="filled" className="row-action-btn" {...props} />
    );
  },
);

const RowActionLink = forwardRef<HTMLButtonElement | HTMLAnchorElement, RowActionButtonProps & { to: string }>(
  function RowActionLink({ to, onClick, ...props }, ref) {
    const navigate = useNavigate();
    const href = useHref(to);
    return (
      <Button
        ref={ref as never}
        size="small"
        color="primary"
        variant="filled"
        className="row-action-btn"
        {...props}
        href={href}
        onClick={(event: MouseEvent<HTMLElement>) => {
          onClick?.(event);
          // Yeni sekmede açma gibi değiştirici tuşlu tıklamalar tarayıcıya bırakılır
          if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey) return;
          event.preventDefault();
          navigate(to);
        }}
      />
    );
  },
);
