import { DeleteOutlined } from '@ant-design/icons';
import { Button, InputNumber, Space, Table, Typography } from 'antd';
import { formatCurrency, formatNumber } from '@/utils/format';
import { lineTotal, MAX_QUANTITY, type Line } from './shared';

interface LinesTableProps {
  lines: Line[];
  onQuantityChange: (productId: number, quantity: number | null) => void;
  onRemove: (productId: number) => void;
}

/** Siparişe eklenen kalemler; stoktan fazla istenen adet uyarı olarak gösterilir (stok onayda kontrol edilir). */
export function LinesTable({ lines, onQuantityChange, onRemove }: LinesTableProps) {
  return (
    <Table<Line>
      rowKey={(line) => line.product.id}
      size="small"
      pagination={false}
      dataSource={lines}
      locale={{ emptyText: 'Henüz ürün eklenmedi.' }}
      scroll={{ x: 640 }}
      columns={[
        {
          title: 'Ürün',
          key: 'product',
          render: (_, line) => (
            <>
              <Typography.Text type="secondary">{line.product.sku}</Typography.Text> {line.product.name}
            </>
          ),
        },
        {
          title: 'Mevcut Stok',
          key: 'stock',
          align: 'right',
          render: (_, line) => formatNumber(line.product.stock),
        },
        {
          title: 'Birim Fiyat',
          key: 'price',
          align: 'right',
          render: (_, line) => formatCurrency(line.product.sale_price),
        },
        {
          title: 'Adet',
          key: 'quantity',
          width: 140,
          render: (_, line) => (
            <Space direction="vertical" size={0}>
              <InputNumber
                min={1}
                max={MAX_QUANTITY}
                precision={0}
                value={line.quantity}
                onChange={(value) => onQuantityChange(line.product.id, value)}
                aria-label={`${line.product.name} adedi`}
              />
              {line.quantity > line.product.stock ? (
                <Typography.Text type="warning" style={{ fontSize: 12 }}>
                  Stokta {formatNumber(line.product.stock)} var
                </Typography.Text>
              ) : null}
            </Space>
          ),
        },
        {
          title: 'Satır Toplamı',
          key: 'line_total',
          align: 'right',
          render: (_, line) => formatCurrency(lineTotal(line)),
        },
        {
          key: 'remove',
          width: 48,
          render: (_, line) => (
            <Button
              type="text"
              danger
              icon={<DeleteOutlined />}
              aria-label={`${line.product.name} kaldır`}
              onClick={() => onRemove(line.product.id)}
            />
          ),
        },
      ]}
    />
  );
}
