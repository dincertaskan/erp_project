import type { CustomerListItem } from '@/api/orders';
import type { Product } from '@/api/types';
import type { PaymentMethod } from '@/utils/labels';

export interface Line {
  product: Product;
  quantity: number;
}

export interface OrderForm {
  customer_id?: number;
  payment_method?: PaymentMethod;
  shipping_address?: string;
  note?: string;
}

/** Sunucunun kalem başına kabul ettiği en büyük adet (OrderItemRequest.quantity) */
export const MAX_QUANTITY = 10_000;

export const clampQuantity = (value: number | null | undefined) => Math.min(MAX_QUANTITY, Math.max(1, value ?? 1));

export const addressOf = (customer: Pick<CustomerListItem, 'address' | 'city'>) =>
  [customer.address, customer.city].filter(Boolean).join(', ');

export const lineTotal = (line: Line) => Number(line.product.sale_price) * line.quantity;
