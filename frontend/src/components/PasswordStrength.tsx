import { CheckCircleFilled, CloseCircleOutlined } from '@ant-design/icons';
import { passwordRuleStatus } from '@/utils/password';

/** Şifre alanının altında her kuralın (8 karakter, büyük harf, küçük harf, rakam) karşılanıp karşılanmadığını gösterir */
export function PasswordStrength({ value }: { value?: string }) {
  const rules = passwordRuleStatus(value ?? '');
  return (
    <ul className="password-rules" aria-label="Şifre kuralları">
      {rules.map((rule) => (
        <li key={rule.label} className={rule.met ? 'password-rules__item is-met' : 'password-rules__item'}>
          {rule.met ? <CheckCircleFilled aria-hidden /> : <CloseCircleOutlined aria-hidden />}
          <span>{rule.label}</span>
          <span className="sr-only">{rule.met ? '(sağlandı)' : '(sağlanmadı)'}</span>
        </li>
      ))}
    </ul>
  );
}
