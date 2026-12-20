import { CheckCircleFilled, CloseCircleFilled } from '@ant-design/icons';
import { passwordRuleStatus } from '@/utils/password';

/**
 * Şifre alanının altında her kuralın (8 karakter, büyük harf, küçük harf, rakam) durumunu gösterir.
 * Sağlanan kural yeşil tikle, sağlanmayan kural gri noktayla gösterilir. Kırmızı çarpı yalnızca
 * form gönderilmeye çalışıldıktan sonra (showErrors) sağlanmayan kurallarda çıkar.
 */
export function PasswordStrength({ value, showErrors = false }: { value?: string; showErrors?: boolean }) {
  const rules = passwordRuleStatus(value ?? '');
  return (
    <ul className="password-rules" aria-label="Şifre kuralları">
      {rules.map((rule) => {
        const state = rule.met ? 'met' : showErrors ? 'failed' : 'pending';
        return (
          <li key={rule.label} className={`password-rules__item is-${state}`} data-state={state}>
            {state === 'met' ? (
              <CheckCircleFilled aria-hidden />
            ) : state === 'failed' ? (
              <CloseCircleFilled aria-hidden />
            ) : (
              <span className="password-rules__dot" aria-hidden />
            )}
            <span>{rule.label}</span>
            <span className="sr-only">{rule.met ? '(sağlandı)' : '(sağlanmadı)'}</span>
          </li>
        );
      })}
    </ul>
  );
}
