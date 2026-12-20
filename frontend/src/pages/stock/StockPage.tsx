import { toSortParam, useCategories } from '@/api/catalog';
import { api, errorMessage } from '@/api/client';
import { useStockSummary } from '@/api/stock';
import type { Page, Product } from '@/api/types';
import { BarcodeScannerModal } from '@/components/BarcodeScannerModal';
import { CategoryTag } from '@/components/CategoryTag';
import { ProductThumb } from '@/components/ProductThumb';
import { RowActionButton, RowActions } from '@/components/RowActions';
import { StatIcon } from '@/components/StatIcon';
import { StockStatusTag } from '@/components/StatusTag';
import { StockMovementModal, type ManualMovementType, type MovementProduct } from '@/components/StockMovementModal';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatDateTime, formatNumber } from '@/utils/format';
import { stockStatusLabels, termHints, type StockStatus } from '@/utils/labels';
import { tablePaginationOf } from '@/utils/table';
import {
  AppstoreOutlined,
  MinusOutlined,
  PlusOutlined,
  ScanOutlined,
  SwapOutlined,
  WarningOutlined,
} from '@ant-design/icons';
import { PageContainer, ProTable, type ActionType, type ProColumns } from '@ant-design/pro-components';
import { App, Button, Card, Col, Input, Row, Select, Space, Statistic } from 'antd';
import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { FieldLabel } from '@/components/FieldLabel';
import { TermTitle } from '@/components/TermHint';

interface StockFilters {
  keyword: string;
  categoryIds: number[];
  stockStatus?: StockStatus;
}

/** E-15 Stok İşlemleri: ürünü bulup giriş ya da çıkış yapmak. Barkod okuyucuyla da kullanılabilir. */
export function StockPage() {
  usePageTitle('Stok İşlemleri');
  const { message } = App.useApp();
  const actionRef = useRef<ActionType>(null);
  const { data: categories = [] } = useCategories();
  const { data: summary } = useStockSummary();
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState<StockFilters>({ keyword: '', categoryIds: [] });
  const [modal, setModal] = useState<{ product: MovementProduct; type: ManualMovementType } | null>(null);
  const [scannerOpen, setScannerOpen] = useState(false);

  // Enter: tek sonuç varsa işlem penceresi doğrudan açılır (barkod okutma senaryosu).
  const onSearch = async (value: string) => {
    const keyword = value.trim();
    setFilters((f) => ({ ...f, keyword }));
    if (!keyword) return;
    try {
      const { data } = await api.get<Page<Product>>('/products', {
        params: { search: keyword, is_active: true, page_size: 2 },
      });
      if (data.total === 1) setModal({ product: data.items[0], type: 'in' });
    } catch (err) {
      message.error(errorMessage(err));
    }
  };

  const handleBarcodeDetected = async (code: string) => {
    const trimmed = code.trim();
    if (!trimmed) return;
    setScannerOpen(false);
    setSearch(trimmed);
    await onSearch(trimmed);
  };

  const columns: ProColumns<Product>[] = [
    { title: <TermTitle title="SKU" hint={termHints.sku} />, className: 'cell-nowrap', dataIndex: 'sku', sorter: true },
    {
      title: 'Ürün',
      dataIndex: 'name',
      sorter: true,
      render: (_, row) => (
        <Space>
          <ProductThumb product={row} size={32} />
          <Link to={`/products/${row.id}`}>{row.name}</Link>
        </Space>
      ),
    },
    {
      title: 'Kategori',
      dataIndex: 'category',
      render: (_, row) => <CategoryTag category={row.category} />,
    },
    {
      title: 'Mevcut Stok',
      dataIndex: 'stock',
      sorter: true,
      align: 'right',
      render: (_, row) => (
        <strong
          className="tabular-nums"
          style={{ fontSize: 16, color: row.stock_status === 'sufficient' ? undefined : 'var(--c-danger)' }}
        >
          {formatNumber(row.stock)}
        </strong>
      ),
    },
    {
      title: <TermTitle title="Kritik eşik" hint={termHints.criticalThreshold} />,
      dataIndex: 'min_stock',
      align: 'right',
      render: (_, row) => formatNumber(row.min_stock),
    },
    {
      title: 'Durum',
      key: 'status',
      render: (_, row) => <StockStatusTag stock={row.stock} threshold={row.critical_threshold} />,
    },
    {
      title: 'Son Hareket',
      className: 'cell-nowrap',
      dataIndex: 'last_movement_at',
      render: (_, row) => formatDateTime(row.last_movement_at),
    },
    {
      title: 'İşlemler',
      className: 'table-actions',
      valueType: 'option',
      render: (_, row) => (
        <RowActions
          primary={
            <>
              <RowActionButton icon={<PlusOutlined />} onClick={() => setModal({ product: row, type: 'in' })}>
                Giriş
              </RowActionButton>
              <RowActionButton icon={<MinusOutlined />} onClick={() => setModal({ product: row, type: 'out' })}>
                Çıkış
              </RowActionButton>
            </>
          }
          items={[{ key: 'history', label: 'Hareket geçmişi', to: `/products/${row.id}` }]}
        />
      ),
    },
  ];

  return (
    <PageContainer title="Stok İşlemleri">
      <Space direction="vertical" size={16} style={{ width: '100%' }}>
        <FieldLabel label="Ürün adı veya ürün kodu (SKU) ile ara" layout="stacked">
          <Space.Compact style={{ width: '100%' }}>
            <Input.Search
              size="large"
              allowClear
              autoFocus
              placeholder="Ürün adı veya ürün kodu (SKU) ile arayın"
              aria-label="Ürün adı veya ürün kodu (SKU) ile ara"
              enterButton="Ara"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                if (!e.target.value) setFilters((f) => ({ ...f, keyword: '' }));
              }}
              onSearch={onSearch}
            />
            <Button size="large" icon={<ScanOutlined />} aria-label="Barkod Tara" onClick={() => setScannerOpen(true)}>
              <span className="hide-below-sm">Barkod Tara</span>
            </Button>
          </Space.Compact>
        </FieldLabel>

        <Row gutter={[16, 16]}>
          <Col xs={24} sm={8}>
            <Card size="small">
              <StatIcon>
                <AppstoreOutlined />
              </StatIcon>
              <Statistic title="Aktif Ürün" value={summary?.active_products ?? '–'} groupSeparator="." />
            </Card>
          </Col>
          <Col xs={24} sm={8}>
            <Link to="/stock/critical">
              <Card size="small" hoverable>
                <StatIcon>
                  <WarningOutlined />
                </StatIcon>
                <Statistic
                  title="Kritik Stok"
                  value={summary?.critical_count ?? '–'}
                  groupSeparator="."
                  valueStyle={summary?.critical_count ? { color: 'var(--c-danger)' } : undefined}
                />
              </Card>
            </Link>
          </Col>
          <Col xs={24} sm={8}>
            <Card size="small">
              <StatIcon>
                <SwapOutlined />
              </StatIcon>
              <Statistic title="Bugünkü Hareket" value={summary?.today_movements ?? '–'} groupSeparator="." />
            </Card>
          </Col>
        </Row>

        <ProTable<Product>
          rowKey="id"
          actionRef={actionRef}
          columns={columns}
          search={false}
          options={{ reload: true, density: false, setting: false }}
          pagination={tablePaginationOf('ürün')}
          params={filters}
          locale={{
            emptyText: filters.keyword ? `'${filters.keyword}' ile eşleşen ürün yok.` : 'Ürün bulunamadı.',
          }}
          toolBarRender={() => [
            <FieldLabel key="category" label="Kategori">
              <Select
                mode="multiple"
                allowClear
                placeholder="Tümü"
                aria-label="Kategori"
                style={{ minWidth: 200 }}
                maxTagCount="responsive"
                options={categories.map((c) => ({ label: c.name, value: c.id }))}
                onChange={(categoryIds: number[]) => setFilters((f) => ({ ...f, categoryIds }))}
              />
            </FieldLabel>,
            <FieldLabel key="status" label="Stok durumu">
              <Select
                allowClear
                placeholder="Tümü"
                aria-label="Stok durumu"
                style={{ width: 160 }}
                options={Object.entries(stockStatusLabels).map(([value, label]) => ({ value, label }))}
                onChange={(stockStatus?: StockStatus) => setFilters((f) => ({ ...f, stockStatus }))}
              />
            </FieldLabel>,
          ]}
          request={async (params, sort) => {
            const { data } = await api.get<Page<Product>>('/products', {
              params: {
                page: params.current,
                page_size: params.pageSize,
                search: filters.keyword || undefined,
                category_id: filters.categoryIds.length ? filters.categoryIds : undefined,
                stock_status: filters.stockStatus,
                is_active: true,
                sort: toSortParam(sort, 'name'),
              },
              paramsSerializer: { indexes: null },
            });
            return { data: data.items, total: data.total, success: true };
          }}
        />
      </Space>

      <BarcodeScannerModal
        open={scannerOpen}
        onClose={() => setScannerOpen(false)}
        onDetected={handleBarcodeDetected}
      />

      <StockMovementModal
        product={modal?.product ?? null}
        initialType={modal?.type}
        onClose={() => setModal(null)}
        onSaved={() => actionRef.current?.reload()}
      />
    </PageContainer>
  );
}
