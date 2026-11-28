import { Descriptions, Typography } from 'antd';
import type { DeliveryEstimate } from '@/api/orders';
import { formatDeliveryRange, NO_TRACKING_TEXT } from '@/utils/shipment';

interface ShipmentInfoProps {
  shipment: {
    tracking_number: string | null;
    carrier: string | null;
    estimated_delivery: DeliveryEstimate | null;
  };
}

/** Kargo firması, takip numarası ve (yoldaysa) tahmini teslim aralığı. */
export function ShipmentInfo({ shipment }: ShipmentInfoProps) {
  return (
    <Descriptions column={1} size="small">
      <Descriptions.Item label="Kargo Firması">{shipment.carrier || '–'}</Descriptions.Item>
      <Descriptions.Item label="Takip Numarası">
        {shipment.tracking_number ? (
          <Typography.Text strong copyable>
            {shipment.tracking_number}
          </Typography.Text>
        ) : (
          <Typography.Text type="secondary">{NO_TRACKING_TEXT}</Typography.Text>
        )}
      </Descriptions.Item>
      {shipment.estimated_delivery ? (
        <Descriptions.Item label="Tahmini Teslim">{formatDeliveryRange(shipment.estimated_delivery)}</Descriptions.Item>
      ) : null}
    </Descriptions>
  );
}
