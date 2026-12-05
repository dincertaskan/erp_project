import { PlusOutlined } from '@ant-design/icons';
import { PageContainer, ProTable, type ProColumns } from '@ant-design/pro-components';
import { useQueryClient } from '@tanstack/react-query';
import { Button, Space, Typography } from 'antd';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '@/api/client';
import type { PurchaseOrderListItem } from '@/api/purchasing';
import { queryKeys } from '@/api/queryKeys';
import type { Page } from '@/api/types';
import { useAuth } from '@/auth/useAuth';
import { PurchaseOrderStatusTag } from '@/components/StatusTag';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatCurrency, formatDate, formatNumber } from '@/utils/format';
import { purchaseOrderStatusLabels, type PurchaseOrderStatus } from '@/utils/labels';
import { tablePagination } from '@/utils/table';
import { PurchaseOrderFormModal } from './PurchaseOrderFormModal';

interface OrderFilters {
  code?: string;
  status?: PurchaseOrderStatus;
  late?: 'true';
  current?: number;
  pageSize?: number;
}

/** Beklenen tarih: gecikmişse kırmızı ve "Gecikti" notuyla */
export function ExpectedDate({ order }: { order: Pick<PurchaseOrderListItem, 'expected_date' | 'is_late'> }) {
  if (!order.expected_date) return <Typography.Text type="secondary">Gönderilince hesaplanır</Typography.Text>;
  if (!order.is_late) return <>{formatDate(order.expected_date)}</>;
  return (
    <Typography.Text type="danger" strong>
      {formatDate(order.expected_date)} · Gecikti
    </Typography.Text>
  );
}

/** Satın Alma Siparişleri (PBI-48): taslaklar, verilen siparişler ve teslim alınanlar. */
export function PurchaseOrdersPage() {
  usePageTitle('Satın Alma Siparişleri');
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const [creating, setCreating] = useState(false);

  const columns: ProColumns<PurchaseOrderListItem>[] = [
    {
      title: 'Sipariş Kodu',
      dataIndex: 'code',
      width: 170,
      render: (_, row) => <Link to={`/purchase-orders/${row.id}`}>{row.code}</Link>,
    },
    {
      title: 'Durum',
      dataIndex: 'status',
      valueType: 'select',
      width: 170,
      valueEnum: Object.fromEntries(
        Object.entries(purchaseOrderStatusLabels).map(([key, label]) => [key, { text: label }]),
      ),
      render: (_, row) => <PurchaseOrderStatusTag status={row.status} />,
    },
    { title: 'Tedarikçi', dataIndex: ['supplier', 'name'], search: false, width: 200 },
    {
      title: 'Ürün',
      dataIndex: 'line_count',
      search: false,
      align: 'right',
      width: 70,
      render: (_, row) => formatNumber(row.line_count),
    },
    {
      title: 'Tutar',
      dataIndex: 'total_cost',
      search: false,
      align: 'right',
      width: 130,
      render: (_, row) => <span className="tabular-nums">{formatCurrency(row.total_cost)}</span>,
    },
    {
      title: 'Sipariş Tarihi',
      dataIndex: 'order_date',
      search: false,
      width: 120,
      render: (_, row) => formatDate(row.order_date),
    },
    {
      title: 'Beklenen Teslim',
      dataIndex: 'expected_date',
      search: false,
      width: 190,
      render: (_, row) => <ExpectedDate order={row} />,
    },
    {
      title: 'Geciken',
      dataIndex: 'late',
      hideInTable: true,
      valueType: 'select',
      valueEnum: { true: { text: 'Yalnızca gecikenler' } },
    },
  ];

  return (
    <PageContainer
      title="Satın Alma Siparişleri"
      extra={
        isAdmin ? (
          <Space>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreating(true)}>
              Yeni Satın Alma
            </Button>
          </Space>
        ) : null
      }
    >
      <ProTable<PurchaseOrderListItem, OrderFilters>
        rowKey="id"
        columns={columns}
        scroll={{ x: 1000 }}
        options={{ reload: true, density: false, setting: false }}
        search={{ labelWidth: 'auto', searchText: 'Filtrele', resetText: 'Temizle' }}
        pagination={tablePagination}
        locale={{ emptyText: 'Henüz satın alma siparişi yok.' }}
        request={async (params) => {
          const { data } = await api.get<Page<PurchaseOrderListItem>>('/purchase-orders', {
            params: {
              page: params.current,
              page_size: params.pageSize,
              status: params.status,
              search: params.code || undefined,
              late: params.late === 'true' ? true : undefined,
            },
          });
          return { data: data.items, total: data.total, success: true };
        }}
      />

      <PurchaseOrderFormModal
        open={creating}
        order={null}
        onClose={() => setCreating(false)}
        onSaved={(order) => {
          setCreating(false);
          void queryClient.invalidateQueries({ queryKey: queryKeys.purchaseOrders.all });
          navigate(`/purchase-orders/${order.id}`);
        }}
      />
    </PageContainer>
  );
}
