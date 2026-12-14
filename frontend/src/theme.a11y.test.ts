import { colors, darkColors } from '@/theme';
import { contrastRatio, parseHex } from '@/utils/contrast';

describe('Dark theme contrast', () => {
  it.each([
    ['Ana metin', '#F1F5F9', '#1E293B'],
    ['İkincil metin', '#CBD5E1', '#1E293B'],
    ['Soluk metin', '#94A3B8', '#1E293B'],
    ['Sayfa metni', '#F1F5F9', '#0F172A'],
    ['Bağlantılar', darkColors.primaryText, '#1E293B'],
    ['Bağlantı (üzerine gelince)', darkColors.primaryTextHover, '#1E293B'],
    ['Kritik stok', '#FCA5A5', '#1E293B'],
    ['Başarılı işlem', '#6EE7B7', '#1E293B'],
    ['Uyarı metni', '#FCD34D', '#1E293B'],
    ['Ana düğme', '#FFFFFF', darkColors.primary],
    ['Ana düğme (üzerine gelince)', '#FFFFFF', darkColors.primaryHover],
    ['Ana düğme (basılı)', '#FFFFFF', darkColors.primaryActive],
    ['Seçili menü', darkColors.primaryText, darkColors.primarySoft],
    ['Tablo başlığı', '#CBD5E1', '#253449'],
    ['İptal etiketi', '#FCA5A5', '#450A0A'],
    ['Stokta yazısı', '#6EE7B7', '#1E293B'],
    ['Az stok yazısı', '#FCD34D', '#1E293B'],
    ['Stokta yok yazısı', '#94A3B8', '#1E293B'],
  ])('%s meets WCAG AA contrast', (_, foreground, background) => {
    expect(contrastRatio(parseHex(foreground)!, parseHex(background)!)).toBeGreaterThanOrEqual(4.5);
  });
});

describe('Light theme brand contrast', () => {
  it.each([
    ['Ana düğme', '#FFFFFF', colors.primary],
    ['Ana düğme (üzerine gelince)', '#FFFFFF', colors.primaryHover],
    ['Ana düğme (basılı)', '#FFFFFF', colors.primaryActive],
    ['Bağlantı, beyaz zemin', colors.primary, colors.surface],
    ['Bağlantı, sayfa zemini', colors.primary, colors.pageBg],
    ['Seçili menü', colors.primary, colors.primarySoft],
    ['Kullanıcı avatarı', colors.primaryActive, '#F3E2D3'],
  ])('%s meets WCAG AA contrast', (_, foreground, background) => {
    expect(contrastRatio(parseHex(foreground)!, parseHex(background)!)).toBeGreaterThanOrEqual(4.5);
  });
});
