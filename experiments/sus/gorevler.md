# Görev senaryoları

Görevler gereksinim belgesindeki senaryolardan türetilmiştir. Gözlemci her görevi sırayla okur; katılımcıya ekranın neresinde ne olduğu söylenmez.

## Müşteri (yaklaşık 10 dakika)

| No | Görev | Başarı ölçütü |
|---|---|---|
| M1 | Kendinize bir hesap oluşturun. Gözlemci kayıt bilgilerini verir (aşağıda). | Kayıt tamamlanır ve giriş ekranına dönülür |
| M2 | Oluşturduğunuz hesapla giriş yapın. | Ürünler sayfası açılır |
| M3 | Ofis Malzemeleri kategorisindeki A4 fotokopi kağıdını bulun. | Ürün detayı açılır |
| M4 | Bu üründen 2 adet sepete ekleyin. | Sepet rozeti 2 gösterir |
| M5 | Kapıda ödeme ile siparişinizi tamamlayın. | "Siparişiniz alındı" görünür |
| M6 | Verdiğiniz siparişi iptal edin. | Sipariş "İptal" durumuna geçer |

M1 için kayıt bilgileri: katılımcı gerçek adını ya da e-postasını girmez. Gözlemci şu uydurma kimliği söyler (K01 yerine katılımcının kodu):

- Ad Soyad: `K01 Test`
- E-posta: `k01@example.com`
- Şifre: gözlemcinin oturumda söylediği şifre (ör. `Deneme2026`; en az 8 karakter, büyük harf, küçük harf ve rakam)
- Telefon ve davet kodu boş bırakılır.

## Depo personeli (yaklaşık 8 dakika)

Hesap: depo personeli rolünde bir hesap.

| No | Görev | Başarı ölçütü |
|---|---|---|
| D1 | YDK-0001 kodlu ürünü bulun. | Ürün listede görünür ya da stok penceresi açılır |
| D2 | Bu ürüne tedarikçiden gelen 20 adetlik girişi kaydedin. | Stok 20 artar |
| D3 | Kritik stokta kaç ürün olduğunu söyleyin. | Doğru sayı söylenir |
| D4 | Hazırlanmakta olan bir siparişi kargoya verin. Takip numarası olarak TEST-12345 girin. | Sipariş "Kargolandı" olur |

D3 için beklenen yanıt (gözlemci için): Kritik stok, stoğu 0'dan büyük ve kritik eşiğin altında olan üründür (`0 < stok < eşik`); stoğu 0 olan ürün kritik sayılmaz. Seed verisiyle (`--with-orders`, Olist verisi aktarılmamış) başlangıçta kritik ürünler Kablosuz Mouse (ELK-0001, stok 3, eşik 10), Logitech MX Master 3S (ELK-0002, stok 1, eşik 5) ve USB-C Hub Multiport (YDK-0001, stok 1, eşik 10) olmak üzere 3'tür. D2'deki 20 adetlik girişten sonra YDK-0001'in stoğu 21 olur ve listeden çıkar; D3'te beklenen yanıt **2**'dir. Laptop Şarj Adaptörü (YDK-0002, stok 0) tükenmiştir, kritik sayılmaz. Veritabanında başka veri varsa (ör. Olist) sayıyı oturumdan önce "Kritik Stok" sayfasından not edin; YDK-0001 listedeyse D2'den sonra 1 eksilir.

## Yönetici (yaklaşık 10 dakika)

Hesap: yönetici rolünde bir hesap. Oturumdan önce stoğu yetmeyen bir sipariş ve stoğu yeten bir sipariş "Onay Bekliyor" durumunda hazırlanır.

### Oturum öncesi hazırlık

Seed verisinde zaten bir "Onay Bekliyor" sipariş vardır ("[Demo] Onay bekleyen yeni sipariş": A4 Fotokopi Kağıdı OFS-0002 × 4, Kablosuz Mouse ELK-0001 × 1). Stoğu yettiği için bırakılırsa Y1'in iki doğru yanıtı olur. Demo sıfırlamasından sonra, katılımcı gelmeden yönetici hesabıyla:

1. "Siparişler" sayfasında bu seed siparişini iptal edin (onay bekleyen siparişin iptali stoğu değiştirmez). Onaylamak da olur, ama o zaman bir "Hazırlanıyor" sipariş daha eklenir ve Kablosuz Mouse stoğu 2'ye düşer.
2. "Yeni Sipariş" (`/orders/new`) sayfasında demo müşteri Can Demir adına iki sipariş oluşturun ("Siparişi Oluştur"); ikisi de "Onay Bekliyor" durumunda açılır:
   - **Stoğu yeten (Y1):** A4 Fotokopi Kağıdı (500 yaprak), OFS-0002 × 2 (seed sonrası stok 94).
   - **Stoğu yetmeyen (Y2):** Laptop Şarj Adaptörü 65W, YDK-0002 × 1 (seed stoğu 0). Sayfa "Stokta 0 var" uyarısı gösterir ama siparişi oluşturur; stok onayda denetlenir.
3. "Siparişler" sayfasında "Onay Bekliyor" durumunda yalnızca bu iki siparişin olduğunu kontrol edin.

Y2'de katılımcı YDK-0002'ye en az 1 adet stok girişi yapıp siparişi onaylamalıdır.

| No | Görev | Başarı ölçütü |
|---|---|---|
| Y1 | Onay bekleyen siparişlerden stoğu yeten siparişi onaylayın. | Sipariş "Hazırlanıyor" olur |
| Y2 | Diğer siparişi onaylamayı deneyin; onaylanamıyorsa nedenini bulun ve sorunu çözüp onaylayın. | Eksik ürüne stok girişi yapılır ve sipariş onaylanır |
| Y3 | Stoğu minimumun altına düşmüş ürünleri listeleyin. | Kritik stok sayfası açılır |
| Y4 | Bu ayın satış raporunu kategori bazında Excel olarak indirin. | Excel dosyası iner |

## Gözlem formu (her görev için)

| Alan | Açıklama |
|---|---|
| Katılımcı kodu | K01, K02 … |
| Rol | musteri / depo / yonetici |
| Görev | M1 … Y4 |
| Tamamlandı | evet / hayır |
| Süre (sn) | görev okunduktan bitene kadar |
| Hata / tereddüt | kısa not |
