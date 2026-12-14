import type { Rule } from 'antd/es/form';

/** Kullanıcı ve müşteri kartındaki ad soyad için ortak üst sınır; arka uçtaki FULL_NAME_MAX_LENGTH ile aynı. */
export const FULL_NAME_MAX_LENGTH = 100;

/** Sunucunun tek satırda/işlemde kabul ettiği en büyük miktar (stok hareketi, sayım, satın alma satırı). */
export const MAX_QUANTITY = 1_000_000;

export const FULL_NAME_MAX_MESSAGE = `Ad soyad en fazla ${FULL_NAME_MAX_LENGTH} karakter olabilir.`;

export const fullNameMaxRule: Rule = { max: FULL_NAME_MAX_LENGTH, message: FULL_NAME_MAX_MESSAGE };
