import { colors, darkColors } from '@/theme';
import { contrastRatio, parseHex } from '@/utils/contrast';

const d = darkColors;

describe('Dark theme contrast', () => {
  it.each([
    ['Ana metin, kart', d.text, d.surface],
    ['Ana metin, sayfa', d.text, d.pageBg],
    ['Ana metin, açılır menü', d.text, d.elevated],
    ['İkincil metin, kart', d.textSecondary, d.surface],
    ['İkincil metin, sayfa', d.textSecondary, d.pageBg],
    ['Soluk / devre dışı metin, kart', d.textSubtle, d.surface],
    ['Soluk metin, sayfa', d.textSubtle, d.pageBg],
    ['Soluk metin, açılır menü', d.textSubtle, d.elevated],
    ['Soluk metin, satır üzerine gelince', d.textSubtle, d.surfaceHover],
    ['Soluk metin, seçili satır', d.textSubtle, d.primarySoft],
    ['Bağlantılar, kart', d.primaryText, d.surface],
    ['Bağlantılar, sayfa', d.primaryText, d.pageBg],
    ['Bağlantı (üzerine gelince)', d.primaryTextHover, d.surface],
    ['Bağlantı (basılı)', d.primaryTextActive, d.surface],
    ['Kritik stok', '#FCA5A5', d.surface],
    ['Başarılı işlem', '#6EE7B7', d.surface],
    ['Uyarı metni', '#FCD34D', d.surface],
    ['Ana düğme', '#FFFFFF', d.primary],
    ['Ana düğme (üzerine gelince)', '#FFFFFF', d.primaryHover],
    ['Ana düğme (basılı)', '#FFFFFF', d.primaryActive],
    ['Seçili menü', d.primaryText, d.primarySoft],
    ['Tablo başlığı', d.textSecondary, d.elevated],
    ['Grafik çizgisi ve etiketleri', d.primaryText, d.surface],
    ['Gri durum etiketi', '#D3D8DE', '#3B4148'],
    ['İptal etiketi', '#FCA5A5', '#450A0A'],
    ['Giriş paneli üst yazısı', '#ECC291', '#3A414A'],
    ['Giriş paneli ikincil metni', d.textSecondary, '#3A414A'],
    ['Stokta yazısı', '#6EE7B7', d.surface],
    ['Az stok yazısı', '#FCD34D', d.surface],
    ['Stokta yok yazısı', '#A0A7B0', d.surface],
  ])('%s meets WCAG AA contrast', (_, foreground, background) => {
    expect(contrastRatio(parseHex(foreground)!, parseHex(background)!)).toBeGreaterThanOrEqual(4.5);
  });

  it.each([
    ['Giriş alanı kenarı, kart', d.borderStrong, d.surface],
    ['Giriş alanı kenarı, açılır menü', d.borderStrong, d.elevated],
    ['Birincil renk (onay kutusu), kart', d.primary, d.surface],
  ])('%s meets the 3:1 non-text contrast', (_, foreground, background) => {
    expect(contrastRatio(parseHex(foreground)!, parseHex(background)!)).toBeGreaterThanOrEqual(3);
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
