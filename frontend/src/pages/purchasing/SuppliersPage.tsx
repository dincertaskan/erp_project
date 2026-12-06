import { PlusOutlined } from '@ant-design/icons';
import {
  ModalForm,
  PageContainer,
  ProFormSwitch,
  ProFormText,
  ProFormTextArea,
  ProTable,
  type ActionType,
  type ProColumns,
} from '@ant-design/pro-components';
import { useQueryClient } from '@tanstack/react-query';
import { Button, Col, Row } from 'antd';
import type { FormInstance } from 'antd';
import { useRef, useState } from 'react';
import { api } from '@/api/client';
import type { Supplier } from '@/api/purchasing';
import { queryKeys } from '@/api/queryKeys';
import type { Page } from '@/api/types';
import { useAuth } from '@/auth/useAuth';
import { ActionLink } from '@/components/ActionLink';
import { ActiveTag } from '@/components/StatusTag';
import { StatusToggle } from '@/components/StatusToggle';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatNumber } from '@/utils/format';
import { tablePagination } from '@/utils/table';

interface SupplierForm {
  name: string;
  contact_name?: string;
  phone?: string;
  email?: string;
  address?: string;
  note?: string;
  is_active: boolean;
}

interface SupplierFilters {
  keyword?: string;
  is_active?: 'true' | 'false';
  current?: number;
  pageSize?: number;
}

const toPayload = (values: SupplierForm) => ({
  name: values.name,
  contact_name: values.contact_name || null,
  phone: values.phone || null,
  email: values.email || null,
  address: values.address || null,
  note: values.note || null,
  is_active: values.is_active,
});

/** Tedarikçiler (PBI-48): yönetici ekler ve düzenler, depo personeli görüntüler. Tedarikçiler silinmez, pasife alınır. */
export function SuppliersPage() {
  usePageTitle('Tedarikçiler');
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const queryClient = useQueryClient();
  const actionRef = useRef<ActionType>(null);
  const formRef = useRef<FormInstance<SupplierForm>>(null);
  const [editing, setEditing] = useState<Supplier | null>(null);
  const [modalOpen, setModalOpen] = useState(false);

  const refresh = () => {
    actionRef.current?.reload();
    void queryClient.invalidateQueries({ queryKey: queryKeys.suppliers.all });
  };

  const openModal = (supplier: Supplier | null) => {
    setEditing(supplier);
    setModalOpen(true);
  };

  const save = useApiMutation({
    mutationFn: (values: SupplierForm) =>
      editing ? api.put(`/suppliers/${editing.id}`, toPayload(values)) : api.post('/suppliers', toPayload(values)),
    successMessage: 'Tedarikçi kaydedildi.',
    onSuccess: refresh,
    form: formRef,
  });

  const statusChange = useApiMutation({
    mutationFn: ({ supplier, isActive }: { supplier: Supplier; isActive: boolean }) =>
      api.patch(`/suppliers/${supplier.id}/status`, { is_active: isActive }),
    successMessage: (_, { isActive }) => (isActive ? 'Tedarikçi aktifleştirildi.' : 'Tedarikçi pasife alındı.'),
    onSuccess: refresh,
  });

  const columns: ProColumns<Supplier>[] = [
    { title: 'Tedarikçi', dataIndex: 'name', width: 200 },
    { title: 'Yetkili', dataIndex: 'contact_name', width: 160, render: (_, row) => row.contact_name ?? '–' },
    { title: 'Telefon', dataIndex: 'phone', width: 140, render: (_, row) => row.phone ?? '–' },
    { title: 'E-posta', dataIndex: 'email', width: 200, ellipsis: true, render: (_, row) => row.email ?? '–' },
    {
      title: 'Ürün',
      dataIndex: 'product_count',
      align: 'right',
      width: 80,
      tooltip: 'Varsayılan tedarikçisi bu olan aktif ürünler',
      render: (_, row) => <span className="tabular-nums">{formatNumber(row.product_count)}</span>,
    },
    { title: 'Durum', dataIndex: 'is_active', width: 90, render: (_, row) => <ActiveTag active={row.is_active} /> },
    ...(isAdmin
      ? [
          {
            title: 'İşlemler',
            valueType: 'option' as const,
            width: 160,
            render: (_: unknown, row: Supplier) => [
              <ActionLink key="edit" onClick={() => openModal(row)}>
                Düzenle
              </ActionLink>,
              <StatusToggle
                key="status"
                variant="link"
                isActive={row.is_active}
                title="Tedarikçi pasife alınsın mı?"
                description="Pasif tedarikçiye yeni satın alma siparişi verilemez."
                onChange={async (isActive) => {
                  await statusChange.run({ supplier: row, isActive });
                }}
              />,
            ],
          },
        ]
      : []),
  ];

  return (
    <PageContainer title="Tedarikçiler">
      <ProTable<Supplier, SupplierFilters>
        rowKey="id"
        actionRef={actionRef}
        columns={columns}
        search={false}
        scroll={{ x: 1000 }}
        pagination={tablePagination}
        options={{ search: { placeholder: 'Tedarikçi ara', allowClear: true }, density: false, setting: false }}
        locale={{ emptyText: 'Henüz tedarikçi yok.' }}
        request={async (params) => {
          const { data } = await api.get<Page<Supplier>>('/suppliers', {
            params: { page: params.current, page_size: params.pageSize, search: params.keyword || undefined },
          });
          return { data: data.items, total: data.total, success: true };
        }}
        toolBarRender={() =>
          isAdmin
            ? [
                <Button key="new" type="primary" icon={<PlusOutlined />} onClick={() => openModal(null)}>
                  Yeni Tedarikçi
                </Button>,
              ]
            : []
        }
      />

      <ModalForm<SupplierForm>
        title={editing ? 'Tedarikçiyi Düzenle' : 'Yeni Tedarikçi'}
        open={modalOpen}
        formRef={formRef}
        width={640}
        modalProps={{ destroyOnHidden: true, onCancel: () => setModalOpen(false) }}
        submitter={{ searchConfig: { submitText: 'Kaydet', resetText: 'Vazgeç' } }}
        initialValues={
          editing
            ? {
                name: editing.name,
                contact_name: editing.contact_name ?? '',
                phone: editing.phone ?? '',
                email: editing.email ?? '',
                address: editing.address ?? '',
                note: editing.note ?? '',
                is_active: editing.is_active,
              }
            : { name: '', is_active: true }
        }
        onOpenChange={setModalOpen}
        onFinish={save.run}
      >
        <Row gutter={16}>
          <Col xs={24} md={12}>
            <ProFormText
              name="name"
              label="Tedarikçi Adı"
              rules={[
                { required: true, whitespace: true, message: 'Tedarikçi adı zorunludur.' },
                { min: 2, message: 'Tedarikçi adı en az 2 karakter olmalıdır.' },
                { max: 150, message: 'Tedarikçi adı en fazla 150 karakter olabilir.' },
              ]}
            />
          </Col>
          <Col xs={24} md={12}>
            <ProFormText name="contact_name" label="Yetkili Kişi" rules={[{ max: 100 }]} />
          </Col>
          <Col xs={24} md={12}>
            <ProFormText name="phone" label="Telefon" rules={[{ max: 30 }]} />
          </Col>
          <Col xs={24} md={12}>
            <ProFormText
              name="email"
              label="E-posta"
              rules={[{ type: 'email', message: 'Geçerli bir e-posta adresi girin.' }]}
            />
          </Col>
          <Col span={24}>
            <ProFormTextArea name="address" label="Adres" fieldProps={{ rows: 2, maxLength: 1000 }} />
          </Col>
          <Col span={24}>
            <ProFormTextArea name="note" label="Not" fieldProps={{ rows: 2, maxLength: 2000 }} />
          </Col>
          <Col span={24}>
            <ProFormSwitch name="is_active" label="Aktif" />
          </Col>
        </Row>
      </ModalForm>
    </PageContainer>
  );
}
