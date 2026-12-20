import { displayProductName } from './productName';

describe('displayProductName', () => {
  it('rewrites coded Olist names with the middle dot separator', () => {
    expect(displayProductName('Ayakkabı · 002159')).toBe('Ayakkabı (ürün 002159)');
    expect(displayProductName('Evcil Hayvan · FF4C53')).toBe('Evcil Hayvan (ürün FF4C53)');
    expect(displayProductName('Mutfak ve Bahçe Mobilyası · 51E88D')).toBe('Mutfak ve Bahçe Mobilyası (ürün 51E88D)');
  });

  it('accepts a hyphen as the separator', () => {
    expect(displayProductName('Ayakkabı - 002159')).toBe('Ayakkabı (ürün 002159)');
  });

  it('leaves ordinary names unchanged', () => {
    for (const name of [
      'Kablosuz Mouse',
      '27 inç Monitör',
      'A4 Fotokopi Kağıdı (500 yaprak)',
      'Deney ürünü 4b376098',
      'Laptop Şarj Adaptörü 65W',
      'USB-C Hub Multiport',
      'Kablo - 1234567',
      'Kalem · abcdef',
    ]) {
      expect(displayProductName(name)).toBe(name);
    }
  });
});
