import { PlusOutlined } from '@ant-design/icons';
import { PageContainer, ProTable, type ActionType, type ProColumns } from '@ant-design/pro-components';
import { useQueryClient } from '@tanstack/react-query';
import { Button, Typography } from 'antd';
import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { toSortParam, useCategories } from '@/api/catalog';
import { api } from '@/api/client';
import { invalidateStock } from '@/api/stock';
import type { Page, Product } from '@/api/types';
import { useAuth } from '@/auth/useAuth';
import { CategoryTag } from '@/components/CategoryTag';
import { ProductThumb } from '@/components/ProductThumb';
import { ActiveTag, StockStatusTag } from '@/components/StatusTag';
import { tablePaginationOf } from '@/utils/table';
import { formatCurrency, formatNumber } from '@/utils/format';
import { stockStatusLabels, termHints } from '@/utils/labels';
import { ProductFormModal } from './ProductFormModal';
import { DEACTIVATE_PRODUCT_DESCRIPTION, DEACTIVATE_PRODUCT_TITLE } from './productTexts';
import { RowActionButton, RowActions } from '@/components/RowActions';
import { statusActionItem } from '@/components/statusActionItem';
import { useApiMutation } from '@/hooks/useApiMutation';
import { usePageTitle } from '@/hooks/usePageTitle';
import { isPhoneViewport } from '@/utils/viewport';
import { TermTitle } from '@/components/TermHint';

interface ProductFilters {
  keyword?: string;
  category_id?: number[];
  stock_status?: string;
  is_active?: 'true' | 'false' | 'all';
  order?: 'name' | '-name' | 'sku' | '-sku';
  current?: number;
  pageSize?: number;
}

/** E-11 Ürün Listesi. Depo personeli salt okur ve maliyeti görmez. */
export function ProductsPage() {
  usePageTitle('Ürünler');
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const queryClient = useQueryClient();
  const actionRef = useRef<ActionType>(null);
  const { data: categories = [] } = useCategories();
  const [editing, setEditing] = useState<Product | null>(null);
  const [modalOpen, setModalOpen] = useState(false);

  const openModal = (product: Product | null) => {
    setEditing(product);
    setModalOpen(true);
  };

  const statusChange = useApiMutation({
    mutationFn: ({ product, isActive }: { product: Product; isActive: boolean }) =>
      api.patch(`/products/${product.id}/status`, { is_active: isActive }),
    successMessage: (_, { isActive }) => (isActive ? 'Ürün aktifleştirildi.' : 'Ürün pasife alındı.'),
    onSuccess: () => {
      // Pasif ürünler kritik stok sayısına girmez; rozet ve özet yenilenir.
      invalidateStock(queryClient);
      actionRef.current?.reload();
    },
  });
  const setStatus = (product: Product, isActive: boolean) => statusChange.run({ product, isActive });

  const columns: ProColumns<Product>[] = [
    {
      title: 'Arama',
      dataIndex: 'keyword',
      hideInTable: true,
      colSize: 1.5,
      fieldProps: { placeholder: 'Ürün adı veya ürün kodu (SKU) ile arayın' },
    },
    {
      title: 'Kategori',
      dataIndex: 'category_id',
      hideInTable: true,
      valueType: 'select',
      fieldProps: {
        placeholder: 'Tümü',
        mode: 'multiple',
        options: categories.map((c) => ({ label: c.name, value: c.id })),
        maxTagCount: 'responsive',
      },
    },
    {
      title: 'Stok Durumu',
      dataIndex: 'stock_status',
      hideInTable: true,
      valueType: 'select',
      fieldProps: { placeholder: 'Tümü' },
      valueEnum: Object.fromEntries(Object.entries(stockStatusLabels).map(([key, label]) => [key, { text: label }])),
    },
    {
      title: 'Kayıt Durumu',
      dataIndex: 'is_active',
      hideInTable: true,
      valueType: 'select',
      initialValue: 'true',
      fieldProps: { allowClear: false },
      valueEnum: { true: { text: 'Aktif' }, false: { text: 'Pasif' }, all: { text: 'Tümü' } },
    },
    {
      title: 'Sıralama',
      dataIndex: 'order',
      hideInTable: true,
      valueType: 'select',
      initialValue: 'name',
      fieldProps: { allowClear: false },
      valueEnum: {
        name: { text: 'Ürün adı (A–Z)' },
        '-name': { text: 'Ürün adı (Z–A)' },
        sku: { text: 'SKU (A–Z)' },
        '-sku': { text: 'SKU (Z–A)' },
      },
    },
    {
      title: 'Görsel',
      dataIndex: 'image_url',
      search: false,
      render: (_, row) => <ProductThumb product={row} />,
    },
    {
      title: 'Ürün Adı',
      dataIndex: 'name',
      search: false,
      sorter: true,
      render: (_, row) => (
        <div className="product-name-cell">
          <Link to={`/products/${row.id}`}>{row.name}</Link>
          <Typography.Text
            type="secondary"
            className="product-name-cell__sku"
            copyable={{ text: row.sku, tooltips: ['SKU kopyala', 'Kopyalandı'] }}
          >
            {row.sku}
          </Typography.Text>
        </div>
      ),
    },
    {
      title: 'Kategori',
      dataIndex: 'category',
      search: false,
      render: (_, row) => <CategoryTag category={row.category} />,
    },
    {
      title: 'Satış Fiyatı',
      className: 'cell-nowrap',
      dataIndex: 'sale_price',
      search: false,
      sorter: true,
      align: 'right',
      render: (_, row) => <span className="tabular-nums">{formatCurrency(row.sale_price)}</span>,
    },
    ...(isAdmin
      ? [
          {
            title: 'Maliyet',
            className: 'cell-nowrap',
            dataIndex: 'cost_price',
            search: false,
            sorter: true,
            align: 'right',
            render: (_, row) => <span className="tabular-nums">{formatCurrency(row.cost_price)}</span>,
          } satisfies ProColumns<Product>,
        ]
      : []),
    {
      title: 'Stok',
      dataIndex: 'stock',
      search: false,
      sorter: true,
      align: 'right',
      render: (_, row) => (
        <span
          className="tabular-nums"
          style={row.stock_status === 'sufficient' ? undefined : { color: 'var(--c-danger)' }}
        >
          {formatNumber(row.stock)}
        </span>
      ),
    },
    {
      title: <TermTitle title="Kritik eşik" hint={termHints.criticalThreshold} />,
      dataIndex: 'min_stock',
      search: false,
      align: 'right',
      render: (_, row) => <span className="tabular-nums">{formatNumber(row.min_stock)}</span>,
    },
    {
      title: 'Stok Durumu',
      key: 'stock_status_tag',
      search: false,
      render: (_, row) => <StockStatusTag stock={row.stock} threshold={row.critical_threshold} />,
    },
    {
      title: 'Durum',
      key: 'is_active_tag',
      search: false,
      render: (_, row) => <ActiveTag active={row.is_active} />,
    },
    {
      title: 'İşlemler',
      className: 'table-actions',
      valueType: 'option',
      render: (_, row) =>
        isAdmin ? (
          <RowActions
            primary={<RowActionButton onClick={() => openModal(row)}>Düzenle</RowActionButton>}
            items={[
              { key: 'detail', label: 'Detay', to: `/products/${row.id}` },
              statusActionItem({
                isActive: row.is_active,
                title: DEACTIVATE_PRODUCT_TITLE,
                description: DEACTIVATE_PRODUCT_DESCRIPTION,
                onChange: (active) => setStatus(row, active),
              }),
            ]}
          />
        ) : (
          <RowActions primary={<RowActionButton to={`/products/${row.id}`}>Detay</RowActionButton>} items={[]} />
        ),
    },
  ];

  // Telefonda (md altı) filtreler kapalı açılır; masaüstünde hepsi görünür. Yalnızca ilk açılışta okunur.
  const [isPhone] = useState(isPhoneViewport);

  return (
    <PageContainer title="Ürünler">
      <ProTable<Product, ProductFilters>
        rowKey="id"
        actionRef={actionRef}
        columns={columns}
        search={{ labelWidth: 'auto', defaultCollapsed: isPhone, searchText: 'Ara', resetText: 'Temizle' }}
        options={{ density: true, setting: true, reload: true }}
        pagination={tablePaginationOf('ürün')}
        locale={{ emptyText: 'Aramanıza uygun ürün bulunamadı.' }}
        request={async (params, sort) => {
          const { data } = await api.get<Page<Product>>('/products', {
            params: {
              page: params.current,
              page_size: params.pageSize,
              search: params.keyword || undefined,
              category_id: params.category_id?.length ? params.category_id : undefined,
              stock_status: params.stock_status || undefined,
              is_active: params.is_active === 'all' ? undefined : params.is_active,
              sort: toSortParam(sort, params.order || 'name'),
            },
            paramsSerializer: { indexes: null },
          });
          return { data: data.items, total: data.total, success: true };
        }}
        toolBarRender={() =>
          isAdmin
            ? [
                <Button key="new" type="primary" icon={<PlusOutlined />} onClick={() => openModal(null)}>
                  Yeni Ürün
                </Button>,
              ]
            : []
        }
      />
      {isAdmin ? (
        <ProductFormModal
          open={modalOpen}
          product={editing}
          onOpenChange={setModalOpen}
          onSaved={() => actionRef.current?.reload()}
        />
      ) : null}
    </PageContainer>
  );
}
