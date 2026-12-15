import {
  ModalForm,
  PageContainer,
  ProFormRadio,
  ProTable,
  type ActionType,
  type ProColumns,
} from '@ant-design/pro-components';
import { Alert, Tooltip } from 'antd';
import { useRef, useState } from 'react';
import { api } from '@/api/client';
import type { Page, User } from '@/api/types';
import { useAuth } from '@/auth/useAuth';
import { ActiveTag, RoleTag } from '@/components/StatusTag';
import { formatDate, formatDateTime } from '@/utils/format';
import { roleLabels, type UserRole } from '@/utils/labels';
import { tablePaginationOf } from '@/utils/table';
import { RowActionButton, RowActions } from '@/components/RowActions';
import { statusActionItem } from '@/components/statusActionItem';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';

interface UserFilters {
  keyword?: string;
  role?: UserRole;
  is_active?: 'true' | 'false';
  current?: number;
  pageSize?: number;
}

const SELF_HINT = 'Kendi hesabınızda bu işlem yapılamaz.';

/** E-26 Kullanıcılar (yalnızca yönetici). Personel hesapları kayıt + rol atama ile oluşur (karar 10). */
export function UsersPage() {
  usePageTitle('Kullanıcılar');
  const { user: me } = useAuth();
  const actionRef = useRef<ActionType>(null);
  const [roleTarget, setRoleTarget] = useState<User | null>(null);

  const statusChange = useApiMutation({
    mutationFn: ({ user, isActive }: { user: User; isActive: boolean }) =>
      api.patch(`/users/${user.id}/status`, { is_active: isActive }),
    successMessage: (_, { isActive }) =>
      isActive ? 'Hesap aktifleştirildi.' : 'Hesap pasife alındı; kullanıcı giriş yapamaz.',
    onSuccess: () => actionRef.current?.reload(),
  });
  const setStatus = (user: User, isActive: boolean) => statusChange.run({ user, isActive });

  const roleChange = useApiMutation({
    mutationFn: ({ user, role }: { user: User; role: UserRole }) => api.patch(`/users/${user.id}/role`, { role }),
    successMessage: 'Rol güncellendi.',
    onSuccess: () => {
      setRoleTarget(null);
      actionRef.current?.reload();
    },
  });

  const columns: ProColumns<User>[] = [
    { title: 'Arama', dataIndex: 'keyword', hideInTable: true, fieldProps: { placeholder: 'Ad veya e-posta' } },
    { title: 'Ad Soyad', dataIndex: 'full_name', search: false },
    { title: 'E-posta', dataIndex: 'email', search: false, width: 240, ellipsis: true },
    {
      title: 'Rol',
      dataIndex: 'role',
      valueType: 'select',
      fieldProps: { placeholder: 'Tümü' },
      valueEnum: Object.fromEntries(Object.entries(roleLabels).map(([key, label]) => [key, { text: label }])),
      render: (_, row) => <RoleTag role={row.role} />,
    },
    {
      title: 'Durum',
      dataIndex: 'is_active',
      valueType: 'select',
      fieldProps: { placeholder: 'Tümü' },
      valueEnum: { true: { text: 'Aktif' }, false: { text: 'Pasif' } },
      render: (_, row) => <ActiveTag active={row.is_active} />,
    },
    {
      title: 'Kayıt Tarihi',
      dataIndex: 'created_at',
      search: false,
      render: (_, row) => formatDate(row.created_at),
    },
    {
      title: 'Son Giriş',
      dataIndex: 'last_login_at',
      search: false,
      render: (_, row) => formatDateTime(row.last_login_at),
    },
    {
      title: 'İşlemler',
      className: 'table-actions',
      valueType: 'option',
      render: (_, row) =>
        row.id === me?.id ? (
          // Kendi hesabında rol ve durum değiştirilemez; ipucu düğmenin üzerinde gösterilir
          <RowActions
            primary={
              <Tooltip title={SELF_HINT}>
                <RowActionButton disabled>Rol Ata</RowActionButton>
              </Tooltip>
            }
            items={[
              {
                key: 'status',
                label: <Tooltip title={SELF_HINT}>Pasife Al</Tooltip>,
                disabled: true,
              },
            ]}
          />
        ) : (
          <RowActions
            primary={<RowActionButton onClick={() => setRoleTarget(row)}>Rol Ata</RowActionButton>}
            items={[
              statusActionItem({
                isActive: row.is_active,
                title: 'Hesap pasife alınsın mı?',
                description: 'Kullanıcı giriş yapamaz.',
                onChange: (active) => setStatus(row, active),
              }),
            ]}
          />
        ),
    },
  ];

  return (
    <PageContainer title="Kullanıcılar">
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="Yeni personel önce kayıt formundan hesap açar; ardından buradan Yönetici ya da Depo Personeli rolü atanır."
      />
      <ProTable<User, UserFilters>
        rowKey="id"
        actionRef={actionRef}
        columns={columns}
        search={{ labelWidth: 'auto', searchText: 'Ara', resetText: 'Temizle' }}
        options={{ reload: true, density: false, setting: false }}
        pagination={tablePaginationOf('kullanıcı')}
        locale={{ emptyText: 'Kullanıcı bulunamadı.' }}
        request={async (params) => {
          const { data } = await api.get<Page<User>>('/users', {
            params: {
              page: params.current,
              page_size: params.pageSize,
              search: params.keyword || undefined,
              role: params.role,
              is_active: params.is_active,
            },
          });
          return { data: data.items, total: data.total, success: true };
        }}
      />

      <ModalForm<{ role: UserRole }>
        title={roleTarget ? `Rol Ata · ${roleTarget.full_name}` : 'Rol Ata'}
        open={roleTarget !== null}
        width={440}
        modalProps={{ destroyOnHidden: true, onCancel: () => setRoleTarget(null) }}
        submitter={{ searchConfig: { submitText: 'Kaydet', resetText: 'Vazgeç' } }}
        initialValues={{ role: roleTarget?.role }}
        onFinish={async ({ role }) => (roleTarget ? roleChange.run({ user: roleTarget, role }) : false)}
      >
        <ProFormRadio.Group
          name="role"
          label="Rol"
          rules={[{ required: true, message: 'Rol seçin.' }]}
          fieldProps={{ style: { display: 'flex', flexDirection: 'column', gap: 8 } }}
          options={Object.entries(roleLabels).map(([value, label]) => ({ value, label }))}
        />
        <Alert type="info" showIcon message="Müşteri rolüne alınan kullanıcı için müşteri kaydı oluşturulur." />
      </ModalForm>
    </PageContainer>
  );
}
