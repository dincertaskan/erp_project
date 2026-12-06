# Kullanıcı Kılavuzu

Bu kılavuz Akıllı ERP'nin üç rolü için ekranları ve sık yapılan işlemleri adım adım anlatır: Müşteri, Depo Personeli ve Yönetici. Metindeki tırnak içindeki adlar arayüzdeki buton, menü ve alan adlarıdır.

Ekran görüntüleri `scripts/ekran-goruntuleri.mjs` betiğiyle, `python -m app.seed --with-orders` ve tarihleri bugüne kaydırılmış Olist verisiyle (`python -m app.olist --shift-to-today`) kurulmuş bir demo ortamında alınmıştır; tutar ve adetler ortama göre farklı olabilir.

Demo hesapları için `README.md` dosyasındaki "Demo hesaplar" tablosuna bakın.

## Ortak işlemler

### Ekran düzeni

- **Yönetim paneli (Yönetici ve Depo Personeli):** üstte logo ve sağ üstte kullanıcı düğmesi, solda gruplu menü vardır. Menü "GENEL", "KATALOG", "STOK", "SATIN ALMA", "SATIŞ" ve "YÖNETİM" başlıklı kartlara ayrılır; her rol yalnızca yetkili olduğu sayfaları görür, boş kalan grup gösterilmez. Grup başlığına tıklayınca grup kapanır, yeniden tıklayınca açılır. Açık olan sayfa menüde vurgulanır.
- **Bildirim zili (Yönetici ve Depo Personeli):** kullanıcı düğmesinin solundadır; okunmamış bildirim sayısı rozette görünür ve dakikada bir yenilenir. Zile tıklayınca son 10 bildirim açılır (okunmamışlar vurgulu). Bir bildirime tıklayınca okundu sayılır ve ilgili sayfa (ürün, satın alma siparişi) açılır; "Tümünü okundu işaretle" hepsini kapatır. Bildirimler: bir stok hareketi ürünü kritik eşiğin altına indirdiğinde "Kritik stok" (ürün yeniden eşiğe çıkınca kendiliğinden okundu sayılır), beklenen teslim tarihi geçen satın alma siparişleri için "Geciken satın alma" (sipariş başına bir kez) ve onay bekleyen stok önerileri için "Onay bekleyen öneri" (yalnızca yönetici). Aynı durum için okunmamış bildirim varken yenisi gelmez.
- **Dar ekranda (telefon, tablet):** sol menü gizlenir. Sol üstteki "Menüyü aç" düğmesi (üç çizgi simgesi) aynı menüyü soldan açılan bir panelde gösterir; bir sayfa seçilince panel kapanır.
- **Mağaza (Müşteri):** sol menü yoktur. Üst çubukta "Ürünler" ve "Siparişlerim" bağlantıları, sepet simgesi ve kullanıcı düğmesi bulunur.
- **Kullanıcı düğmesi:** sağ üstte adınızın baş harflerini gösteren yuvarlak simge, adınız ve rolünüzdür (dar ekranda yalnızca baş harfler görünür). Tıklayınca "Profilim", "Şifre Değiştir" ve "Çıkış Yap" seçenekleri açılır.

### Giriş ve çıkış

1. Uygulama adresini açın (yerelde http://localhost:5173). "Hesabınıza giriş yapın" ekranı gelir.
2. "E-posta" ve "Şifre" alanlarını doldurup "Giriş Yap" butonuna basın.
3. Rolünüze göre açılış sayfasına yönlendirilirsiniz: Müşteri mağazadaki "Ürünler" sayfasına, Depo Personeli "Stok İşlemleri" sayfasına, Yönetici "Genel Bakış" sayfasına.
4. Çıkmak için sağ üstteki kullanıcı düğmesine tıklayıp "Çıkış Yap" seçin. Çıkış, hesabınızın açık olduğu tüm cihazlardaki oturumları kapatır; diğer cihazlarda bir sonraki işlemde giriş ekranına dönülür.

Arka arkaya çok sayıda hatalı deneme yapılırsa giriş bir süre engellenir ve kaç dakika sonra tekrar denenebileceği gösterilir. Oturum süresi dolduğunda "Oturumunuzun süresi doldu" uyarısıyla giriş ekranına dönülür.

![Giriş ekranı](images/01-giris.jpg)

### Profil ve şifre

- Kullanıcı düğmesinden "Profilim" ile "Kişisel Bilgiler" (ad soyad; müşteride ayrıca telefon, firma, şehir ve teslimat adresi) güncellenir ve "Kaydet" ile saklanır.
- "Şifre Değiştir" ekranında "Mevcut Şifre", "Yeni Şifre" ve "Yeni Şifre Tekrarı" girilip "Şifreyi Güncelle" butonuna basılır. Kullandığınız cihazda oturumunuz sürer; diğer cihazlardaki oturumlarınız kapatılır.

![Profil ekranı](images/42-profil.jpg)

## Müşteri

Üst çubuk: "Ürünler" (katalog), "Siparişlerim" ve sepet simgesi. Sepetteki ürün sayısı simgenin üzerinde rozetle gösterilir.

### Kayıt olma

1. Giriş ekranında "Kayıt Ol" bağlantısına tıklayın.
2. "Ad Soyad", "E-posta", isteğe bağlı "Telefon (isteğe bağlı)", "Şifre" ve "Şifre Tekrarı" alanlarını doldurun. Mağaza sizin için daha önce müşteri kaydı açtıysa size iletilen kodu "Davet kodu (isteğe bağlı)" alanına girin; hesabınız bu kayda bağlanır ve önceki siparişlerinizi "Siparişlerim"de görürsünüz.
3. "Demo sistem olduğunu biliyorum, gerçek kişisel veri girmeyeceğim." kutusunu işaretleyip "Hesap Oluştur" butonuna basın.
4. "Hesabınız oluşturuldu" mesajıyla giriş ekranına dönülür; yeni hesapla giriş yapın.

Kayıt formundan açılan hesaplar her zaman Müşteri rolündedir. E-postanıza ait bir müşteri kaydı varsa davet kodu girmeden kayıt olamazsınız; kodunuz yoksa ya da "Davet kodu geçersiz ya da süresi dolmuş." uyarısı alırsanız mağazadan yeni kod isteyin.

![Kayıt ekranı](images/02-kayit.jpg)

### Ürün bulma

- Katalogda "Ürün ara" kutusuyla arama yapılır.
- "Filtrele" bölümünde "Kategoriler", "Fiyat Aralığı" ve "Yalnızca stokta olanlar" seçenekleri vardır; "Filtreleri Temizle" tüm filtreleri kaldırır.
- "Sıralama" listesi: "Önerilen", "En yeni", "Fiyat (artan)", "Fiyat (azalan)", "Ada göre".
- Ürün kartında stok durumu "Stokta", "Son 3 ürün" gibi az kalan adet ya da "Stokta Yok" olarak yazılır. Stokta olmayan ürün sepete eklenemez; ürün detayında buton "Stokta Yok" olur. Sepetteki adet mevcut stoğa ulaştıysa kart butonu "Stok Sınırında" olarak görünür.

- Ürün detayında "Bunu alanlar bunları da aldı" bölümü, bu ürünü alan müşterilerin sık birlikte aldığı ürünleri gösterir ("Sık birlikte alınıyor"). Yeterli sipariş verisi olmayan ürünlerde öneriler benzer kategorilerden gelir ("Benzer kategoriden"). Yalnızca stokta olan ürünler önerilir; burada gösterilen ürünler altındaki "Aynı kategoriden ürünler" listesinde tekrar edilmez.

![Ürün kataloğu](images/10-musteri-katalog.jpg)

![Ürün detayı](images/11-musteri-urun-detayi.jpg)

### Sipariş verme

1. Ürün kartında ya da ürün detayında "Sepete Ekle" butonuna basın. Detay sayfasında "Adet" seçilebilir; "Sepete Git" ile sepete geçilir.
2. Sepet sayfasında adetleri düzenleyin. "Sipariş Özeti" kartında "Ara toplam", "Kargo" ve "Genel toplam" görünür.
3. "Teslimat Adresi" ve "Ödeme Yöntemi" (Kredi Kartı, Havale/EFT, Kapıda Ödeme) alanlarını doldurun; isterseniz "Not (isteğe bağlı)" ekleyin.
4. "Siparişi Tamamla" butonuna basın. "Siparişiniz alındı!" şeridiyle sipariş detayı açılır. Sipariş "Onay Bekliyor" durumundadır ve yönetici onayından sonra hazırlanır.

Sepet tarayıcıda tutulur. Bu arada fiyat, satış durumu ya da stok değiştiyse "Sepetinizdeki bazı ürünler değişti." uyarısı çıkar; işaretli satırları kontrol edip "Güncelle" butonuyla güncel değerlerle devam edin. Sepeti tümüyle silmek için "Sepeti Boşalt" kullanılır.

![Sepet ve sipariş özeti](images/12-musteri-sepet.jpg)

### Siparişleri izleme ve iptal

1. "Siparişlerim" sayfasında siparişler "Tümü", "Devam Eden", "Tamamlanan" ve "İptal" sekmelerinde listelenir; "Sipariş kodu" ile arama yapılabilir.
2. "Detay" ile siparişin ürünleri, teslimat adresi ve durumu görülür. Kargolanan siparişte "Kargo" kartında kargo firması, "Takip Numarası" ve "Tahmini Teslim" aralığı (kargo tarihinden sonraki 1–3 iş günü; hafta sonu sayılmaz) görünür. Numara henüz girilmediyse "Takip numarası girilmemiş" yazar.
3. Yalnızca "Onay Bekliyor" durumundaki sipariş iptal edilebilir: detay sayfasında "İptal Et" butonuna basıp onaylayın. Onaylanmış sipariş müşteri tarafından iptal edilemez.

![Siparişlerim](images/13-musteri-siparislerim.jpg)

![Müşterinin sipariş detayı](images/14-musteri-siparis-detayi.jpg)

## Depo Personeli

Sol menü grupları: "KATALOG" ("Ürünler"), "STOK" ("Stok İşlemleri", "Stok Hareketleri", "Kritik Stok", "Stok Sayımı"), "SATIN ALMA" ("Satın Alma Siparişleri", "Tedarikçiler") ve "SATIŞ" ("Siparişler"). Girişten sonra "Stok İşlemleri" sayfası açılır. Kritik stoktaki ürün sayısı menüde "Kritik Stok" yanında rozetle gösterilir.

### Stok girişi ve çıkışı

1. "STOK" grubundan "Stok İşlemleri" sayfasını açın. Üstte "Aktif Ürün", "Kritik Stok" ve "Bugünkü Hareket" sayıları yer alır.
2. Ürünü "Ürün adı veya SKU ile arayın" kutusuyla bulun; gerekirse "Kategori" ve "Stok durumu" ile süzün.
3. Satırdaki "Giriş" ya da "Çıkış" butonuna basın. "Stok İşlemi" penceresi açılır.
4. "İşlem Türü" ve "Miktar" alanlarını doldurun. "Açıklama" girişte isteğe bağlı, çıkışta zorunludur (ör. sayım farkı, fire).
5. "Kaydet" ile işlemi tamamlayın. İşlem sonucunda ürün kritik stoka düşecekse pencerede "İşlem sonrası ürün kritik stoka düşecek.", stok 0'a inecekse "İşlem sonrası ürün tükenecek." uyarısı görünür.

Mevcut stoktan fazla çıkış yapılamaz; bu durumda "Yetersiz stok. Mevcut: ..." hatası gösterilir. Aynı işlem ürün detayındaki "Stok Girişi/Çıkışı" butonuyla da yapılabilir. Satırdaki "Geçmiş" bağlantısı ürünün hareket geçmişini açar.

![Stok işlemleri](images/20-depo-stok-islemleri.jpg)

![Stok işlemi penceresi](images/21-depo-stok-giris-cikis.jpg)

### Stok hareketlerini inceleme

"Stok Hareketleri" sayfasında tüm hareketler "Tarih", "Ürün", "İşlem Türü" (Giriş, Çıkış, Sipariş Çıkışı, İptal İadesi, Sayım Fazlası, Sayım Eksiği), "Miktar", "Önceki Stok", "Yeni Stok", "Yapan" ve "Sipariş" sütunlarıyla listelenir. Tarih aralığı, ürün, işlem türü ve "Sipariş kodu" ile süzüp "Filtrele" butonuna basın.

![Stok hareketleri](images/22-depo-stok-hareketleri.jpg)

### Kritik stok

Sistem stok durumunu her ekranda aynı kuralla belirler:

| Durum | Kural |
|---|---|
| Stokta Yok | Stok 0 |
| Kritik | Stok 0'dan büyük ama minimum stok seviyesinin altında (0 < stok < minimum) |
| Yeterli | Stok, minimum stok seviyesine eşit ya da üstünde |

Dinamik yeniden sipariş noktası açıksa minimum stok yerine ürünün satış geçmişinden hesaplanan kritik eşik kullanılır; eşiği hesaplanmamış ürünlerde minimum stok geçerlidir. Bu durumda ürün detayında "Minimum Stok" kartının altında "Satış geçmişine göre kritik eşik" görünür; "Kritik Stok" sayfasındaki "Kritik Eşik" sütunu ve "Eksik Miktar" bu eşiğe göredir.

"Genel Bakış"taki "Kritik Stoktaki Ürün" kartı, menüdeki rozet, "Kritik Stok" sayfası ve "Ürünler" sayfasındaki "Kritik" filtresi aynı ürünleri sayar. Stokta olmayan ürünler kritik sayılmaz; bunları "Ürünler" sayfasında "Stok durumu" filtresinden "Stokta Yok" seçerek görün.

1. "Kritik Stok" sayfası, kritik durumdaki aktif ürünleri en kritik olan önce listeler.
2. "Eksik Miktar" ve "Son 30 Gün Satış" sütunları ne kadar giriş gerektiğine karar vermeye yardımcı olur.
3. Satırdaki "Stok Girişi" butonuyla doğrudan giriş yapın. Liste boşsa "Kritik stokta ürün yok." mesajı görünür.
4. Yönetici, ürünleri soldaki kutucuklarla seçip "Satın Alma Taslağı Oluştur" butonuyla tedarikçiye sipariş taslağı açabilir. Her ürün için eksik miktar (kritik eşik − stok) önerilir; ürünler varsayılan tedarikçilerine göre ayrı taslaklara bölünür. Varsayılan tedarikçisi olmayan ürünler taslağa eklenmez ve pencerede listelenir.

![Kritik stok](images/23-depo-kritik-stok.jpg)

### Stok sayımı

Raftaki miktarı sistemdeki stokla karşılaştırmak için sayım yapın.

1. "STOK" grubundan "Stok Sayımı" sayfasını açın ve "Yeni Sayım" butonuna basın. İsterseniz bir not yazın (ör. "A rafı") ve "Sayımı Başlat" ile devam edin.
2. "Sayılan Miktarı Gir" alanında ürünü adı ya da SKU'su ile bulun, raftaki miktarı yazıp "Ekle" butonuna basın. Aynı ürünü yeniden seçerseniz miktarı güncellenir.
3. Tabloda her ürünün "Sistem Stoğu", "Hazırlanan Siparişlerde", "Beklenen", "Sayılan" ve "Fark" değerleri görünür. Onaylanan siparişin stoğu hemen düşülür ama ürün kargoya verilene kadar raftadır; bu yüzden rafta beklenen miktar sistem stoğu ile hazırlanan siparişlerdeki miktarın toplamıdır. Fark, sayılan ile beklenen arasındadır: fazla "+3" yeşil, eksik "−4" kırmızı gösterilir. Sayılan miktarı tablodan da düzeltebilir, ürünü çöp kutusu simgesiyle sayımdan çıkarabilirsiniz.
4. Bitince "Sayımı Tamamla" butonuna basın ve pencereyi onaylayın. Farklar tamamlanma anındaki beklenen miktara göre hesaplanır ve "Sayım düzeltmesi" açıklamasıyla stoğa işlenir; farkı olmayan ürünlerde hareket yazılmaz.

Bir üründe sayılan miktar hazırlanan siparişlerin ihtiyacından azsa sayım tamamlanmaz ve hangi ürünlerin eksik olduğu gösterilir. Bu durumda rafı yeniden sayın ya da ilgili siparişleri kontrol edin.

Sayım açıkken stok değişmez. Tamamlanan sayım değiştirilemez; vazgeçerseniz "Sayımı İptal Et" ile sayımı stoğa dokunmadan kapatın. Sayımdan doğan hareketler "Stok Hareketleri" sayfasında "Sayım Fazlası" ya da "Sayım Eksiği" türüyle görünür.

### Satın alma siparişini teslim alma

Tedarikçiden gelen ürünleri stok girişi yerine satın alma siparişi üzerinden alın; böylece hangi siparişle geldiği kayıtlı kalır.

1. "SATIN ALMA" grubundan "Satın Alma Siparişleri" sayfasını açın. Beklenen tarihi geçen siparişler kırmızı "Gecikti" notuyla görünür; "Geciken" filtresiyle yalnızca bunları listeleyebilirsiniz.
2. Siparişi açıp "Teslim Al" butonuna basın. Pencerede her ürün için gelen miktar kalanın tamamıyla dolu gelir; eksik gelen ürünlerde miktarı düzeltin ya da 0 yazın.
3. "Teslim Al" ile onaylayın. Miktarlar "Satın Alma Girişi" türüyle ve "Satın alma siparişi SAT-…" açıklamasıyla stoğa eklenir. Hepsi geldiyse sipariş "Teslim Alındı", eksik kaldıysa "Kısmen Teslim Alındı" olur; kalanlar geldiğinde yeniden "Teslim Al" deyin.

Tamamen teslim alınmış sipariş tekrar teslim alınamaz. "Tedarikçiler" sayfasında tedarikçilerin iletişim bilgilerini görebilirsiniz.

### Siparişleri kargolama

1. "Siparişler" sayfasında depo personeli yalnızca "Hazırlanıyor" ve "Kargolandı" durumundaki siparişleri görür.
2. Hazırlanan siparişte "Kargoya Ver" butonuna basın. Açılan pencerede "Takip Numarası" zorunludur (5–40 karakter; harf, rakam ve tire); "Kargo Firması" listeden seçilebilir ya da yazılabilir. "Kargoya Ver" ile sipariş "Kargolandı" durumuna geçer; müşteri takip numarasını ve tahmini teslim aralığını sipariş detayında görür.
3. Birden fazla siparişi birlikte kargolamak için "Hazırlanıyor" sekmesinde siparişleri seçip "Toplama Listesi" sayfasını açın ve "Seçilenleri Kargoya Ver" butonuna basın. Pencerede ortak "Kargo Firması" ve her sipariş için "Takip Numarası" girilebilir; numara boş bırakılan siparişler de kargolanır.
4. Takip numarası yanlış girildiyse ya da sonradan eklenecekse "Kargolandı" durumundaki siparişin detayında "Kargo" kartındaki "Düzenle" butonunu kullanın. Düzeltmeler yöneticinin "İşlem Geçmişi" sayfasında "Kargo Bilgisi" olarak görünür.

Depo personeli ürün ve kategori ekleyemez, ürün maliyetini göremez.

## Yönetici

Sol menü grupları:

| Grup | Sayfalar |
|---|---|
| GENEL | "Genel Bakış", "Raporlar" |
| KATALOG | "Ürünler", "Kategoriler" |
| STOK | "Stok İşlemleri", "Stok Hareketleri", "Kritik Stok", "Stok Sayımı" |
| SATIN ALMA | "Satın Alma Siparişleri", "Tedarikçiler" |
| SATIŞ | "Siparişler", "Müşteriler" |
| YÖNETİM | "Kullanıcılar", "İşlem Geçmişi" |

Girişten sonra "Genel Bakış" sayfası açılır. Yönetici, depo personelinin yapabildiği tüm stok işlemlerini de yapabilir.

### Genel Bakış

"GENEL" grubundaki "Genel Bakış" sayfasında "Bugünkü Satış", "Bu Ayki Satış", "Onay Bekleyen Sipariş" ve "Kritik Stoktaki Ürün" kartları, "Satış Trendi" grafiği, "En Çok Satan Ürünler", "Kritik Stoktaki Ürünler" ve "Son Siparişler" listeleri yer alır. "Tümünü Gör" bağlantıları ilgili sayfaya gider.

![Genel bakış](images/30-yonetici-dashboard.jpg)

### Ürün ve kategori yönetimi

- "Kategoriler" sayfasında "Yeni Kategori" ile kategori eklenir; satırdaki "Düzenle" ve "Pasife Al" / "Aktifleştir" ile güncellenir. Pasif kategoriye yeni ürün eklenemez.
- "Ürünler" sayfasında "Yeni Ürün" ile ürün eklenir. Kategori seçilince "SKU (Ürün Kodu)" önerilir; boş bırakılırsa otomatik üretilir. Başlangıç stoğu yalnızca ürün eklenirken girilir, sonraki değişiklikler stok işlemleriyle yapılır.
- Pasife alınan ürünler müşteri kataloğunda görünmez ve siparişe eklenemez.

![Ürün listesi](images/31-yonetici-urunler.jpg)

![Yeni ürün formu](images/32-yonetici-urun-formu.jpg)

![Ürün detayı](images/33-yonetici-urun-detayi.jpg)

![Kategoriler](images/34-yonetici-kategoriler.jpg)

### Tedarikçiler ve satın alma

1. "SATIN ALMA" grubundan "Tedarikçiler" sayfasında "Yeni Tedarikçi" ile tedarikçi ekleyin (ad zorunlu; yetkili, telefon, e-posta, adres ve not isteğe bağlı). Kullanılmayan tedarikçiyi "Pasife Al" ile kapatın; pasif tedarikçiye yeni sipariş verilemez.
2. Ürün formunda "Varsayılan Tedarikçi" ve "Tedarik Süresi (gün)" alanlarını doldurun. Taslaklar bu tedarikçiye açılır; beklenen teslim tarihi sipariş günü + en uzun tedarik süresidir (süre girilmemişse 7 gün).
3. "Satın Alma Siparişleri" sayfasında "Yeni Satın Alma" ile tedarikçi, ürünler, miktar ve isteğe bağlı birim maliyet girerek taslak oluşturun (birim maliyet boşsa ürünün maliyeti kullanılır). Kritik stok sayfasından da taslak oluşturabilirsiniz.
4. Taslağı "Düzenle" ile değiştirebilir, "Siparişi Gönder" ile tedarikçiye verilmiş sayabilirsiniz; gönderilen sipariş düzenlenemez. Gelmeyecek siparişi "İptal Et" ile kapatın; teslim alınmış miktarlar stokta kalır.
5. Sipariş detayında ürünler, teslim alınan ve kalan miktarlar ile "Durum Geçmişi" (kim, ne zaman) görünür. Tedarikçi ve satın alma işlemleri "İşlem Geçmişi" sayfasına da yazılır.

### Sipariş onaylama

1. "Siparişler" sayfasında durum sekmelerinden "Onay Bekliyor" sekmesini açın.
2. Siparişin satırındaki ya da detay sayfasındaki "Onayla" butonuna basın ve pencerede onaylayın.
3. Stok yeterliyse "Sipariş onaylandı, stok düşüldü." mesajı görünür; sipariş "Hazırlanıyor" durumuna geçer ve tüm kalemlerin stoğu tek işlemde düşülür.

Diğer işlemler: "Kargoya Ver" (Hazırlanıyor → Kargolandı; takip numarası istenir), "Teslim Edildi" (Kargolandı → Tamamlandı), "İptal Et" (Onay Bekliyor ya da Hazırlanıyor → İptal; hazırlanan siparişte düşülen stok geri eklenir). Olist'ten aktarılan siparişler salt okunurdur.

![Sipariş listesi](images/35-yonetici-siparisler.jpg)

### Yetersiz stoğu çözme

Onay sırasında bir kalemde bile stok yetmezse sipariş onaylanmaz ve hiçbir stok değiştirilmez.

1. "Stok yetersiz, sipariş onaylanamadı" penceresi açılır; eksik ürünler "İstenen" ve "Mevcut" miktarlarıyla listelenir.
2. "Stok İşlemlerine Git" butonuyla "Stok İşlemleri" sayfasına geçin ve eksik ürünler için "Giriş" yapın.
3. "Siparişler" sayfasına dönüp siparişi yeniden "Onayla".

### Müşteri adına sipariş

1. "Siparişler" sayfasında "Yeni Sipariş" butonuna basın (ya da müşteri detayında "Bu Müşteri Adına Sipariş Oluştur").
2. "Müşteri" kartında müşteriyi arayıp seçin; kayıtlı değilse "Yeni Müşteri" ile ekleyin.
3. "Ürünler" kartında "SKU veya ürün adı ile arayın" kutusundan ürünü seçin, adedi girip "Ekle" butonuna basın.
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
2. Tarih aralığını seçin. Satış raporunda kategori ve gruplama ("Gruplama: Gün", "Hafta", "Ay", "Ürün", "Kategori"), stok raporunda kategori, sipariş raporunda durum filtresi vardır.
3. "Listele" butonuna basın. Satış raporunda "Ciro", "Maliyet", "Brüt Kâr" ve "Satılan Adet"; stok raporunda "Dönem Başı", "Dönem Sonu", "Dönem İçi Giriş", "Dönem İçi Çıkış" ve "Stok Değeri (dönem sonu)" gösterilir.
4. "Excel'e Aktar" butonuyla aynı rapor `.xlsx` dosyası olarak iner.

Rapor aralığı en fazla 3 yıl olabilir. Maliyet ve stok değeri ürünlerin güncel maliyetiyle hesaplanır.

![Satış raporu](images/40-yonetici-raporlar.jpg)

### Kullanıcı rolü atama

Yeni personel önce kayıt formundan hesap açar; ardından yönetici rol atar.

1. "Kullanıcılar" sayfasında kullanıcıyı "Ad veya e-posta" ile arayın.
2. Satırdaki "Rol Ata" butonuna basın, "Rol" listesinden Yönetici, Depo Personeli ya da Müşteri seçip "Kaydet" ile onaylayın.
3. Hesabı kapatmak için "Pasife Al" kullanın; pasif kullanıcı giriş yapamaz. Geri açmak için "Aktifleştir".

Yönetici kendi rolünü değiştiremez ve kendi hesabını pasife alamaz. Sistemdeki son aktif yönetici değiştirilemez. Müşteri rolüne alınan kullanıcı için müşteri kaydı oluşturulur.

![Kullanıcılar](images/41-yonetici-kullanicilar.jpg)

### İşlem geçmişi

"YÖNETİM" grubundaki "İşlem Geçmişi" sayfası, kritik işlemlerin kim tarafından ne zaman yapıldığını gösterir: rol değişikliği, kullanıcı ve müşteri durumu (pasife alma, aktifleştirme), ürün fiyatı ya da maliyeti değişikliği, sipariş iptali, stok sayımının tamamlanması ve başarısız giriş denemeleri.

1. Sayfa son 7 günün kayıtlarıyla açılır, en yeni kayıt en üsttedir.
2. "Tarih" aralığı, "Olay" (birden fazla seçilebilir) ve "Kullanıcı" (işlemi yapan kişi, ada ya da e-postaya göre aranır) ile süzüp "Filtrele" butonuna basın.
3. "Değişiklik" sütunu eski ve yeni değeri gösterir, ör. "Rol: Müşteri → Depo Personeli". "Kayıt" sütunundaki müşteri, ürün ve sipariş bağlantıları ilgili sayfayı açar.

Başarısız girişlerde "Kullanıcı" sütunu "Bilinmiyor" olur; denenen e-posta "Kayıt", istemci adresi "IP" sütununda görünür. Bu sayfayı yalnızca yönetici görür.
