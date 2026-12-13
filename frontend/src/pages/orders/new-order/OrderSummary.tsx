import { Button, Card, Descriptions, Space, Typography } from 'antd';
import { formatCurrency } from '@/utils/format';
import { lineTotal, type Line } from './shared';

interface OrderSummaryProps {
  lines: Line[];
  submitting: boolean;
  onCancel: () => void;
}

/** Yeni Sipariş · Özet: kalem sayısı, genel toplam ve gönderme düğmesi (formun submit düğmesi). */
export function OrderSummary({ lines, submitting, onCancel }: OrderSummaryProps) {
  const total = lines.reduce((sum, line) => sum + lineTotal(line), 0);
  return (
    <Card title="Özet" style={{ position: 'sticky', top: 80 }}>
      <Descriptions column={1} size="small">
        <Descriptions.Item label="Kalem Sayısı">{lines.length}</Descriptions.Item>
        <Descriptions.Item label="Genel Toplam">
          <Typography.Text strong>{formatCurrency(total)}</Typography.Text>
        </Descriptions.Item>
      </Descriptions>
      <Typography.Paragraph type="secondary" style={{ fontSize: 12 }}>
        Sipariş "Onay Bekliyor" durumunda oluşur; stok onay sırasında düşülür.
      </Typography.Paragraph>
      <Space direction="vertical" style={{ width: '100%' }}>
        <Button type="primary" htmlType="submit" block loading={submitting}>
          Siparişi Oluştur
        </Button>
        <Button block onClick={onCancel}>
          Vazgeç
        </Button>
      </Space>
    </Card>
  );
}
