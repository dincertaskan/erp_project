# Kullanıcı Kılavuzu

Bu kılavuz Amberp'in üç rolü için ekranları ve sık yapılan işlemleri adım adım anlatır: Müşteri, Depo Personeli ve Yönetici. Metindeki tırnak içindeki adlar arayüzdeki buton, menü ve alan adlarıdır.

Ekran görüntüleri `scripts/ekran-goruntuleri.mjs` betiğiyle, `python -m app.seed --with-orders` ve tarihleri bugüne kaydırılmış Olist verisiyle (`python -m app.olist --shift-to-today`) kurulmuş bir demo ortamında alınmıştır. Satın alma, stok sayımı, stok önerisi ve bildirim ekranları için bu veriye örnek tedarikçi, satın alma siparişi ve sayım eklenmiş; talep tahminleri (`python -m app.forecasts`), birlikte alınan ürün kuralları (`python -m app.associations`) ve geciken satın alma bildirimleri (`python -m app.notifications`) üretilmiştir. Tutar ve adetler ortama göre farklı olabilir.

Demo hesapları için `README.md` dosyasındaki "Demo hesaplar" tablosuna bakın.

## İçindekiler

- [Ortak işlemler](#ortak-işlemler): [Ekran düzeni](#ekran-düzeni), [Bildirimler](#bildirimler), [Görünüm: açık ve koyu tema](#görünüm-açık-ve-koyu-tema), [Giriş ve çıkış](#giriş-ve-çıkış), [Profil ve şifre](#profil-ve-şifre)
- [Müşteri](#müşteri): [Kayıt olma](#kayıt-olma), [Ürün bulma](#ürün-bulma), [Stoğa gelince haber alma](#stoğa-gelince-haber-alma), [Sipariş verme](#sipariş-verme), [Siparişleri izleme ve iptal](#siparişleri-izleme-ve-iptal)
- [Depo Personeli](#depo-personeli): [Stok girişi ve çıkışı](#stok-girişi-ve-çıkışı), [Barkodla ürün bulma](#barkodla-ürün-bulma), [Stok hareketlerini inceleme](#stok-hareketlerini-inceleme), [Kritik stok](#kritik-stok), [Stok sayımı](#stok-sayımı), [Satın alma siparişini teslim alma](#satın-alma-siparişini-teslim-alma), [Siparişleri kargolama](#siparişleri-kargolama), [ERP Asistanı](#erp-asistanı)
- [Yönetici](#yönetici): [Genel Bakış](#genel-bakış), [Ürün ve kategori yönetimi](#ürün-ve-kategori-yönetimi), [Tedarikçiler ve satın alma](#tedarikçiler-ve-satın-alma), [Stok önerileri](#stok-önerileri), [Sipariş onaylama](#sipariş-onaylama), [Yetersiz stoğu çözme](#yetersiz-stoğu-çözme), [Müşteri adına sipariş](#müşteri-adına-sipariş), [Müşteriler](#müşteriler), [Raporlar ve Excel'e aktarma](#raporlar-ve-excele-aktarma), [Kullanıcı rolü atama](#kullanıcı-rolü-atama), [İşlem geçmişi](#i̇şlem-geçmişi), [Asistanda yöneticiye açık sorular](#asistanda-yöneticiye-açık-sorular)

## Ortak işlemler

### Ekran düzeni

- **Yönetim paneli (Yönetici ve Depo Personeli):** üstte logo ve sağ üstte kullanıcı düğmesi, solda gruplu menü vardır. Menü "Genel", "Katalog", "Stok", "Satın Alma", "Satış" ve "Yönetim" başlıklı gruplara ayrılır; her rol yalnızca yetkili olduğu sayfaları görür, boş kalan grup gösterilmez. Grup adları role göre değişebilir: siparişler Yöneticide "Satış", Depo Personelinde "Sevkiyat" grubundadır. Grup başlığına tıklayınca grup kapanır, yeniden tıklayınca açılır. Açık olan sayfa menüde vurgulanır.
- **Bildirim zili (Yönetici ve Depo Personeli):** kullanıcı düğmesinin solundadır; ayrıntılar için "Bildirimler" bölümüne bakın.
- **Dar ekranda (telefon, tablet):** sol menü gizlenir. Sol üstteki "Menüyü aç" düğmesi (üç çizgi simgesi) aynı menüyü soldan açılan bir panelde gösterir; bir sayfa seçilince panel kapanır.
- **Mağaza (Müşteri):** sol menü yoktur. Üst çubukta "Ürünler" ve "Siparişlerim" bağlantıları, sepet simgesi ve kullanıcı düğmesi bulunur.
- **Kullanıcı düğmesi:** sağ üstte adınızın baş harflerini gösteren yuvarlak simge, adınız ve rolünüzdür (dar ekranda yalnızca baş harfler görünür). Tıklayınca "Profilim", "Şifre Değiştir", "Görünüm" ve "Çıkış Yap" seçenekleri açılır.

### Bildirimler

Yönetici ve Depo Personeli, yönetim panelinin sağ üstündeki zil simgesiyle bildirimleri görür.

1. Okunmamış bildirim sayısı zilin üzerindeki rozette görünür ve dakikada bir yenilenir.
2. Zile tıklayınca "Bildirimler" penceresinde son 10 bildirim açılır; okunmamışlar vurgulu gösterilir. Her bildirimde başlık, açıklama, tür ve ne kadar önce oluştuğu yazar.
3. Bir bildirime tıklayınca bildirim okundu sayılır ve ilgili sayfa (ürün, satın alma siparişi ya da stok önerileri) açılır. "Tümünü okundu işaretle" hepsini okundu yapar.

Bildirim türleri:

| Tür | Ne zaman gelir | Kime |
|---|---|---|
| Kritik Stok | Bir stok hareketi ürünü kritik eşiğin altına indirdiğinde. Ürün yeniden eşiğe çıkınca bildirim kendiliğinden okundu sayılır. | Yönetici, Depo Personeli |
| Geciken Satın Alma | Beklenen teslim tarihi geçen ve hâlâ teslim beklenen satın alma siparişi için, sipariş başına bir kez. Bu bildirimler anında değil, zamanlanmış görev olarak çalıştırılan `python -m app.notifications` komutu (ör. her sabah) çalıştığında üretilir. | Yönetici, Depo Personeli |
| Onay Bekleyen Öneri | "Öneri Üret" yeni öneri oluşturduğunda, her üretim için tek özet bildirim, ör. "7 yeni stok önerisi onay bekliyor". Yeni öneri oluşmazsa bildirim gelmez. | Yalnızca Yönetici |

Aynı ürün için okunmamış bir kritik stok bildirimi varken yenisi gelmez. Öneri bildirimi ise her yeni üretimde ayrıca gelir.

![Bildirimler penceresi](images/29-depo-bildirimler.jpg)

### Görünüm: açık ve koyu tema

Uygulamayı açık ya da koyu renklerle kullanabilirsiniz; tercih her rol için aynı şekilde çalışır.

1. Sağ üstteki kullanıcı düğmesine tıklayın ve "Görünüm" seçeneğinin üzerine gelin.
2. "Açık", "Koyu" ya da "Sistem" seçin. Seçili olan ✓ işaretiyle gösterilir.

"Sistem" (varsayılan) cihazınızın açık/koyu ayarını izler; cihaz ayarı değişince uygulama da kendiliğinden değişir. Tercih bu tarayıcıda saklanır, başka cihazda yeniden seçilmesi gerekir.

![Koyu temada Genel Bakış](images/46-koyu-tema.jpg)

### Giriş ve çıkış

1. Uygulama adresini açın (yerelde http://localhost:5173). "Hesabınıza giriş yapın" ekranı gelir.
2. "E-posta" ve "Şifre" alanlarını doldurup "Giriş Yap" butonuna basın.
3. Rolünüze göre açılış sayfasına yönlendirilirsiniz: Müşteri mağazadaki "Ürünler" sayfasına, Depo Personeli "Stok İşlemleri" sayfasına, Yönetici "Genel Bakış" sayfasına.
4. Çıkmak için sağ üstteki kullanıcı düğmesine tıklayıp "Çıkış Yap" seçin. Çıkış, hesabınızın açık olduğu tüm cihazlardaki oturumları kapatır; diğer cihazlarda bir sonraki işlemde giriş ekranına dönülür.

Arka arkaya çok sayıda hatalı deneme yapılırsa giriş bir süre engellenir ve kaç dakika sonra tekrar denenebileceği gösterilir. Oturum süresi dolduğunda "Oturumunuzun süresi doldu" uyarısıyla giriş ekranına dönülür.

![Giriş ekranı](images/01-giris.jpg)

### Profil ve şifre

- Kullanıcı düğmesinden "Profilim" ile "Kişisel Bilgiler" (ad soyad; müşteride ayrıca telefon, firma, şehir ve teslimat adresi) güncellenir ve "Kaydet" ile saklanır.
- "Şifre Değiştir" ekranında "Mevcut Şifre", "Yeni Şifre" ve "Yeni Şifre Tekrarı" girilip "Şifreyi Güncelle" butonuna basılır. Kullandığınız cihazda oturumunuz sürer; diğer cihazlardaki oturumlarınız kapatılır. Aynı cihazdan (IP adresinden) aynı hesap için 5 hatalı deneme yapılırsa (girişte yanlış şifre ya da burada yanlış "Mevcut Şifre"; ikisi birlikte sayılır) hem giriş hem şifre değiştirme 15 dakika engellenir ve ekranda kaç dakika sonra tekrar denenebileceği gösterilir.

![Profil ekranı](images/42-profil.jpg)

## Müşteri

Üst çubuk: "Ürünler" (katalog), "Siparişlerim" ve sepet simgesi. Sepetteki ürün sayısı simgenin üzerinde rozetle gösterilir.

### Kayıt olma

1. Giriş ekranında "Kayıt Ol" bağlantısına tıklayın.
2. "Ad Soyad", "E-posta", isteğe bağlı "Telefon (isteğe bağlı)", "Şifre" ve "Şifre Tekrarı" alanlarını doldurun. Mağaza sizin için daha önce müşteri kaydı açtıysa size iletilen kodu "Davet kodu (isteğe bağlı)" alanına girin; hesabınız bu kayda bağlanır ve önceki siparişlerinizi "Siparişlerim"de görürsünüz.
3. "Şifre" alanının altında şifre kuralları listelenir. Yazmaya başlamadan önce her kuralın yanında gri bir nokta vardır; yazdıkça sağlanan kural yeşil tikle işaretlenir, sağlanmayan kural gri kalır. Formu göndermeye çalıştığınızda sağlanmayan kurallar kırmızı çarpıyla gösterilir. "Şifre" ve "Şifre Tekrarı" alanlarının sağındaki göz simgesine basınca yazdığınız şifre görünür; yeniden basınca gizlenir.
4. "Demo sistem olduğunu biliyorum, gerçek kişisel veri girmeyeceğim." kutusunu işaretleyip "Hesap Oluştur" butonuna basın. Kutu işaretli değilse hemen altında kırmızı bir uyarı çıkar.
5. "Hesabınız oluşturuldu" mesajıyla giriş ekranına dönülür; yeni hesapla giriş yapın.

Kayıt formundan açılan hesaplar her zaman Müşteri rolündedir. E-postanıza ait bir müşteri kaydı varsa davet kodu girmeden kayıt olamazsınız; kodunuz yoksa ya da "Davet kodu geçersiz ya da süresi dolmuş." uyarısı alırsanız mağazadan yeni kod isteyin.

![Kayıt ekranı](images/02-kayit.jpg)

![Kayıt formunda şifre kuralları yazarken işaretleniyor](images/03-kayit-sifre-kurallari.jpg)

![Göz simgesiyle şifre gösteriliyor](images/04-kayit-sifre-goster.jpg)

### Ürün bulma

- Katalogda "Ürün ara" kutusuyla arama yapılır.
- "Filtrele" bölümünde "Kategoriler", "Fiyat Aralığı" ve "Yalnızca stokta olanlar" seçenekleri vardır; "Filtreleri Temizle" tüm filtreleri kaldırır. Kategori listesinde önce en çok ürünü olan 8 kategori görünür; "Tüm kategoriler (N)" bağlantısı hepsini açar. Listenin üstündeki "Kategori ara" kutusuyla kategori adı aranabilir; seçili kategori her zaman görünür kalır.
- Olist veri setinden gelen ürünlerin adları kodludur; mağazada "Ayakkabı · 002159" gibi bir ad "Ayakkabı (ürün 002159)" olarak gösterilir.
- "Sıralama" listesi: "Önerilen", "En yeni", "Fiyat (artan)", "Fiyat (azalan)", "Ada göre".
- Ürün kartında stok durumu "Stokta", "Son 3 ürün" gibi az kalan adet ya da "Stokta Yok" olarak yazılır. Stokta olmayan ürün sepete eklenemez; ürün detayında buton "Stokta Yok" olur. Sepetteki adet mevcut stoğa ulaştıysa kart butonu "Stok Sınırında" olarak görünür.

- Ürün detayında "Bunu alanlar bunları da aldı" bölümü, bu ürünü alan müşterilerin sık birlikte aldığı ürünleri gösterir ("Sık birlikte alınıyor"). Yeterli sipariş verisi olmayan ürünlerde öneriler benzer kategorilerden gelir ("Benzer kategoriden"). Yalnızca stokta olan ürünler önerilir; burada gösterilen ürünler altındaki "Aynı kategoriden ürünler" listesinde tekrar edilmez.

![Ürün kataloğu](images/10-musteri-katalog.jpg)

![Ürün detayı](images/11-musteri-urun-detayi.jpg)

### Stoğa gelince haber alma

Stokta olmayan bir ürünü bekliyorsanız ürün geldiğinde haberdar olmak için talep bırakın.

1. Stokta olmayan ürünün detay sayfasında isterseniz "Adet" kutusuna kaç adet istediğinizi yazın (boş bırakılırsa 1 adet).
2. "Stoğa gelince haber ver" butonuna basın. "Talebiniz alındı. Ürün stoğa girince size haber vereceğiz." mesajı görünür; buton "Talebiniz alındı" olur ve kaç adet için haber verileceği yazar.
3. Vazgeçerseniz "Talebi geri al" bağlantısına tıklayın.

Her ürün için tek açık talebiniz olabilir. Ürün stoğa girdiğinde "Ürünler" ve "Siparişlerim" sayfalarının üstünde "Beklediğiniz N ürün stoğa girdi" bildirimi ve ürünlerin bağlantıları görünür; bildirimi kapatınca bir daha gösterilmez. Yönetici ve Depo Personeli bekleyen talepleri ürün detayındaki "Bekleyen Talep" kartında görür.

![Stoğa gelince haber ver](images/15-musteri-stoga-gelince-haber-ver.jpg)

### Sipariş verme

1. Ürün kartında ya da ürün detayında "Sepete Ekle" butonuna basın. Detay sayfasında "Adet" seçilebilir; "Sepete Git" ile sepete geçilir.
2. Sepet sayfasında adetleri düzenleyin. "Sipariş Özeti" kartında "Ara toplam", "Kargo" ve "Genel toplam" görünür.
3. "Teslimat Adresi" ve "Ödeme Yöntemi" (Kredi Kartı, Havale/EFT, Kapıda Ödeme) alanlarını doldurun; isterseniz "Not (isteğe bağlı)" ekleyin.
4. "Siparişi Tamamla" butonuna basın. "Siparişiniz alındı!" şeridiyle sipariş detayı açılır. Sipariş "Onay Bekliyor" durumundadır ve yönetici onayından sonra hazırlanır.

Sepet tarayıcıda tutulur. Bu arada fiyat, satış durumu ya da stok değiştiyse "Sepetinizdeki bazı ürünler değişti." uyarısı çıkar; işaretli satırları kontrol edip "Güncelle" butonuyla güncel değerlerle devam edin. Sepeti tümüyle silmek için "Sepeti Boşalt" kullanılır.

![Sepet ve sipariş özeti](images/12-musteri-sepet.jpg)

![Sepete eklendi bildirimi](images/16-musteri-sepete-eklendi.jpg)

![Siparişiniz alındı ekranı](images/17-musteri-siparis-alindi.jpg)

### Siparişleri izleme ve iptal

1. "Siparişlerim" sayfasında siparişler "Tümü", "Devam Eden", "Tamamlanan" ve "İptal" sekmelerinde listelenir; "Sipariş kodu" ile arama yapılabilir.
2. "Detay" ile siparişin ürünleri, teslimat adresi ve durumu görülür. Kargolanan siparişte "Kargo" kartında kargo firması, "Takip Numarası" ve "Tahmini Teslim" aralığı (kargo tarihinden sonraki 1–3 iş günü; hafta sonu sayılmaz) görünür. Numara henüz girilmediyse "Takip numarası girilmemiş" yazar.
3. Yalnızca "Onay Bekliyor" durumundaki sipariş iptal edilebilir. "İptal Et" butonu hem "Siparişlerim" listesindeki satırda hem sipariş detay sayfasında bulunur; butona basınca açılan pencerede "İptal Et" ile onaylayın ("Vazgeç" pencereyi kapatır). Onaylanmış sipariş müşteri tarafından iptal edilemez.

![Siparişlerim](images/13-musteri-siparislerim.jpg)

![Sipariş iptal onay penceresi](images/18-musteri-iptal-onayi.jpg)

![Müşterinin sipariş detayı](images/14-musteri-siparis-detayi.jpg)

## Depo Personeli

Sol menü grupları: "Genel" ("ERP Asistanı"), "Katalog" ("Ürünler"), "Stok" ("Stok İşlemleri", "Stok Hareketleri", "Kritik Stok", "Stok Sayımı"), "Satın Alma" ("Satın Alma Siparişleri", "Tedarikçiler") ve "Sevkiyat" ("Siparişler"). Girişten sonra "Stok İşlemleri" sayfası açılır. Kritik stoktaki ürün sayısı menüde "Kritik Stok" yanında rozetle gösterilir.

### Stok girişi ve çıkışı

Tedarikçiden gelen mal "Satın Alma Siparişleri" sayfasından teslim alınır (bkz. "Satın alma siparişini teslim alma"). Doğrudan stok girişi sayım farkı, iade ya da kayıt dışı gelen ürün gibi istisnai durumlar içindir.

1. "Stok" grubundan "Stok İşlemleri" sayfasını açın. Üstte "Aktif Ürün", "Kritik Stok" ve "Bugünkü Hareket" sayıları yer alır.
2. Ürünü "Ürün adı veya ürün kodu (SKU) ile arayın" kutusuyla bulun; gerekirse "Kategori" ve "Stok durumu" ile süzün.
3. Satırdaki "Giriş" ya da "Çıkış" butonuna basın. "Stok Girişi" ya da "Stok Çıkışı" penceresi açılır.
4. "İşlem Türü"nü seçin ve gelen ya da çıkan adedi yazın; alanın adı girişte "Gelen adet", çıkışta "Çıkan adet" olur. Buraya yeni toplamı değil, değişen adedi yazın. Pencerede kayıttan sonraki stok her zaman önizlenir (ör. "Kayıttan sonra stok: 413 adetten 414 adede çıkacak"). Ürünün bekleyen bir satın alma siparişi varsa pencerede bilgi kutusu ve siparişe giden bağlantı görünür; tedarikçiden gelen malı o siparişten teslim almanız önerilir, doğrudan giriş yine yapılabilir. "Açıklama" girişte isteğe bağlı, çıkışta zorunludur (ör. sayım farkı, fire).
5. "Kaydet" ile işlemi tamamlayın. İşlem sonucunda ürün kritik stoka düşecekse pencerede "İşlem sonrası ürün kritik stoka düşecek.", stok 0'a inecekse "İşlem sonrası ürün tükenecek." uyarısı görünür.

Mevcut stoktan fazla çıkış yapılamaz; bu durumda "Yetersiz stok. Mevcut: ..." hatası gösterilir. Aynı işlem ürün detayındaki "Stok Girişi/Çıkışı" butonuyla da yapılabilir. Satırın sonundaki "⋯" menüsündeki "Hareket geçmişi" ürünün hareket geçmişini açar.

![Stok işlemleri](images/20-depo-stok-islemleri.jpg)

![Stok işlemi penceresi](images/21-depo-stok-giris-cikis.jpg)

![Stok girişi kaydedildikten sonra çıkan bildirim](images/51-depo-stok-girisi-kaydedildi.jpg)

### Barkodla ürün bulma

"Stok İşlemleri" sayfasında ürünü barkoduyla ya da SKU'suyla hızlıca bulabilirsiniz. Arama kutusu ürün adında ya da SKU'da eşleşen ürünleri bulur; barkodla bulmak için barkod etiketlerinde SKU kodu bulunmalıdır.

- **USB ya da el tipi barkod okuyucu:** sayfa açıldığında imleç arama kutusundadır. Etiketi okutun; okuyucu kodu yazıp Enter'a basar. Tek bir ürün eşleşirse "Stok Girişi" penceresi doğrudan açılır. Birden fazla ürün eşleşirse liste süzülür, ürünü satırdan seçin.
- **Kamera (telefon, tablet, dizüstü):** arama kutusunun yanındaki "Barkod Tara" butonuna basın. "Kamerayla Barkod / SKU Tara" penceresinde tarayıcı kamera izni ister; izin verin ve barkodu kameraya gösterin (arka kamera tercih edilir). Kod okununca pencere kapanır, kod arama kutusuna yazılır ve tek ürün eşleşirse işlem penceresi açılır. Code 128, Code 39, EAN-13, EAN-8, UPC ve QR kodlar tanınır.
- **Elle giriş:** aynı penceredeki "Barkod / SKU Kodu (manuel veya okuyucu ile)" alanına kodu yazıp "Ara" butonuna ya da Enter'a basın.

Tarayıcı kamerayı ya da kamerayla barkod okumayı desteklemiyorsa, kamera izni verilmediyse ya da kamera açılamazsa pencerede kamera alanı gösterilmez; doğrudan "Barkodu elle yazın" kutusu ve kısa bir açıklama açılır. Kodu bu kutuya yazın ya da arama kutusunu kullanın. Pencere kapanınca kamera da kapanır.

![Barkod tarama penceresi: tarayıcı kamerayla barkod okumayı desteklemediği için kamera alanı yerine "Barkodu elle yazın" kutusu açılmış](images/24-depo-barkod-tara.jpg)

Ekran görüntüsü, tarayıcının kamerayla barkod okumayı desteklemediği durumu gösterir: kamera alanı yoktur, kod "Barkodu elle yazın" kutusuna elle ya da okuyucuyla girilir.

### Stok hareketlerini inceleme

"Stok Hareketleri" sayfasında tüm hareketler "Tarih", "Ürün", "İşlem Türü" (Giriş, Çıkış, Sipariş Çıkışı, İptal İadesi, Sayım Fazlası, Sayım Eksiği), "Miktar", "Önceki Stok", "Yeni Stok", "Yapan" ve "Sipariş" sütunlarıyla listelenir. Tarih aralığı, ürün, işlem türü ve "Sipariş kodu" ile süzüp "Filtrele" butonuna basın.

![Stok hareketleri](images/22-depo-stok-hareketleri.jpg)

### Kritik stok

> **Kısa sözlük**
>
> - **Kritik eşik:** ürün kartında girilen en az stok miktarı. Stoğu bu miktarın altına inen ürün kritik stokta sayılır.
> - **Kritik:** stoğu 0'dan büyük ama kritik eşiğin altında olan ürün.
> - **Tükenenler:** stoğu 0 olan aktif ürünler. Bunlar kritik sayısına girmez, "Kritik Stok" sayfasının "Tükenenler" sekmesinde ayrıca listelenir.
> - **Eksik miktar:** ürünün kritik eşiğe ulaşması için gereken adet (kritik eşik − mevcut stok).

Sistem stok durumunu her ekranda aynı kuralla belirler:

| Durum | Kural |
|---|---|
| Stokta Yok | Stok 0 |
| Kritik | Stok 0'dan büyük ama kritik eşiğin altında (0 < stok < kritik eşik) |
| Yeterli | Stok, kritik eşiğe eşit ya da üstünde |

Kritik eşik ürün kartında girilir. Dinamik yeniden sipariş noktası açıksa ürün kartındaki kritik eşik yerine ürünün satış geçmişinden hesaplanan eşik kullanılır; eşiği hesaplanmamış ürünlerde ürün kartındaki kritik eşik geçerlidir. Bu durumda ürün detayında "Kritik eşik" kartının altında "Satış geçmişine göre hesaplanan eşik" görünür; "Kritik Stok" sayfasındaki "Kritik eşik" sütunu ve "Eksik Miktar" bu eşiğe göredir. Tablolarda "SKU", "Kritik eşik" ve "Eksik Miktar" başlıklarının yanındaki soru işareti simgesinin üzerine gelince ya da simgeye klavyeyle odaklanınca kısa açıklama görünür.

"Genel Bakış"taki "Kritik Stoktaki Ürün" kartı, menüdeki rozet, "Kritik Stok" sayfasının "Kritik" sekmesi, ERP Asistanı ve "Ürünler" sayfasındaki "Kritik" filtresi aynı ürünleri sayar. Rozet sayıyı kısaltmadan gösterir (ör. 495).

1. "Kritik Stok" sayfasının üstündeki açıklama iki sekmeyi anlatır. "Kritik" sekmesi kritik durumdaki aktif ürünleri en kritik olan önce listeler.
2. "Eksik Miktar" ve "Son 30 Gün Satış" sütunları ne kadar giriş gerektiğine karar vermeye yardımcı olur.
3. "Tükenenler" sekmesi stoğu 0 olan aktif ürünleri listeler.
4. Satırdaki "Giriş" butonuyla doğrudan giriş yapın. Liste boşsa "Kritik stokta ürün yok." mesajı görünür.
5. Yönetici, ürünleri soldaki kutucuklarla seçip "Satın Alma Taslağı Oluştur" butonuyla tedarikçiye sipariş taslağı açabilir. Her ürün için eksik miktar (kritik eşik − stok) önerilir; ürünler varsayılan tedarikçilerine göre ayrı taslaklara bölünür. Varsayılan tedarikçisi olmayan ürünler taslağa eklenmez ve pencerede listelenir.

![Kritik stok](images/23-depo-kritik-stok.jpg)

![Kritik Stok sayfasının Tükenenler sekmesi](images/54-depo-kritik-stok-tukenenler.jpg)

### Stok sayımı

Raftaki miktarı sistemdeki stokla karşılaştırmak için sayım yapın.

1. "Stok" grubundan "Stok Sayımı" sayfasını açın ve "Yeni Sayım" butonuna basın. İsterseniz bir not yazın (ör. "A rafı") ve "Sayımı Başlat" ile devam edin.
2. "Sayılan Miktarı Gir" alanında ürünü adı ya da SKU'su ile bulun, raftaki miktarı yazıp "Ekle" butonuna basın. Aynı ürünü yeniden seçerseniz miktarı güncellenir.
3. Tabloda her ürünün "Sistem Stoğu", "Hazırlanan Siparişlerde", "Beklenen", "Sayılan" ve "Fark" değerleri görünür. Onaylanan siparişin stoğu hemen düşülür ama ürün kargoya verilene kadar raftadır; bu yüzden rafta beklenen miktar sistem stoğu ile hazırlanan siparişlerdeki miktarın toplamıdır. Fark, sayılan ile beklenen arasındadır: fazla "+3" yeşil, eksik "−4" kırmızı gösterilir. Sayılan miktarı tablodan da düzeltebilir, ürünü çöp kutusu simgesiyle sayımdan çıkarabilirsiniz.
4. Bitince "Sayımı Tamamla" butonuna basın ve pencereyi onaylayın. Farklar tamamlanma anındaki beklenen miktara göre hesaplanır ve "Sayım düzeltmesi" açıklamasıyla stoğa işlenir; farkı olmayan ürünlerde hareket yazılmaz.

Bir üründe sayılan miktar hazırlanan siparişlerin ihtiyacından azsa sayım tamamlanmaz ve hangi ürünlerin eksik olduğu gösterilir. Bu durumda rafı yeniden sayın ya da ilgili siparişleri kontrol edin.

Sayım açıkken stok değişmez. Tamamlanan sayım değiştirilemez; vazgeçerseniz "Sayımı İptal Et" ile sayımı stoğa dokunmadan kapatın. Sayımdan doğan hareketler "Stok Hareketleri" sayfasında "Sayım Fazlası" ya da "Sayım Eksiği" türüyle görünür.

"Stok Sayımı" sayfasındaki listede her sayımın durumu ("Açık", "Tamamlandı", "İptal"), notu, ürün sayısı, farklı ürün sayısı, başlatan kişi ve tarihleri görünür; "Durum" ile süzülebilir.

![Stok sayımı listesi](images/25-depo-stok-sayimi.jpg)

![Açık sayım](images/26-depo-stok-sayimi-detayi.jpg)

### Satın alma siparişini teslim alma

Tedarikçiden gelen ürünleri stok girişi yerine satın alma siparişi üzerinden alın; böylece hangi siparişle geldiği kayıtlı kalır.

1. "Satın Alma" grubundan "Satın Alma Siparişleri" sayfasını açın. Beklenen tarihi geçen siparişler kırmızı "Gecikti" notuyla görünür; "Geciken" filtresiyle yalnızca bunları listeleyebilirsiniz.
2. Siparişi açıp "Teslim Al" butonuna basın. Pencerede her ürün için gelen miktar kalanın tamamıyla dolu gelir; eksik gelen ürünlerde miktarı düzeltin ya da 0 yazın.
3. "Teslim Al" ile onaylayın. Miktarlar "Satın Alma Girişi" türüyle ve "Satın alma siparişi SAT-…" açıklamasıyla stoğa eklenir. Hepsi geldiyse sipariş "Teslim Alındı", eksik kaldıysa "Kısmen Teslim Alındı" olur; kalanlar geldiğinde yeniden "Teslim Al" deyin.

Tamamen teslim alınmış sipariş tekrar teslim alınamaz. "Tedarikçiler" sayfasında tedarikçilerin iletişim bilgilerini görebilirsiniz.

![Satın alma siparişleri](images/27-depo-satin-alma-siparisleri.jpg)

![Teslim alma penceresi](images/28-depo-satin-alma-teslim-al.jpg)

### Siparişleri kargolama

1. "Siparişler" sayfasında Depo Personeli yalnızca "Hazırlanıyor" ve "Kargolandı" durumundaki siparişleri görür.
2. Hazırlanan siparişte "Kargoya Ver" butonuna basın. Açılan pencerede "Takip Numarası" zorunludur; alanın altındaki ipucu biçimi gösterir (5 ile 40 karakter arası, harf, rakam ve tire; örnek: YK-123456789). "Kargo Firması (isteğe bağlı)" listeden seçilebilir ya da yazılabilir. "Kargoya Ver" ile sipariş "Kargolandı" durumuna geçer; müşteri takip numarasını ve tahmini teslim aralığını sipariş detayında görür.
3. Birden fazla siparişi birlikte kargolamak için "Hazırlanıyor" sekmesinde siparişleri seçip "Toplama Listesi" sayfasını açın ve "Seçilenleri Kargoya Ver" butonuna basın. Pencerede ortak "Kargo Firması" ve her sipariş için "Takip Numarası" girilebilir; numara boş bırakılan siparişler de kargolanır.
4. Takip numarası yanlış girildiyse ya da sonradan eklenecekse "Kargolandı" durumundaki siparişin detayında "Kargo" kartındaki "Düzenle" butonunu kullanın. Düzeltmeler yöneticinin "İşlem Geçmişi" sayfasında "Kargo Bilgisi" olarak görünür.

![Depo personelinin Siparişler sayfası (Sevkiyat menüsü)](images/49-depo-siparisler.jpg)

![Kargoya Ver penceresi](images/50-depo-kargoya-ver.jpg)

Depo Personeli ürün ve kategori ekleyemez, ürün maliyetini göremez.

### ERP Asistanı

ERP Asistanı, stok bilgilerini menülerde gezinmeden Türkçe bir soruyla getirir. Asistan yalnızca bilgi okur; veriyi kendisi değiştirmez. Asistanı Depo Personeli ve Yönetici kullanır; Müşteri hesabıyla asistan kullanılamaz.

1. "Genel" grubundan "ERP Asistanı" sayfasını açın. Sayfa diğer sayfalar gibi sol menüyle birlikte açılır; başka bir sayfaya menüden geçebilirsiniz.
2. Sorunuzu kutuya yazıp "Sor" butonuna ya da Enter'a basın. Hazır sorulardan birine ("Genel stok özeti nedir?", "Kritik stoktaki ürünleri listele" vb.) tıklayarak da sorabilirsiniz.
3. "Yanıt" kartında kısa bir özet, sayısal değerler kartlarda, liste sonuçları tabloda (sayfa başına 8 satır) gösterilir. Sayılar ve tutarlar Türkçe biçimdedir (ör. 32.959 ya da 1.250,00 ₺); tabloda ürün ve kategori gibi kayıtlar adlarıyla, stok durumu ve hareket türü Türkçe karşılıklarıyla yazılır. Kartın başlığındaki etiketler hangi sorgunun çalıştığını ("Stok Özeti", "Kritik Stok", "Stok Hareketleri", "Talep Tahminleri", "Satış Raporu") ve sonucun durumunu ("Tamamlandı", "Onay Gerekli", "Onaylandı") gösterir.

Depo Personelinin sorabileceği konular: genel stok özeti (aktif ürün, kritik ürün, bugünkü hareket sayısı), kritik stoktaki ürünler ve son stok hareketleri. Talep tahmini ve satış raporu soruları yalnızca yöneticiye açıktır; Depo Personeli sorarsa "Bu sorgu için gerekli rol yetkiniz bulunmuyor." kırmızı hata mesajı görünür.

Veri değiştirecek bir istek yazarsanız (ör. "stok girişi yap", "sipariş taslağı oluştur", "tahmin üret") asistan bunu çalıştırmaz; "Bu aksiyon onay gerektirir" uyarısı çıkar. "İşlemi Onayla" butonuna basınca "... onaylandı ancak asistan tarafından çalıştırılmadı. İşlemi ilgili ekrandan tamamlayın." yanıtı görünür; hiçbir işlem çalıştırılmaz, stok ya da sipariş değişmez. Bu işlemleri ilgili sayfadan ("Stok İşlemleri", "Kritik Stok", "Satın Alma Siparişleri") yapın.

![ERP Asistanı yanıtı](images/43-asistan.jpg)

![Onay gerektiren istek](images/48-asistan-onay.jpg)

## Yönetici

Sol menü grupları:

| Grup | Sayfalar |
|---|---|
| Genel | "Genel Bakış", "ERP Asistanı", "Raporlar" |
| Katalog | "Ürünler", "Kategoriler" |
| Stok | "Stok İşlemleri", "Stok Hareketleri", "Kritik Stok", "Stok Önerileri", "Stok Sayımı" |
| Satın Alma | "Satın Alma Siparişleri", "Tedarikçiler" |
| Satış | "Siparişler", "Müşteriler" |
| Yönetim | "Kullanıcılar", "İşlem Geçmişi" |

Girişten sonra "Genel Bakış" sayfası açılır. Yönetici, Depo Personelinin yapabildiği tüm stok işlemlerini de yapabilir.

### Genel Bakış

"Genel" grubundaki "Genel Bakış" sayfasında "Bugünkü Satış", "Bu Ayki Satış", "Onay Bekleyen Sipariş" ve "Kritik Stoktaki Ürün" kartları, "Satış Trendi" grafiği, "En Çok Satan Ürünler", "Kritik Stoktaki Ürünler" ve "Son Siparişler" listeleri yer alır. "Tümünü Gör" bağlantıları ilgili sayfaya gider.

![Genel bakış](images/30-yonetici-dashboard.jpg)

### Ürün ve kategori yönetimi

- "Kategoriler" sayfasında "Yeni Kategori" ile kategori eklenir; satırdaki "Düzenle" ile, satır sonundaki "⋯" menüsündeki "Pasife Al" / "Aktifleştir" ile güncellenir. Pasif kategoriye yeni ürün eklenemez.
- "Ürünler" sayfasında "Yeni Ürün" ile ürün eklenir. Kategori seçilince "SKU (Ürün Kodu)" önerilir; boş bırakılırsa otomatik üretilir. Başlangıç stoğu yalnızca ürün eklenirken girilir, sonraki değişiklikler stok işlemleriyle yapılır.
- Pasife alınan ürünler müşteri kataloğunda görünmez ve siparişe eklenemez.

![Ürün listesi](images/31-yonetici-urunler.jpg)

![Yeni ürün formu](images/32-yonetici-urun-formu.jpg)

![Ürün detayı](images/33-yonetici-urun-detayi.jpg)

![Kategoriler](images/34-yonetici-kategoriler.jpg)

### Tedarikçiler ve satın alma

1. "Satın Alma" grubundan "Tedarikçiler" sayfasında "Yeni Tedarikçi" ile tedarikçi ekleyin (ad zorunlu; yetkili, telefon, e-posta, adres ve not isteğe bağlı). Kullanılmayan tedarikçiyi satır sonundaki "⋯" menüsünden "Pasife Al" ile kapatın; pasif tedarikçiye yeni sipariş verilemez.
2. Ürün formunda "Varsayılan Tedarikçi" ve "Tedarik Süresi (gün)" alanlarını doldurun. Taslaklar bu tedarikçiye açılır; beklenen teslim tarihi sipariş günü + en uzun tedarik süresidir (süre girilmemişse 7 gün).
3. "Satın Alma Siparişleri" sayfasında "Yeni Satın Alma" ile tedarikçi, ürünler, miktar ve isteğe bağlı birim maliyet girerek taslak oluşturun (birim maliyet boşsa ürünün maliyeti kullanılır). Kritik stok sayfasından da taslak oluşturabilirsiniz.
4. Taslağı "Düzenle" ile değiştirebilir, "Siparişi Gönder" ile tedarikçiye verilmiş sayabilirsiniz; gönderilen sipariş düzenlenemez. Gelmeyecek siparişi "İptal Et" ile kapatın; teslim alınmış miktarlar stokta kalır.
5. Sipariş detayında ürünler, teslim alınan ve kalan miktarlar ile "Durum Geçmişi" (kim, ne zaman) görünür. Tedarikçi ve satın alma işlemleri "İşlem Geçmişi" sayfasına da yazılır.

"Tedarikçiler" listesinde "Ürün" sütunu, tedarikçiyi varsayılan tedarikçi olarak kullanan ürün sayısıdır. "Satın Alma Siparişleri" listesi "Sipariş Kodu" ve "Durum" ile, "Daha fazla" altındaki "Geciken" seçeneğiyle süzülür.

![Tedarikçiler](images/44-yonetici-tedarikciler.jpg)

![Kısmen teslim alınmış satın alma siparişi](images/47-yonetici-satin-alma-detayi.jpg)

### Stok önerileri

"Stok" grubundaki "Stok Önerileri" sayfası (yalnızca yönetici), stoğu kritik eşiğin altına inmiş ürünler için talep tahminlerine göre ne kadar sipariş verilmesi gerektiğini önerir; yönetici her öneriyi onaylar, düzeltir ya da reddeder.

1. "Öneri Üret" butonuna basın. Yalnızca stoğu kritik eşiğin altında olan aktif ürünler için "Beklemede" durumunda öneri oluşur (eşik "Kritik stok" sayfasındakiyle aynıdır). Şu ürünler atlanır:
   - zaten bekleyen bir önerisi olanlar (bir üründe aynı anda tek bekleyen öneri olur),
   - "Taslak", "Sipariş Verildi" ya da "Kısmen Teslim Alındı" durumundaki bir satın alma siparişinde satırı olanlar,
   - önerisi son 7 gün içinde reddedilenler.

   Üretimden sonra sonuç mesajı görünür, ör. "3 yeni öneri oluşturuldu; 2 ürün atlandı (bekleyen önerisi var: 1, açık satın alma siparişi var: 1)." Kritik eşiğin altında ürün yoksa "Yeni öneri oluşturulmadı: stoğu kritik eşiğin altında olan ürün yok." yazar. Butona tekrar basmak aynı ürünlere ikinci öneri açmaz.
2. Yeni öneri oluştuysa yöneticilere üretim başına tek bir "Onay Bekleyen Öneri" bildirimi gider, ör. "7 yeni stok önerisi onay bekliyor".
3. Tabloda her satırda "Ürün" (SKU ve kategoriyle), "Önerilen Miktar", "Gerekçe" ve "Durum" görünür. Gerekçe hesabı özetler, ör. "2 haftalık tahminde 90 adet talep ve 10 gün tedarik süresiyle 93 adet sipariş önerildi." Liste en yeni öneri üstte olacak şekilde sayfa başına 20 satır gösterir; diğer sayfalara tablonun altındaki sayfa numaralarıyla geçilir.
4. Bir satıra tıklayınca üstteki "Tahmin Bandı" kartı o ürünün kategorisine ait önümüzdeki haftaların tahminini (en fazla 8 hafta) gösterir: her hafta için düşük / **orta** / yüksek tahmin, sütunlar ve hafta başlangıç tarihiyle. Kategori için tahmin yoksa "Tahmin bandı verisi yok." yazar; tahminler `python -m app.forecasts` komutuyla üretilir.
5. "Karar" sütununda yalnızca "Beklemede" durumundaki önerilerin butonları vardır; karar verilmiş satırlarda "-" görünür:
   - "Onayla": önerilen miktarla satın alma taslağı oluşturulur; durum "Onaylandı" olur.
   - Miktar kutusunu değiştirip "Düzelt": girdiğiniz miktarla taslak oluşturulur; durum "Düzeltildi" olur.
   - "Reddet": taslak oluşturulmaz; durum "Reddedildi" olur. Ürün 7 gün boyunca yeni öneri almaz.
6. Onay ya da düzeltmeden sonra "Karar kaydedildi (Taslak: 1, Atlanan: 0)" gibi bir mesaj görünür. Taslak, ürünün varsayılan tedarikçisine açılır ve "Satın Alma Siparişleri" sayfasında "Taslak" durumunda listelenir; gönderilmeden önce düzenlenebilir. Ürünün aktif bir varsayılan tedarikçisi yoksa karar kaydedilmez, "Seçilen ürünlerin aktif bir varsayılan tedarikçisi yok; taslak oluşturulamadı. Ürün kartında tedarikçi seçin." hatası çıkar ve öneri "Beklemede" kalır. Ürün kartında tedarikçi seçip yeniden deneyin ya da öneriyi reddedin.
7. Aynı öneriye başka bir oturumda (ör. başka bir yönetici tarafından) zaten karar verilmişse "Bu öneri için zaten karar verilmiş. Sayfayı yenileyip tekrar deneyin." hatası görünür ve liste kendiliğinden yenilenerek güncel durumu gösterir.

![Stok önerileri: Otomotiv kategorisi için üretilmiş öneriler, biri onaylanmış biri reddedilmiş](images/45-yonetici-stok-onerileri.jpg)

Önerilen miktar şöyle hesaplanır: ürünün kategorisi için bu haftadan başlayan 2 haftalık talep tahmini toplanır (stoksuz kalma riskini azaltmak için yüksek tahmin kullanılır), bundan mevcut stok çıkarılır ve stoğun kritik eşiğe göre eksiği eklenir; sonuç en az 1'dir. Kategori için tahmin yoksa talep olarak ürünün kritik eşiği (en az 5) alınır. Tahminler kategori düzeyinde olduğundan aynı kategorideki her kritik ürüne kategorinin tüm talebi uygulanır; aynı kategoride birden çok öneri varsa miktarlar yüksek çıkabilir, gerekirse "Düzelt" ile azaltın.

Üstteki durum listesiyle ("Tümü", "Beklemede", "Onaylandı", "Düzeltildi", "Reddedildi") liste süzülür. "Kabul Oranı" kartı karar verilen öneriler içinde onaylanan ve düzeltilenlerin yüzdesidir; "Kabul Edilen" ve "Reddedilen" kartları sayıları gösterir.

Eski sürümde "Öneri Üret" her basışta tüm aktif ürünlere öneri ve her öneri için ayrı bildirim yazıyordu. Sistem yöneticisi bu kayıtları sunucuda `python -m app.recommendations cleanup` komutuyla temizleyebilir: komut önce yalnızca sayar, `--apply` ile siler. Kurala artık uymayan ve mükerrer bekleyen öneriler ile bunlara ait okunmamış eski bildirimler silinir; karar verilmiş öneriler, satın alma siparişleri ve işlem geçmişi korunur.

### Sipariş onaylama

1. "Siparişler" sayfasında durum sekmelerinden "Onay Bekliyor" sekmesini açın.
2. Siparişin satırındaki ya da detay sayfasındaki "Onayla" butonuna basın ve pencerede onaylayın.
3. Stok yeterliyse "Sipariş onaylandı, stok düşüldü." mesajı görünür; sipariş "Hazırlanıyor" durumuna geçer ve tüm kalemlerin stoğu tek işlemde düşülür.

Diğer işlemler: "Kargoya Ver" (Hazırlanıyor → Kargolandı; takip numarası istenir), "Teslim Edildi" (Kargolandı → Tamamlandı), "İptal Et" (Onay Bekliyor ya da Hazırlanıyor → İptal; hazırlanan siparişte düşülen stok geri eklenir). Listede satırda yalnızca sıradaki işlem görünür; "İptal Et" ve "Detay" satır sonundaki "⋯" menüsündedir. Olist'ten aktarılan siparişler salt okunurdur.

![Sipariş listesi](images/35-yonetici-siparisler.jpg)

![Sipariş onay penceresi](images/52-yonetici-onay-penceresi.jpg)

![Sipariş iptal onay penceresi: "İptal Et" iptali onaylar, "Vazgeç" pencereyi kapatır](images/55-yonetici-iptal-onayi.jpg)

### Yetersiz stoğu çözme

Onay sırasında bir kalemde bile stok yetmezse sipariş onaylanmaz ve hiçbir stok değiştirilmez.

Onay bekleyen bir siparişte stoğu yetmeyen ürün varsa sipariş detayında sarı bir uyarı çıkar; "Güncel Stok" sütununda eksik miktar kırmızıyla gösterilir.

![Yetersiz stoklu sipariş detayı](images/36-yonetici-siparis-detayi-eksik-stok.jpg)

1. Uyarıda her eksik ürünün yanında "Stok girişi yap" butonu vardır. Butona basınca o ürün için stok giriş penceresi açılır; gelen adedi yazıp "Kaydet" deyin. Ürünün bekleyen bir satın alma siparişi varsa pencere bunu bildirir; tedarikçiden gelen malı o siparişten teslim almanız önerilir.
2. Giriş kaydedilince uyarı güncellenir. Bütün eksikler kapandıysa sayfanın üstünde "Stok yeterli, siparişi şimdi onaylayabilirsiniz" bildirimi ve yanında "Onayla" butonu görünür.
3. "Onayla" ile siparişi onaylayın.

![Stok girişinden sonra "Stok yeterli, siparişi şimdi onaylayabilirsiniz" bildirimi](images/53-yonetici-stok-yeterli-bildirimi.jpg)

Uyarıyı görmeden "Onayla"ya basarsanız "Stok yetersiz, sipariş onaylanamadı" penceresi açılır ve eksik ürünler "İstenen" ve "Mevcut" miktarlarıyla listelenir.

### Müşteri adına sipariş

1. "Siparişler" sayfasında "Yeni Sipariş" butonuna basın (ya da müşteri detayında "Bu Müşteri Adına Sipariş Oluştur").
2. "Müşteri" kartında müşteriyi arayıp seçin; kayıtlı değilse "Yeni Müşteri" ile ekleyin.
3. "Ürünler" kartında "Ürün adı veya ürün kodu (SKU) ile arayın" kutusundan ürünü seçin, adedi girip "Ekle" butonuna basın.
4. "Teslimat ve Ödeme" bölümünü doldurup "Siparişi Oluştur" butonuna basın. Sipariş "Onay Bekliyor" durumunda oluşur; stok onay sırasında düşülür.

![Yeni sipariş](images/37-yonetici-yeni-siparis.jpg)

### Müşteriler

"Müşteriler" sayfasında müşteriler sipariş sayısı, "Toplam Harcama" ve "Son Sipariş" bilgileriyle listelenir. "Yeni Müşteri" ile kayıt eklenir, "Düzenle" ile güncellenir. Giriş hesabı olan müşterinin e-postası değiştirilemez. Pasif müşteri adına sipariş oluşturulamaz.

Giriş hesabı olmayan bir müşterinin, kendi e-postasıyla kayıt olup bu karta bağlanabilmesi için davet kodu gerekir:

1. Müşteri detayında "Davet Kodu Oluştur" butonuna basın.
2. Açılan pencerede kodu ("Kopyala" simgesiyle) alıp müşteriye iletin. Kod yalnızca bu pencerede gösterilir, tek kullanımlıktır ve 7 gün geçerlidir.
3. Müşteri, kartta yazan e-postayla kayıt olurken kodu "Davet kodu" alanına girer. Kayıt tamamlanınca "Giriş Hesabı" alanı "Var" olur.

Geçerli bir kod varken "Giriş Hesabı" alanında kodun son geçerlilik tarihi görünür. "Yeni Davet Kodu" ile yeni kod üretilirse eskisi geçersizleşir. Müşterinin e-postası değiştirilirse de kod geçersizleşir. Hesabı olan, pasif ya da Olist'ten aktarılan müşteriler için kod üretilemez.

![Müşteri listesi](images/38-yonetici-musteriler.jpg)

![Müşteri detayı](images/39-yonetici-musteri-detayi.jpg)

### Raporlar ve Excel'e aktarma

1. "Raporlar" sayfasında "Satış Raporu", "Stok Raporu" ya da "Sipariş Raporu" sekmesini seçin.
2. Tarih aralığını seçin. Satış raporunda "Kategori filtresi" yalnızca seçilen kategorinin satışlarını gösterir; "Gruplama (satırlar neye göre toplansın)" düğmeleri ("Gün", "Hafta", "Ay", "Ürün", "Kategori") tablonun satırlarını belirler. Kategori filtresi seçiliyken "Kategori" gruplaması tek satırlık bir rapor verir; sayfa bunu kısa bir notla bildirir. Stok raporunda kategori, sipariş raporunda durum filtresi vardır.
3. "Listele" butonuna basın. Satış raporunda "Ciro", "Maliyet", "Brüt Kâr" ve "Satılan Adet"; stok raporunda "Dönem Başı", "Dönem Sonu", "Dönem İçi Giriş", "Dönem İçi Çıkış" ve "Stok Değeri (dönem sonu)" gösterilir.
4. Satış raporu tablosunun üstünde raporun neye göre gruplandığı ve tarih aralığı yazar (ör. "Kategoriye göre, 01.11.2026 – 30.11.2026"). "Excel'e Aktar" butonuyla son listelenen rapor `.xlsx` dosyası olarak iner; dosyanın başlığında da aynı bilgi yer alır. Filtreleri değiştirip "Listele"ye basmadıysanız sayfa bunu bildirir.

Rapor aralığı en fazla 3 yıl olabilir. Maliyet ve stok değeri ürünlerin güncel maliyetiyle hesaplanır.

![Satış raporu](images/40-yonetici-raporlar.jpg)

### Kullanıcı rolü atama

Yeni personel önce kayıt formundan hesap açar; ardından yönetici rol atar.

1. "Kullanıcılar" sayfasında kullanıcıyı "Ad veya e-posta" ile arayın.
2. Satırdaki "Rol Ata" butonuna basın, "Rol" listesinden Yönetici, Depo Personeli ya da Müşteri seçip "Kaydet" ile onaylayın.
3. Hesabı kapatmak için satır sonundaki "⋯" menüsünden "Pasife Al" seçin; pasif kullanıcı giriş yapamaz. Geri açmak için "Aktifleştir".

Yönetici kendi rolünü değiştiremez ve kendi hesabını pasife alamaz. Sistemdeki son aktif yönetici değiştirilemez. Müşteri rolüne alınan kullanıcı için müşteri kaydı oluşturulur.

![Kullanıcılar](images/41-yonetici-kullanicilar.jpg)

### İşlem geçmişi

"Yönetim" grubundaki "İşlem Geçmişi" sayfası, kritik işlemlerin kim tarafından ne zaman yapıldığını gösterir: rol değişikliği, kullanıcı ve müşteri durumu (pasife alma, aktifleştirme), ürün fiyatı ya da maliyeti değişikliği, sipariş iptali, stok sayımının tamamlanması, stok önerileri ("Öneri Üretimi": oluşan ve atlanan öneri sayıları ile kategori, "Öneri Kararı": karar, durum, sipariş miktarı ve açılan satın alma taslağı, "Öneri Temizliği": temizlik komutunun sildiği kayıt sayıları), başarısız giriş denemeleri ve yanlış mevcut şifreyle yapılan şifre değiştirme denemeleri ("Hatalı Şifre Değiştirme").

1. Sayfa son 7 günün kayıtlarıyla açılır, en yeni kayıt en üsttedir.
2. "Tarih" aralığı, "Olay" (birden fazla seçilebilir) ve "Kullanıcı" (işlemi yapan kişi, ada ya da e-postaya göre aranır) ile süzüp "Filtrele" butonuna basın.
3. "Değişiklik" sütunu eski ve yeni değeri gösterir, ör. "Rol: Müşteri → Depo Personeli". "Kayıt" sütunundaki müşteri, ürün ve sipariş bağlantıları ilgili sayfayı açar.

Başarısız girişlerde "Kullanıcı" sütunu "Bilinmiyor" olur; denenen e-posta "Kayıt", istemci adresi "IP" sütununda görünür. Bu sayfayı yalnızca yönetici görür.

### Asistanda yöneticiye açık sorular

Yönetici, ERP Asistanı'nda Depo Personelinin sorabildiklerine ek olarak şunları sorabilir (bkz. Depo Personeli bölümündeki "ERP Asistanı"):

- **Talep tahmini:** ör. "Hangi kategoride gelecek ay stoksuz kalabiliriz?" Önümüzdeki haftaların kategori bazlı tahmin kayıtları listelenir.
- **Satış raporu:** ör. "Son 30 günün satış raporu nedir?" Soruda başka bir dönem yazılsa da her zaman son 30 günün günlük ciro, maliyet ve kâr değerleri getirilir; ayrıntılı rapor ve Excel çıktısı için "Raporlar" sayfasını kullanın.

"Sistem Doğrulama" butonu yalnızca yöneticinin ekranında görünür (Depo Personeli bu butonu görmez); asistanın 30 örnek soruyu doğru sorguya yönlendirip yönlendirmediğini ve rol ile onay kurallarını sınar; sonuçta "Doğruluk Oranı", "Doğrulanan Senaryo" sayısı ve "Rol ve Onay Kontrolleri" görünür, hatalı yönlendirilen sorular tabloda listelenir.
