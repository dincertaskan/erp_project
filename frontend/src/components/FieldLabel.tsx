import type { ReactNode } from 'react';

interface FieldLabelProps {
  /** Görünür etiket; denetimin erişilebilir adıyla aynı olmalı */
  label: string;
  /** "inline": etiket solda (araç çubukları), "stacked": etiket üstte (geniş alanlar) */
  layout?: 'inline' | 'stacked';
  children: ReactNode;
}

/**
 * Yalnızca yer tutucusu olan denetimlere görünür etiket ekler.
 * Erişilebilir ad denetimin aria-label'ında kalır; görünür metin onunla aynıdır,
 * bu yüzden ekran okuyucu etiketi iki kez okumasın diye gizlenir.
 */
export function FieldLabel({ label, layout = 'inline', children }: FieldLabelProps) {
  return (
    <div className={`field-label field-label--${layout}`}>
      <span className="field-label__text" aria-hidden="true">
        {layout === 'inline' ? `${label}:` : label}
      </span>
      {children}
    </div>
  );
}
