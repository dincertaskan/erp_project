import { darkColors } from '@/theme';
import { AA_TEXT_RATIO, contrastRatio, mix, parseHex, readableTextColor, tintOnWhite, toHex } from './contrast';

export const CATEGORY_BACKGROUND_ALPHA = 0x14 / 255;

export function categoryTagColors(color: string, dark = false) {
  if (dark) {
    const rgb = parseHex(color);

    if (rgb) {
      const surface = parseHex(darkColors.surface)!;
      const background = toHex(mix(surface, rgb, CATEGORY_BACKGROUND_ALPHA));

      const bg = parseHex(background)!;
      let text = color;

      for (let step = 0; step <= 20; step++) {
        text = toHex(mix(rgb, [255, 255, 255], step / 20));

        if (contrastRatio(parseHex(text)!, bg) >= AA_TEXT_RATIO) {
          break;
        }
      }

      return {
        color: text,
        background,
        borderColor: toHex(mix(surface, rgb, 0.4)),
      };
    }
  }

  const background = tintOnWhite(color, CATEGORY_BACKGROUND_ALPHA);

  return {
    color: readableTextColor(color, background),
    background: `${color}14`,
    borderColor: `${color}40`,
  };
}
