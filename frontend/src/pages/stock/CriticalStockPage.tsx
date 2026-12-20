import { PlusOutlined, ShoppingOutlined } from '@ant-design/icons';
import { FieldLabel } from '@/components/FieldLabel';
import { PageContainer, ProTable, type ActionType, type ProColumns } from '@ant-design/pro-components';
import { useQueryClient } from '@tanstack/react-query';
import { Alert, App, Button, Result, Select, Space, Tabs, Typography } from 'antd';
import { useRef, useState, type RefObject } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '@/auth/useAuth';
import { createDrafts, type DraftsResult } from '@/api/purchasing';
import { queryKeys } from '@/api/queryKeys';
import { useApiMutation } from '@/hooks/useApiMutation';
import { useCategories } from '@/api/catalog';
import { api } from '@/api/client';
import { useCriticalCount, useOutOfStockCount } from '@/api/stock';
import type { CriticalProduct, Page } from '@/api/types';
import { CategoryTag } from '@/components/CategoryTag';
import { ProductThumb } from '@/components/ProductThumb';
import { RowActionButton, RowActions } from '@/components/RowActions';
import { StockStatusTag } from '@/components/StatusTag';
import { StockMovementModal, type MovementProduct } from '@/components/StockMovementModal';
import { formatNumber } from '@/utils/format';
import { tablePaginationOf } from '@/utils/table';
import { usePageTitle } from '@/hooks/usePageTitle';
import { TermTitle } from '@/components/TermHint';
import { termHints } from '@/utils/labels';

/**
 * E-18 Kritik Stok. Kritik sekmesi stoğu 0 ile kritik eşik arasındaki (0 < stok < eşik) ürünleri, en kritik olan
 * önce listeler; sayısı menü rozeti ve Genel Bakış kartıyla aynıdır. Tükenenler sekmesi stoğu 0 olan aktif ürünleri
 * ayrıca gösterir ve kritik sayısına eklenmez.
 */
export function CriticalStockPage() {
  usePageTitle('Kritik Stok');
  const criticalRef = useRef<ActionType>(null);
  const outRef = useRef<ActionType>(null);
  const { data: count, isPending } = useCriticalCount();
  const { data: outOfStockCount } = useOutOfStockCount();
  const [searchParams, setSearchParams] = useSearchParams();
  const tab = searchParams.get('sekme') === 'tukenenler' ? 'out' : 'critical';
  const [product, setProduct] = useState<MovementProduct | null>(null);
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { modal } = App.useApp();

  // Önerilen miktar eksik miktardır (kritik eşik − stok): sipariş gelince ürün kritik seviyeden çıkar.
  const drafts = useApiMutation({
    mutationFn: (rows: CriticalProduct[]) =>
      createDrafts(
        rows.map((row) => ({ product_id: row.id, quantity: Math.max(row.shortage, 1) })),
        'Kritik stok sayfasından oluşturuldu.',
      ),
    onSuccess: (result: DraftsResult) => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.purchaseOrders.all });
      const target = result.orders.length === 1 ? `/purchase-orders/${result.orders[0].id}` : '/purchase-orders';
      const created = result.orders.map((order) => `${order.code} (${order.supplier.name})`).join(', ');
      if (result.skipped.length === 0) {
        navigate(target);
        return;
      }
      modal.info({
        title: `${result.orders.length} satın alma taslağı oluşturuldu`,
        content: (
          <>
            <p>{created}</p>
            <p>
              Varsayılan tedarikçisi olmadığı için eklenmeyen ürünler: {result.skipped.map((p) => p.sku).join(', ')}.
              Ürün kartından tedarikçi seçebilirsiniz.
            </p>
          </>
        ),
        okText: 'Taslaklara Git',
        onOk: () => navigate(target),
      });
    },
  });

  const columns: ProColumns<CriticalProduct>[] = [
    {
      title: 'Ürün',
      dataIndex: 'name',
      render: (_, row) => (
        <Space>
          <ProductThumb product={row} size={32} />
          <Link to={`/products/${row.id}`}>{row.name}</Link>
        </Space>
      ),
    },
    { title: <TermTitle title="SKU" hint={termHints.sku} />, className: 'cell-nowrap', dataIndex: 'sku' },
    {
      title: 'Kategori',
      dataIndex: 'category',
      render: (_, row) => <CategoryTag category={row.category} />,
    },
    {
      title: 'Mevcut Stok',
      dataIndex: 'stock',
      align: 'right',
      render: (_, row) => (
        <strong className="tabular-nums" style={{ color: 'var(--c-danger)' }}>
          {formatNumber(row.stock)}
        </strong>
      ),
    },
    {
      // Eksik miktar bu eşiğe göre hesaplanır: dinamik eşik açıksa satış geçmişinden, değilse ürün kartındaki eşik (min_stock).
      title: <TermTitle title="Kritik eşik" hint={termHints.criticalThreshold} />,
      dataIndex: 'critical_threshold',
      align: 'right',
      render: (_, row) => formatNumber(row.critical_threshold),
    },
    {
      title: <TermTitle title="Eksik Miktar" hint={termHints.shortage} />,
      dataIndex: 'shortage',
      align: 'right',
      render: (_, row) => formatNumber(row.shortage),
    },
    {
      title: 'Son 30 Gün Satış',
      dataIndex: 'sold_last_30_days',
      align: 'right',
      render: (_, row) => formatNumber(row.sold_last_30_days),
    },
    {
      title: 'Tedarikçi',
      key: 'supplier',
      render: (_, row) => row.supplier?.name ?? '–',
    },
    {
      title: 'Durum',
      key: 'status',
      render: (_, row) => <StockStatusTag stock={row.stock} threshold={row.critical_threshold} />,
    },
    {
      title: 'İşlemler',
      className: 'table-actions',
      valueType: 'option',
      render: (_, row) => (
        <RowActions
          primary={
            <RowActionButton icon={<PlusOutlined />} onClick={() => setProduct(row)}>
              Giriş
            </RowActionButton>
          }
          items={[]}
        />
      ),
    },
  ];

  const allFine = !isPending && count === 0;
  const tabLabel = (title: string, total: number | undefined) =>
    total === undefined ? title : `${title} (${formatNumber(total)})`;

  return (
    <PageContainer title="Kritik Stok">
      <Typography.Paragraph type="secondary">
        Stoğu kritik eşiğin altına inen ürünler burada listelenir. Stoğu tamamen biten ürünler Tükenenler sekmesindedir.
      </Typography.Paragraph>
      <Tabs
        activeKey={tab}
        onChange={(key) => setSearchParams(key === 'out' ? { sekme: 'tukenenler' } : {}, { replace: true })}
        items={[
          {
            key: 'critical',
            label: tabLabel('Kritik', count),
            children: allFine ? (
              <Result
                status="success"
                title="Kritik stokta ürün yok."
                subTitle="Stoğu tamamen biten ürünler Tükenenler sekmesindedir."
              />
            ) : (
              <Space direction="vertical" size={16} style={{ width: '100%' }}>
                {count ? (
                  <Alert type="error" showIcon message={`${formatNumber(count)} ürün kritik stok seviyesinde.`} />
                ) : null}
                <StockProductTable
                  endpoint="/stock/critical"
                  actionRef={criticalRef}
                  columns={columns}
                  emptyText="Bu kategoride kritik stokta ürün yok."
                  isAdmin={isAdmin}
                  drafts={drafts}
                />
              </Space>
            ),
          },
          {
            key: 'out',
            label: tabLabel('Tükenenler', outOfStockCount),
            children: (
              <StockProductTable
                endpoint="/stock/out-of-stock"
                actionRef={outRef}
                columns={columns}
                emptyText="Stoğu tükenen aktif ürün yok."
                isAdmin={isAdmin}
                drafts={drafts}
              />
            ),
          },
        ]}
      />

      <StockMovementModal
        product={product}
        initialType="in"
        onClose={() => setProduct(null)}
        onSaved={() => {
          criticalRef.current?.reload();
          outRef.current?.reload();
        }}
      />
    </PageContainer>
  );
}

interface StockProductTableProps {
  endpoint: '/stock/critical' | '/stock/out-of-stock';
  actionRef: RefObject<ActionType>;
  columns: ProColumns<CriticalProduct>[];
  emptyText: string;
  isAdmin: boolean;
  drafts: { isPending: boolean; mutate: (rows: CriticalProduct[]) => void };
}

/** Kategori filtresi ve (yöneticide) satın alma taslağı seçimi olan ürün listesi; iki sekme de bunu kullanır. */
function StockProductTable({ endpoint, actionRef, columns, emptyText, isAdmin, drafts }: StockProductTableProps) {
  const { data: categories = [] } = useCategories();
  const [categoryIds, setCategoryIds] = useState<number[]>([]);
  const [selected, setSelected] = useState<CriticalProduct[]>([]);

  return (
    <ProTable<CriticalProduct>
      rowKey="id"
      actionRef={actionRef}
      columns={columns}
      search={false}
      options={{ reload: true, density: false, setting: false }}
      pagination={tablePaginationOf('ürün')}
      params={{ categoryIds }}
      locale={{ emptyText }}
      rowSelection={
        isAdmin
          ? {
              selectedRowKeys: selected.map((row) => row.id),
              onChange: (_, rows) => setSelected(rows),
              preserveSelectedRowKeys: true,
            }
          : false
      }
      tableAlertRender={false}
      toolBarRender={() => [
        ...(isAdmin
          ? [
              <Button
                key="draft"
                icon={<ShoppingOutlined />}
                disabled={selected.length === 0}
                loading={drafts.isPending}
                onClick={() => drafts.mutate(selected)}
              >
                {selected.length > 0 ? `Satın Alma Taslağı Oluştur (${selected.length})` : 'Satın Alma Taslağı Oluştur'}
              </Button>,
            ]
          : []),
        <FieldLabel key="category" label="Kategori">
          <Select
            mode="multiple"
            allowClear
            placeholder="Tümü"
            aria-label="Kategori"
            style={{ minWidth: 220 }}
            maxTagCount="responsive"
            options={categories.map((c) => ({ label: c.name, value: c.id }))}
            onChange={setCategoryIds}
          />
        </FieldLabel>,
      ]}
      request={async (params) => {
        const { data } = await api.get<Page<CriticalProduct>>(endpoint, {
          params: {
            page: params.current,
            page_size: params.pageSize,
            category_id: categoryIds.length ? categoryIds : undefined,
          },
          paramsSerializer: { indexes: null },
        });
        return { data: data.items, total: data.total, success: true };
      }}
    />
  );
}
