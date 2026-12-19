import type { Rule } from 'antd/es/form';

/** Arka uçtaki şifre kuralıyla aynı: en az 8 karakter, büyük harf, küçük harf ve rakam */
const checks: { test: (value: string) => boolean; label: string; message: string }[] = [
  { test: (v) => v.length >= 8, label: 'En az 8 karakter', message: 'Şifre en az 8 karakter olmalıdır.' },
  { test: (v) => /[A-ZÇĞİÖŞÜ]/.test(v), label: 'Büyük harf', message: 'Şifre en az bir büyük harf içermelidir.' },
  { test: (v) => /[a-zçğıöşü]/.test(v), label: 'Küçük harf', message: 'Şifre en az bir küçük harf içermelidir.' },
  { test: (v) => /\d/.test(v), label: 'Rakam', message: 'Şifre en az bir rakam içermelidir.' },
];

/** Arka uçtaki üst sınır (bcrypt öncesi) */
export const PASSWORD_MAX_LENGTH = 128;

/** Her kuralın adı ve verilen şifrenin o kuralı karşılayıp karşılamadığı */
export function passwordRuleStatus(value: string): { label: string; met: boolean }[] {
  return checks.map((check) => ({ label: check.label, met: check.test(value) }));
}

export function passwordProblem(value: string): string | null {
  return checks.find((check) => !check.test(value))?.message ?? null;
}

export const passwordRules: Rule[] = [
  { required: true, message: 'Şifre zorunludur.' },
  { max: PASSWORD_MAX_LENGTH, message: `Şifre en fazla ${PASSWORD_MAX_LENGTH} karakter olabilir.` },
  {
    validator: (_, value: string | undefined) => {
      const problem = value ? passwordProblem(value) : null;
      return problem ? Promise.reject(new Error(problem)) : Promise.resolve();
    },
  },
];

/** Şifre tekrarı alanı için: verilen alandaki değerle aynı olmalı */
export function confirmRules(field: string): Rule[] {
  return [
    { required: true, message: 'Şifre tekrarı zorunludur.' },
    ({ getFieldValue }) => ({
      validator: (_, value: string | undefined) =>
        !value || getFieldValue(field) === value
          ? Promise.resolve()
          : Promise.reject(new Error('Şifreler eşleşmiyor.')),
    }),
  ];
}
