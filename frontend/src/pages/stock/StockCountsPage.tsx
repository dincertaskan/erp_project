import { PlusOutlined } from '@ant-design/icons';
import { PageContainer, ProTable, type ProColumns } from '@ant-design/pro-components';
import { App, Button, Input, Modal, Typography } from 'antd';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, errorMessage } from '@/api/client';
import type { StockCountDetail, StockCountListItem } from '@/api/stockCounts';
import type { Page } from '@/api/types';
import { StockCountStatusTag } from '@/components/StatusTag';
import { usePageTitle } from '@/hooks/usePageTitle';
import { formatDateTime, formatNumber } from '@/utils/format';
import { stockCountStatusLabels, type StockCountStatus } from '@/utils/labels';
import { tablePagination } from '@/utils/table';

interface CountFilters {
  status?: StockCountStatus;
  current?: number;
  pageSize?: number;
}

/** Stok Sayımı: sayım oturumları. Açık sayımlar önce gelir. */
export function StockCountsPage() {
  usePageTitle('Stok Sayımı');
  const { message } = App.useApp();
  const navigate = useNavigate();
  const [creating, setCreating] = useState(false);
  const [note, setNote] = useState('');
  const [saving, setSaving] = useState(false);

  const create = async () => {
    setSaving(true);
    try {
      const { data } = await api.post<StockCountDetail>('/stock/counts', { note: note.trim() || null });
      navigate(`/stock/counts/${data.id}`);
    } catch (err) {
      message.error(errorMessage(err));
      setSaving(false);
    }
  };

  const columns: ProColumns<StockCountListItem>[] = [
    {
      title: 'Sayım',
      dataIndex: 'id',
      search: false,
      width: 110,
      render: (_, row) => <Link to={`/stock/counts/${row.id}`}>{`Sayım #${row.id}`}</Link>,
    },
    {
      title: 'Durum',
      dataIndex: 'status',
      valueType: 'select',
      width: 120,
      valueEnum: Object.fromEntries(
        Object.entries(stockCountStatusLabels).map(([key, label]) => [key, { text: label }]),
      ),
      render: (_, row) => <StockCountStatusTag status={row.status} />,
    },
    {
      title: 'Not',
      dataIndex: 'note',
      search: false,
      ellipsis: true,
      width: 220,
      render: (_, row) => row.note ?? '–',
    },
    {
      title: 'Ürün',
      dataIndex: 'line_count',
      search: false,
      align: 'right',
      width: 80,
      render: (_, row) => formatNumber(row.line_count),
    },
    {
      title: 'Farklı Ürün',
      dataIndex: 'difference_count',
      search: false,
      align: 'right',
      width: 110,
      render: (_, row) =>
        row.difference_count > 0 ? (
          <Typography.Text type="danger">{formatNumber(row.difference_count)}</Typography.Text>
        ) : (
          formatNumber(row.difference_count)
        ),
    },
    {
      title: 'Başlatan',
      dataIndex: 'created_by',
      search: false,
      width: 150,
      render: (_, row) => row.created_by.full_name,
    },
    {
      title: 'Başlangıç',
      dataIndex: 'created_at',
      search: false,
      width: 150,
      render: (_, row) => formatDateTime(row.created_at),
    },
    {
      title: 'Kapanış',
      dataIndex: 'completed_at',
      search: false,
      width: 150,
      render: (_, row) => formatDateTime(row.completed_at ?? row.cancelled_at),
    },
  ];

  return (
    <PageContainer
      title="Stok Sayımı"
      extra={
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => {
            setNote('');
            setCreating(true);
          }}
        >
          Yeni Sayım
        </Button>
      }
    >
      <ProTable<StockCountListItem, CountFilters>
        rowKey="id"
        columns={columns}
        scroll={{ x: 1000 }}
        options={{ reload: true, density: false, setting: false }}
        search={{ labelWidth: 'auto', searchText: 'Filtrele', resetText: 'Temizle' }}
        pagination={tablePagination}
        locale={{ emptyText: 'Henüz sayım yok.' }}
        request={async (params) => {
          const { data } = await api.get<Page<StockCountListItem>>('/stock/counts', {
            params: { page: params.current, page_size: params.pageSize, status: params.status },
          });
          return { data: data.items, total: data.total, success: true };
        }}
      />

      <Modal
        title="Yeni Sayım"
        open={creating}
        okText="Sayımı Başlat"
        cancelText="Vazgeç"
        confirmLoading={saving}
        onOk={create}
        onCancel={() => setCreating(false)}
        destroyOnHidden
      >
        <Typography.Paragraph type="secondary">
          Raftaki miktarları girin; sayım tamamlanınca farklar stoğa “Sayım düzeltmesi” olarak işlenir.
        </Typography.Paragraph>
        <Input.TextArea
          aria-label="Not"
          placeholder="Not (isteğe bağlı), ör. A rafı"
          maxLength={500}
          rows={2}
          value={note}
          onChange={(e) => setNote(e.target.value)}
        />
      </Modal>
    </PageContainer>
  );
}
