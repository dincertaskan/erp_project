import { contrastRatio, parseHex } from '@/utils/contrast';

describe('Dark theme contrast', () => {
  it.each([
    ['Ana metin', '#F1F5F9', '#1E293B'],
    ['İkincil metin', '#CBD5E1', '#1E293B'],
    ['Soluk metin', '#94A3B8', '#1E293B'],
    ['Sayfa metni', '#F1F5F9', '#0F172A'],
    ['Bağlantılar', '#93C5FD', '#1E293B'],
    ['Kritik stok', '#FCA5A5', '#1E293B'],
    ['Başarılı işlem', '#6EE7B7', '#1E293B'],
    ['Uyarı metni', '#FCD34D', '#1E293B'],
    ['Ana düğme', '#0F172A', '#93C5FD'],
    ['Seçili menü', '#93C5FD', '#1E3A5F'],
    ['Tablo başlığı', '#CBD5E1', '#253449'],
    ['İptal etiketi', '#FCA5A5', '#450A0A'],
    ['Stokta yazısı', '#6EE7B7', '#1E293B'],
    ['Az stok yazısı', '#FCD34D', '#1E293B'],
    ['Stokta yok yazısı', '#94A3B8', '#1E293B'],
  ])('%s meets WCAG AA contrast', (_, foreground, background) => {
    expect(contrastRatio(parseHex(foreground)!, parseHex(background)!)).toBeGreaterThanOrEqual(4.5);
  });
});
