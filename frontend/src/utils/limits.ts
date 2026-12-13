import type { Rule } from 'antd/es/form';

/** Kullanıcı ve müşteri kartındaki ad soyad için ortak üst sınır; arka uçtaki FULL_NAME_MAX_LENGTH ile aynı. */
export const FULL_NAME_MAX_LENGTH = 100;

export const FULL_NAME_MAX_MESSAGE = `Ad soyad en fazla ${FULL_NAME_MAX_LENGTH} karakter olabilir.`;

export const fullNameMaxRule: Rule = { max: FULL_NAME_MAX_LENGTH, message: FULL_NAME_MAX_MESSAGE };
