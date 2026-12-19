import { PlusOutlined, PrinterOutlined } from '@ant-design/icons';
import { PageContainer, ProTable, type ActionType, type ProColumns } from '@ant-design/pro-components';
import { Badge, Button, Space, Typography } from 'antd';
import dayjs from 'dayjs';
import { useRef, useState, type Key } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { api } from '@/api/client';
import { MAX_BULK_ORDERS, type OrderListItem, type OrderPage } from '@/api/orders';
import { useAuth } from '@/auth/useAuth';
import { OrderActions } from '@/components/OrderActions';
import { OrderStatusTag, OrderStockTag } from '@/components/StatusTag';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatCurrency, formatDateTime, formatNumber } from '@/utils/format';
import { orderStatusLabels, paymentMethodLabels, type OrderStatus } from '@/utils/labels';
import { tablePaginationOf } from '@/utils/table';

type Tab = OrderStatus | 'all';

const ADMIN_TABS: Tab[] = ['all', 'pending', 'preparing', 'shipped', 'completed', 'cancelled'];
const WAREHOUSE_TABS: Tab[] = ['preparing', 'shipped'];
const PAGE_SIZES = [20, 50, 100];

interface OrderFilters {
  tab?: Tab;
  keyword?: string;
  created_at?: [string, string];
  current?: number;
  pageSize?: number;
}

/**
 * E-19 Sipariş Listesi. Depo personeli yalnızca Hazırlanıyor ve Kargolandı sekmelerini görür.
 * Hazırlanıyor sekmesinde siparişler seçilip toplu toplama listesi açılabilir (PBI-56).
 */
export function OrdersPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const navigate = useNavigate();
  const actionRef = useRef<ActionType>(null);
  const tabs = isAdmin ? ADMIN_TABS : WAREHOUSE_TABS;
  usePageTitle('Siparişler');
  // Sekme ve sayfa adreste tutulur (?status=&page=&size=); detaydan geri dönünce aynı liste açılır.
  // Dashboard'dan ?status=pending ile gelinebilir.
  const [params, setParams] = useSearchParams();
  const requested = params.get('status') as Tab | null;
  const tab: Tab = requested && tabs.includes(requested) ? requested : tabs[0];
  const page = Math.max(1, Math.floor(Number(params.get('page'))) || 1);
  const requestedSize = Number(params.get('size'));
  const pageSize = PAGE_SIZES.includes(requestedSize) ? requestedSize : PAGE_SIZES[0];

  const updateParams = (patch: { status?: Tab; page?: number; size?: number }) =>
    setParams((current) => {
      const next = new URLSearchParams(current);
      const values = { status: tab, page, size: pageSize, ...patch };
      if (values.status === tabs[0]) next.delete('status');
      else next.set('status', values.status);
      if (values.page > 1) next.set('page', String(values.page));
      else next.delete('page');
      if (values.size !== PAGE_SIZES[0]) next.set('size', String(values.size));
      else next.delete('size');
      return next;
    });
  const [counts, setCounts] = useState<OrderPage['counts_by_status']>({});
  // Toplama listesi için seçim yalnızca Hazırlanıyor sekmesinde; sekme değişince temizlenir.
  const selectable = tab === 'preparing';
  const [selection, setSelection] = useState<{ tab: Tab; keys: Key[] }>({ tab, keys: [] });
  const selected = selection.tab === tab ? selection.keys : [];
  const total = Object.values(counts).reduce((sum, n) => sum + (n ?? 0), 0);

  const columns: ProColumns<OrderListItem>[] = [
    {
      title: 'Arama',
      dataIndex: 'keyword',
      hideInTable: true,
      fieldProps: { placeholder: 'Sipariş kodu veya müşteri' },
    },
    {
      title: 'Tarih',
      dataIndex: 'created_at',
      valueType: 'dateRange',
      hideInTable: true,
      fieldProps: { placeholder: ['Başlangıç', 'Bitiş'], 'aria-label': 'Tarih aralığı' },
    },
    {
      title: 'Sipariş Kodu',
      className: 'cell-nowrap',
      dataIndex: 'order_code',
      search: false,
      render: (_, row) => <Link to={`/orders/${row.id}`}>{row.order_code}</Link>,
    },
    {
      title: 'Tarih',
      className: 'cell-nowrap',
      key: 'date',
      search: false,
      render: (_, row) => formatDateTime(row.created_at),
    },
    ...(isAdmin
      ? [
          {
            title: 'Müşteri',
            dataIndex: ['customer', 'full_name'],
            search: false,
            render: (_, row) => <Link to={`/customers/${row.customer.id}`}>{row.customer.full_name}</Link>,
          } satisfies ProColumns<OrderListItem>,
        ]
      : []),
    {
      title: 'Kalem',
      className: 'cell-nowrap',
      dataIndex: 'item_count',
      search: false,
      render: (_, row) => `${formatNumber(row.item_count)} ürün`,
    },
    {
      title: 'Toplam Tutar',
      className: 'cell-nowrap',
      dataIndex: 'total_amount',
      search: false,
      align: 'right',
      render: (_, row) => <span className="tabular-nums">{formatCurrency(row.total_amount)}</span>,
    },
    {
      title: 'Ödeme',
      className: 'cell-nowrap',
      dataIndex: 'payment_method',
      search: false,
      render: (_, row) => paymentMethodLabels[row.payment_method],
    },
    {
      title: 'Durum',
      dataIndex: 'status',
      search: false,
      render: (_, row) => <OrderStatusTag status={row.status} />,
    },
    // Stok durumu yalnızca Onay Bekliyor siparişlerde anlamlıdır; diğer sekmelerde sütun gösterilmez.
    ...(isAdmin && (tab === 'all' || tab === 'pending')
      ? [
          {
            title: 'Stok',
            className: 'cell-nowrap',
            dataIndex: 'stock_sufficient',
            search: false,
            render: (_, row) =>
              row.stock_sufficient === null ? (
                <Typography.Text type="secondary" aria-label="Stok durumu yok">
                  —
                </Typography.Text>
              ) : (
                <OrderStockTag sufficient={row.stock_sufficient} />
              ),
          } satisfies ProColumns<OrderListItem>,
        ]
      : []),
    {
      title: 'İşlemler',
      className: 'table-actions',
      valueType: 'option',
      render: (_, row) => (
        <OrderActions
          order={row}
          size="small"
          detailTo={`/orders/${row.id}`}
          onDone={() => actionRef.current?.reload()}
        />
      ),
    },
  ];

  const tabLabel = (key: Tab) => {
    const count = key === 'all' ? total : (counts[key] ?? 0);
    return (
      <Space size={6}>
        {key === 'all' ? 'Tümü' : orderStatusLabels[key]}
        <Badge
          count={count}
          showZero
          overflowCount={9999}
          color="var(--c-border)"
          style={{ color: 'var(--c-text-secondary)' }}
        />
      </Space>
    );
  };

  return (
    <PageContainer
      title="Siparişler"
      extra={
        isAdmin
          ? [
              <Button key="new" type="primary" icon={<PlusOutlined />} onClick={() => navigate('/orders/new')}>
                Yeni Sipariş
              </Button>,
            ]
          : []
      }
    >
      <ProTable<OrderListItem, OrderFilters>
        rowKey="id"
        actionRef={actionRef}
        columns={columns}
        params={{ tab }}
        rowSelection={
          selectable
            ? {
                selectedRowKeys: selected,
                onChange: (keys) => setSelection({ tab, keys }),
                preserveSelectedRowKeys: true,
                // Olist siparişleri salt okunurdur; yalnızca kargoya verilebilen siparişler seçilir.
                getCheckboxProps: (row) => ({ disabled: !row.allowed_actions.includes('ship') }),
              }
            : false
        }
        tableAlertRender={({ selectedRowKeys }) => `${formatNumber(selectedRowKeys.length)} sipariş seçildi`}
        tableAlertOptionRender={({ selectedRowKeys, onCleanSelected }) => (
          <Space size={12} wrap>
            {selectedRowKeys.length > MAX_BULK_ORDERS && (
              <Typography.Text type="danger">
                En fazla {formatNumber(MAX_BULK_ORDERS)} sipariş seçilebilir.
              </Typography.Text>
            )}
            <Button type="link" size="small" onClick={onCleanSelected}>
              Seçimi Temizle
            </Button>
            <Button
              type="primary"
              size="small"
              icon={<PrinterOutlined />}
              disabled={selectedRowKeys.length > MAX_BULK_ORDERS}
              onClick={() => navigate(`/orders/pick-list?ids=${selectedRowKeys.join(',')}`)}
            >
              Toplama Listesi
            </Button>
          </Space>
        )}
        search={{ labelWidth: 'auto', searchText: 'Ara', resetText: 'Temizle' }}
        options={{ reload: true, density: false, setting: false }}
        pagination={{
          ...tablePaginationOf('sipariş'),
          current: page,
          pageSize,
          onChange: (current, size) => updateParams({ page: size === pageSize ? current : 1, size }),
        }}
        onSubmit={() => updateParams({ page: 1 })}
        onReset={() => updateParams({ page: 1 })}
        locale={{ emptyText: 'Bu durumda sipariş yok.' }}
        toolbar={{
          menu: {
            type: 'tab',
            activeKey: tab,
            items: tabs.map((key) => ({ key, label: tabLabel(key) })),
            onChange: (key) => updateParams({ status: key as Tab, page: 1 }),
          },
        }}
        request={async (params) => {
          const [from, to] = params.created_at ?? [];
          const { data } = await api.get<OrderPage>('/orders', {
            params: {
              page: params.current,
              page_size: params.pageSize,
              status: tab === 'all' ? undefined : tab,
              search: params.keyword || undefined,
              from: from ? dayjs(from).startOf('day').format() : undefined,
              to: to ? dayjs(to).endOf('day').format() : undefined,
            },
          });
          setCounts(data.counts_by_status);
          return { data: data.items, total: data.total, success: true };
        }}
      />
    </PageContainer>
  );
}
