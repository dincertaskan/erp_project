import { Alert, InputNumber, Modal, Table, Typography } from 'antd';
import { useState } from 'react';
import type { PurchaseOrderDetail, PurchaseOrderLine } from '@/api/purchasing';
import { formatNumber } from '@/utils/format';
import { TermTitle } from '@/components/TermHint';
import { termHints } from '@/utils/labels';

export interface ReceiptLine {
  line_id: number;
  quantity: number;
}

interface ReceiveModalProps {
  order: PurchaseOrderDetail;
  confirmLoading: boolean;
  onClose: () => void;
  /** lines null: kalan miktarların tamamı teslim alınır */
  onReceive: (lines: ReceiptLine[] | null) => void;
}

/** Teslim al: satır başına gelen miktar (varsayılan kalanın tamamı). Onaylanınca stoğa giriş yapılır. */
export function ReceiveModal({ order, confirmLoading, onClose, onReceive }: ReceiveModalProps) {
  const open = order.lines.filter((line) => line.remaining_qty > 0);
  const [quantities, setQuantities] = useState<Record<number, number | null>>(() =>
    Object.fromEntries(open.map((line) => [line.id, line.remaining_qty])),
  );
  const chosen = open
    .map((line) => ({ line_id: line.id, quantity: quantities[line.id] ?? 0 }))
    .filter((line) => line.quantity > 0);
  const total = chosen.reduce((sum, line) => sum + line.quantity, 0);
  const everything = open.every((line) => quantities[line.id] === line.remaining_qty);

  return (
    <Modal
      open
      title={`${order.code} Teslim Al`}
      width={720}
      okText="Teslim Al"
      cancelText="Vazgeç"
      okButtonProps={{ disabled: total === 0 }}
      confirmLoading={confirmLoading}
      onOk={() => onReceive(everything ? null : chosen)}
      onCancel={onClose}
    >
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message={`Girilen miktarlar “Satın alma siparişi ${order.code}” açıklamasıyla stoğa eklenecek. Bu işlem geri alınamaz.`}
      />
      <Table<PurchaseOrderLine>
        rowKey="id"
        size="small"
        pagination={false}
        dataSource={open}
        columns={[
          { title: <TermTitle title="SKU" hint={termHints.sku} />, dataIndex: ['product', 'sku'], width: 120 },
          { title: 'Ürün', dataIndex: ['product', 'name'] },
          {
            title: 'Kalan',
            dataIndex: 'remaining_qty',
            align: 'right',
            width: 80,
            render: (_, line) => formatNumber(line.remaining_qty),
          },
          {
            title: 'Gelen',
            key: 'quantity',
            width: 130,
            render: (_, line) => (
              <InputNumber
                size="small"
                min={0}
                max={line.remaining_qty}
                precision={0}
                value={quantities[line.id]}
                onChange={(value) => setQuantities({ ...quantities, [line.id]: value })}
                aria-label={`${line.product.name} gelen miktar`}
                style={{ width: 100 }}
              />
            ),
          },
        ]}
      />
      <Typography.Paragraph type="secondary" style={{ marginTop: 12, marginBottom: 0 }}>
        {everything
          ? 'Tüm kalan miktarlar teslim alınacak; sipariş “Teslim Alındı” olur.'
          : `Toplam ${formatNumber(total)} adet teslim alınacak; kalanlar için sipariş açık kalır.`}
      </Typography.Paragraph>
    </Modal>
  );
}
