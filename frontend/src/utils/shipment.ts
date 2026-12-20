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

const LAST_CARRIER_KEY = 'erp.lastCarrier';

/**
 * Bu tarayıcıda en son kargoya verirken kullanılan kargo firması. Yeni kargo penceresi bu firmayla açılır;
 * kayıt yoksa ya da tarayıcı depolaması kullanılamıyorsa alan boş gelir.
 */
export const lastCarrier = {
  get(): string | undefined {
    try {
      return localStorage.getItem(LAST_CARRIER_KEY) || undefined;
    } catch {
      return undefined;
    }
  },
  remember(carrier: string | null | undefined) {
    const value = carrier?.trim();
    if (!value) return;
    try {
      localStorage.setItem(LAST_CARRIER_KEY, value);
    } catch {
      // Depolama kapalıysa varsayılan seçilmez; işlem etkilenmez.
    }
  },
};
