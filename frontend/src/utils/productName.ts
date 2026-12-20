/**
 * Olist'ten aktarılan ürünlerin adı "Kategori · 6 haneli kod" biçimindedir (ör. "Ayakkabı · 002159").
 * Ayraç olarak tire de kabul edilir ("Ayakkabı - 002159").
 */
const CODED_NAME = /^(.+?)\s+[·-]\s+([0-9A-F]{6})$/;

/**
 * Mağaza ekranlarında gösterilecek ürün adı: kodlu adlar "Ayakkabı (ürün 002159)" biçiminde okunur.
 * Yalnızca görünüm içindir; veritabanındaki ad, arama ve sipariş kayıtları gerçek adı kullanır.
 */
export function displayProductName(name: string): string {
  const match = CODED_NAME.exec(name.trim());
  return match ? `${match[1]} (ürün ${match[2]})` : name;
}
