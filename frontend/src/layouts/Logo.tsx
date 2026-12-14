interface LogoProps {
  /** Personel paneli "Akıllı Yönetim", mağaza "Akıllı Mağaza" yazar */
  variant?: 'staff' | 'shop';
  /** Dar alanlarda (ör. mobil üst çubuk) küçük boyut */
  compact?: boolean;
}

/** Yazı logosu: ince "ERP", dikey çizgi ve iki satırlık büyük harf alt yazı */
export function Logo({ variant = 'staff', compact = false }: LogoProps) {
  return (
    <span className={compact ? 'brand-wordmark brand-wordmark--compact' : 'brand-wordmark'}>
      <span className="brand-wordmark__name">ERP</span>
      <span className="brand-wordmark__divider" aria-hidden="true" />
      <span className="brand-wordmark__tagline">
        <span>Akıllı</span> <span>{variant === 'shop' ? 'Mağaza' : 'Yönetim'}</span>
      </span>
    </span>
  );
}
