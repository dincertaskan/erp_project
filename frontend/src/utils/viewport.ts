/** Telefon genişliği: Ant Design'ın md kırılımının (768px) altı; styles.css'teki telefon kuralıyla aynı. */
export const PHONE_MEDIA_QUERY = '(max-width: 767.98px)';

/** Sayfa açılırken ekran telefon genişliğindeyse true. matchMedia yoksa masaüstü kabul edilir. */
export function isPhoneViewport(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia(PHONE_MEDIA_QUERY).matches;
}
