import iconDark from '@/assets/brand/amberp-icon-dark.svg';
import icon from '@/assets/brand/amberp-icon.svg';
import horizontalDark from '@/assets/brand/amberp-yatay-dark.svg';
import horizontal from '@/assets/brand/amberp-yatay.svg';
import { useTheme } from '@/hooks/useTheme';

interface LogoProps {
  /** Dar alanlarda (ör. mobil çekmece başlığı) küçük boyut */
  compact?: boolean;
  /** horizontal: ikon ve yanında yazı; icon: yalnızca küp ikonu */
  layout?: 'horizontal' | 'icon';
  /** Zemin tonu; verilmezse etkin temaya göre seçilir */
  tone?: 'light' | 'dark';
}

const sources = {
  horizontal: { light: horizontal, dark: horizontalDark },
  icon: { light: icon, dark: iconDark },
} as const;

/** SVG dosyalarının en-boy oranı (viewBox) */
const aspectRatio = { horizontal: 482.5 / 144, icon: 285.2 / 328 } as const;

/** Amberp logosu: koyu temada koyu zemin için hazırlanmış dosya kullanılır */
export function Logo({ compact = false, layout = 'horizontal', tone }: LogoProps) {
  const { resolvedTheme } = useTheme();
  const height = compact ? 32 : 40;
  return (
    <img
      className="brand-logo"
      src={sources[layout][tone ?? resolvedTheme]}
      alt="Amberp"
      height={height}
      width={Math.round(height * aspectRatio[layout])}
    />
  );
}
