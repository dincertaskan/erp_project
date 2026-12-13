import type { Rule } from 'antd/es/form';
import {
  TRACKING_NUMBER_MESSAGE,
  TRACKING_NUMBER_PATTERN,
  type DeliveryEstimate,
  type ShipmentInput,
} from '@/api/orders';
import { formatDate } from './format';

export const NO_TRACKING_TEXT = 'Takip numarası girilmemiş';

/** "25.11.2026 – 27.11.2026" */
export function formatDeliveryRange(estimate: DeliveryEstimate): string {
  return `${formatDate(estimate.earliest)} – ${formatDate(estimate.latest)}`;
}

/** Takip numarası kuralı; toplu kargoda boş bırakılabilir. */
export function trackingNumberRules(required: boolean): Rule[] {
  return [
    ...(required ? [{ required: true, whitespace: true, message: 'Takip numarasını girin.' }] : []),
    {
      validator: (_, value?: string) =>
        !value?.trim() || TRACKING_NUMBER_PATTERN.test(value.trim())
          ? Promise.resolve()
          : Promise.reject(new Error(TRACKING_NUMBER_MESSAGE)),
    },
  ];
}

export const toShipment = (values: { tracking_number: string; carrier?: string | null }): ShipmentInput => ({
  tracking_number: values.tracking_number.trim(),
  carrier: values.carrier?.trim() || null,
});
