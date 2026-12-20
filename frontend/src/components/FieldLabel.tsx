import { QuestionCircleOutlined } from '@ant-design/icons';
import { Tooltip } from 'antd';
import type { ReactNode } from 'react';

interface FieldLabelProps {
  /** Görünür etiket; denetimin erişilebilir adıyla aynı olmalı */
  label: string;
  /** "inline": etiket solda (araç çubukları), "stacked": etiket üstte (geniş alanlar) */
  layout?: 'inline' | 'stacked';
  /** Etiketin yanında bilgi simgesiyle gösterilen kısa açıklama */
  hint?: string;
  children: ReactNode;
}

/**
 * Yalnızca yer tutucusu olan denetimlere görünür etiket ekler.
 * Erişilebilir ad denetimin aria-label'ında kalır; görünür metin onunla aynıdır,
 * bu yüzden ekran okuyucu etiketi iki kez okumasın diye gizlenir.
 */
export function FieldLabel({ label, layout = 'inline', hint, children }: FieldLabelProps) {
  const text = layout === 'inline' ? `${label}:` : label;
  return (
    <div className={`field-label field-label--${layout}`}>
      {hint ? (
        // Açıklama simgesi klavyeyle odaklanabilir ve ekran okuyucuya açıklamayı okutur; yalnızca metin gizlenir.
        <span className="field-label__text">
          <span aria-hidden="true">{text}</span>
          {'\u00a0'}
          <Tooltip title={hint} trigger={['hover', 'focus']}>
            <QuestionCircleOutlined className="term-title__icon" tabIndex={0} aria-label={hint} />
          </Tooltip>
        </span>
      ) : (
        <span className="field-label__text" aria-hidden="true">
          {text}
        </span>
      )}
      {children}
    </div>
  );
}
