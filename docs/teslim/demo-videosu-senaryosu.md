# Demo videosu senaryosu (taslak)

Amaç: Akıllı ERP'nin ana sipariş akışını üç rolle, 5–7 dakikada göstermek. Video final teslimiyle birlikte verilir ve canlı demonun yedeğidir (Talimat YM491-INST-001, adım 33; GAB 3.3.7).

Akış: müşteri sipariş verir → yönetici onaylamaya çalışır, stok yetmez → depo stok girişi yapar → yönetici onaylar → depo kargoya verir (takip numarasıyla) → müşteri takip numarasını ve tahmini teslimi görür → yönetici rapor ve Excel'i gösterir.

## Demo verisi ve stok yetersizliğinin nasıl oluşacağı

- Veri: seed betiği `--with-orders` ile (README, "Demo hesaplar"). Seed 8 ürün ve son 60 güne yayılmış örnek siparişler ekler; bunlardan biri "Onay bekleyen yeni sipariş" notlu, onay bekleyen bir sipariştir ve 1 adet "Kablosuz Mouse" (ELK-0001) içerir (`backend/app/seed.py`).
- Kablosuz Mouse'un seed sonrası stoğu, başlangıç stoğu 9'dan onaylı örnek siparişlerdeki 4 + 2 adet düşülünce 3 olmalıdır (`backend/app/seed.py`, `PRODUCTS` ve `SAMPLE_ORDERS`). Çekimden önce `/stock` sayfasında doğrulayın; aşağıda bu değer **S** olarak geçer.
- Müşteri sepette en fazla mevcut stok kadar ürün alabilir (`docs/kullanici-kilavuzu.md`, "Ürün bulma"). Bu yüzden stok yetersizliği şöyle oluşur: müşteri S adet Kablosuz Mouse sipariş eder; yönetici önce seed'deki bekleyen siparişi onaylar (1 adet mouse düşer), sonra müşterinin siparişini onaylamaya çalışır. Stok S − 1 kaldığı için onay reddedilir. Bu, Deney 1'deki "aynı stoğu isteyen iki sipariş" durumunun arayüzdeki karşılığıdır.

## Hesaplar

README "Demo hesaplar" bölümündeki hesaplar kullanılır; şifre seed çalıştırılırken `SEED_PASSWORD` ile verilir (aşağıdaki komutlarda `Demo1234`).

| Rol | E-posta | Giriş sonrası açılan sayfa |
|---|---|---|
| Yönetici | yonetici@example.com | `/dashboard` (Genel Bakış) |
| Depo Personeli | depo@example.com | `/stock` (Stok İşlemleri) |
| Müşteri | musteri@example.com | `/shop` (Ürünler) |

Üç rol için üç ayrı tarayıcı profili (ya da bir normal, bir gizli pencere ve bir başka tarayıcı) açık tutulursa sahneler arasında giriş-çıkış yapmak gerekmez. Sahne tablosundaki "giriş" adımları bu durumda yalnızca pencere değiştirmektir.

## Sahne tablosu

Konuşan alanları ekip tarafından doldurulur. Süreler saniyedir.

| No | Süre (sn) | Konuşan | Rol / hesap | Ekran yolu | Ekranda yapılan | Anlatım metni |
|---:|---:|---|---|---|---|---|
| 1 | 20 | ____ | Yok (giriş ekranı) | `/login` | Giriş ekranı açık; proje adı ve ekip adları alt yazı olarak verilir. | "Akıllı ERP, küçük ve orta ölçekli e-ticaret işletmeleri için ürün, stok, sipariş ve müşteri yönetimini tek yerde toplayan bir web uygulaması. Bu videoda bir siparişin müşteriden kargoya kadar yolculuğunu üç rolle izleyeceğiz." |
| 2 | 45 | ____ | Müşteri / musteri@example.com | `/login` → `/shop` → `/shop/products/:id` | Müşteri giriş yapar, "Ürün ara" kutusuna "Kablosuz Mouse" yazar, ürün detayını açar, "Adet" alanına S yazıp "Sepete Ekle", ardından "Sepete Git". | "Müşteri giriş yapınca mağazanın ürünler sayfası açılıyor. Ürünü arayıp detayına giriyoruz. Stok durumu kartta görünüyor; müşteri mevcut stoktan fazlasını sepete ekleyemez. Kalan bütün stoğu sepete ekliyoruz." |
| 3 | 30 | ____ | Müşteri / musteri@example.com | `/shop/cart` → `/shop/orders/:id` | "Teslimat Adresi" doldurulur, "Ödeme Yöntemi" olarak "Havale/EFT" seçilir, "Siparişi Tamamla". "Siparişiniz alındı!" şeridi ve "Onay Bekliyor" durumu gösterilir; sipariş kodu not edilir. | "Sepette ara toplamı ve genel toplamı görüyoruz. Adresi ve ödeme yöntemini seçip siparişi tamamlıyoruz. Sipariş 'Onay Bekliyor' durumunda oluştu. Stok bu aşamada düşmez; yönetici onaylayınca düşer." |
| 4 | 35 | ____ | Yönetici / yonetici@example.com | `/dashboard` → `/orders` | Genel Bakış kartları kısaca gösterilir ("Onay Bekleyen Sipariş" kartı). "Siparişler" sayfasında "Onay Bekliyor" sekmesi açılır; seed'deki "Onay bekleyen yeni sipariş" onaylanır ("Sipariş onaylandı, stok düşüldü."). | "Yönetici giriş yapınca genel bakış ekranı açılıyor: günlük ve aylık satış, onay bekleyen siparişler ve kritik stok. Onay bekleyen iki sipariş var ve ikisi de aynı mouse'u istiyor. Önce daha eski olanı onaylıyoruz; stok tek işlemde düşüldü." |
| 5 | 35 | ____ | Yönetici / yonetici@example.com | `/orders/:id` | Müşterinin siparişi açılır, "Onayla" ve pencerede "Onayla". "Stok yetersiz, sipariş onaylanamadı" penceresi: "İstenen" S, "Mevcut" S − 1. Pencere kapatılır; durum hâlâ "Onay Bekliyor". | "Şimdi müşterinin siparişini onaylamaya çalışıyoruz. Stok artık yetmiyor. Sistem siparişi onaylamıyor, hiçbir stoğu değiştirmiyor ve eksik ürünleri istenen ve mevcut miktarlarıyla gösteriyor. Aynı stoğa gelen iki onayda fazla satış olmaması deneylerimizin de konusuydu." |
| 6 | 45 | ____ | Depo Personeli / depo@example.com | `/stock` → `/stock/movements` | "Ürün adı veya SKU ile arayın" kutusuna `ELK-0001` yazılır (tek sonuçta pencere kendiliğinden açılabilir; açılmazsa satırdaki "Giriş"). "Stok İşlemi" penceresinde "Giriş", "Miktar" 20, "Açıklama" "Tedarikçi teslimatı – irsaliye 1024", "Kaydet". Ardından "Stok Hareketleri" sayfasında yeni satır (Önceki Stok, Yeni Stok, Yapan) gösterilir. | "Depo personeli tedarikçiden gelen ürünleri sisteme giriyor. Ürünü koduyla bulup yirmi adet giriş yapıyoruz. Her stok değişikliği kim, ne zaman, ne kadar bilgisiyle hareket geçmişine yazılıyor; önceki ve yeni stok burada görülüyor." |
| 7 | 25 | ____ | Yönetici / yonetici@example.com | `/orders/:id` | Sayfa yenilenir, "Onayla" ve pencerede "Onayla". "Sipariş onaylandı, stok düşüldü." mesajı; durum "Hazırlanıyor". | "Yönetici aynı siparişi yeniden onaylıyor. Bu kez stok yeterli: sipariş Hazırlanıyor durumuna geçti, stok düşüldü ve durum geçmişine kimin onayladığı yazıldı." |
| 8 | 35 | ____ | Depo Personeli / depo@example.com | `/orders` → `/orders/:id` | "Siparişler" sayfasında depo personelinin yalnızca "Hazırlanıyor" ve "Kargolandı" siparişleri gördüğü gösterilir. Sipariş açılır, "Kargoya Ver"; "Kargo Firması" "Aras Kargo", "Takip Numarası" `DEMO-2026-0001`, "Kargoya Ver". Durum "Kargolandı", "Kargo" kartında takip numarası. | "Depo personeli hazırlanan siparişleri görüyor. Siparişi kargoya verirken takip numarası zorunlu, kargo firması listeden seçilebiliyor. Sipariş Kargolandı durumuna geçti." |
| 9 | 30 | ____ | Müşteri / musteri@example.com | `/shop/orders` → `/shop/orders/:id` | "Siparişlerim" sayfasında sipariş "Kargolandı" görünür. Detayda "Kargo" kartı: kargo firması, "Takip Numarası" ve "Tahmini Teslim" aralığı. | "Müşteri Siparişlerim sayfasında siparişin kargolandığını görüyor. Detayda kargo firması, takip numarası ve tahmini teslim aralığı var. Tahmin, kargo tarihinden sonraki bir ile üç iş günüdür; hafta sonu sayılmaz." |
| 10 | 40 | ____ | Yönetici / yonetici@example.com | `/reports` | "Satış Raporu" sekmesi, tarih aralığı son 60 gün, "Gruplama: Ürün", "Listele". Ciro, maliyet, brüt kâr ve satılan adet sütunları gösterilir. "Excel'e Aktar" ile `.xlsx` iner ve Excel'de açılır. | "Yönetici raporlar sayfasında satış, stok ve sipariş raporlarını tarih aralığına göre listeleyebiliyor. Ürün bazında satış raporunda ciro, maliyet ve brüt kâr görünüyor. Aynı rapor tek tıkla Excel dosyası olarak iniyor." |
| 11 (isteğe bağlı) | 35 | ____ | Yönetici / yonetici@example.com | `/stock/critical` → `/purchase-orders/:id` | Bildirim zili açılır, varsa "Kritik stok" bildirimi gösterilir. "Kritik Stok" sayfasında "USB-C Hub Multiport" seçilir, "Satın Alma Taslağı Oluştur"; açılan taslakta tedarikçi, ürün ve önerilen miktar gösterilir. | "Stok minimum seviyenin altına düşünce yönetici ve depo personeli bildirim alıyor. Kritik stok listesinden ürünleri seçip tedarikçiye satın alma taslağı açabiliyoruz; önerilen miktar eksik miktar kadar." |
| 12 | 20 | ____ | Yönetici / yonetici@example.com | `/dashboard` | Genel Bakış'a dönülür; ekip adları ve depo adresi alt yazı. | "Gördüğümüz akış müşterinin siparişinden kargoya ve rapora kadar uçtan uca test ediliyor. Kaynak kod, kurulum adımları ve deney sonuçları depoda. İzlediğiniz için teşekkürler." |

### Süre toplamı

| Sürüm | Sahneler | Toplam |
|---|---|---|
| Kısa | 1–10 ve 12 | 20 + 45 + 30 + 35 + 35 + 45 + 25 + 35 + 30 + 40 + 20 = 360 sn (6 dk 0 sn) |
| Uzun | 1–12 | 360 + 35 = 395 sn (6 dk 35 sn) |

İki sürüm de 300–420 sn aralığındadır. Kayıt uzarsa önce 11. sahne çıkarılır, sonra 4. sahnedeki Genel Bakış gösterimi kısaltılır.

## Yolların ve hesapların kontrolü

Her sahnedeki yol `frontend/src/routes/router.tsx` içinde tanımlıdır:

| Yol | Erişebilen rol (router) |
|---|---|
| `/login` | Giriş yapmamış kullanıcı |
| `/shop`, `/shop/products/:id`, `/shop/cart`, `/shop/orders`, `/shop/orders/:id` | Müşteri |
| `/stock`, `/stock/movements`, `/stock/critical`, `/orders`, `/orders/:id`, `/purchase-orders/:id` | Yönetici ve Depo Personeli |
| `/dashboard`, `/reports` | Yalnızca Yönetici |

11. sahnedeki "Satın Alma Taslağı Oluştur" yalnızca yöneticiye açıktır (`docs/kullanici-kilavuzu.md`, "Kritik stok").

## Çekim öncesi hazırlık listesi

### Demo veritabanı

Deney veritabanlarının bulunduğu geliştirme bilgisayarında `docker compose down -v` çalıştırmayın: birimdeki bütün veritabanlarını siler. Çekim için tercihen ayrı bir bilgisayarda temiz bir klon kullanın.

- [ ] Temiz klonda ortam dosyası (README, "Hızlı başlangıç"):

  ```bash
  cp backend/.env.example backend/.env    # SECRET_KEY değerini değiştirin
  python -c "import secrets; print(secrets.token_urlsafe(32))"
  ```

- [ ] Kurulum ve demo verisi:

  ```bash
  docker compose up -d --build
  docker compose exec -e SEED_PASSWORD=Demo1234 backend python -m app.seed --with-orders
  ```

- [ ] Veritabanı daha önce Deney 1 pilotunda kullanıldıysa pilot verisini silin: `docker compose exec -e SEED_PASSWORD=Demo1234 backend python -m app.seed --cleanup-pilot`.
- [ ] Olist verisini bu veritabanına yüklemeyin: Olist siparişleri panelde salt okunurdur ve dashboard'u 2016–2018 tarihli verilerle doldurur.
- [ ] `http://localhost:5173` açılıyor; `http://localhost:8000/health` yanıt veriyor.
- [ ] `/stock` sayfasında Kablosuz Mouse stoğu (S) not edildi; seed'deki "Onay bekleyen yeni sipariş" hâlâ "Onay Bekliyor".
- [ ] 11. sahne çekilecekse: yönetici "Tedarikçiler" sayfasında bir tedarikçi ekledi ve "USB-C Hub Multiport" ürününün "Varsayılan Tedarikçi" alanına atadı (varsayılan tedarikçisi olmayan ürün taslağa eklenmez; `docs/kullanici-kilavuzu.md`, "Kritik stok").
- [ ] Bir prova çekimi yapıldı; ardından veritabanı sıfırlandı (aşağıda).

### Sıfırlama

Prova sonrası temiz duruma dönmek için hazır veritabanının dökümü alınır ve her çekimden önce geri yüklenir:

```bash
# hazır durumun dökümü (seed --with-orders sonrası, prova öncesi)
docker compose exec -T db pg_dump -U erp -Fc erp > demo-hazir.dump
# geri yükleme: arka uç durdurulur (açık bağlantılar geri yüklemeyi bozmasın), sonra yeniden başlatılır
docker compose stop backend
docker compose exec -T db pg_restore -U erp -d erp --clean --if-exists < demo-hazir.dump
docker compose start backend
```

PR #124 birleşince bu el komutları yerine oradaki demo komutları tercih edilmeli: `scripts/demo-hazirla.sh` (Windows'ta `.ps1`) dökümü `demo/demo.dump` dosyasına alır; `scripts/demo-sifirla.sh --yes erp` arka ucu durdurur, veritabanını silip dökümden yeniden oluşturur ve arka ucu yeniden başlatır.

Geri yüklemeden sonra tarayıcılarda çıkış yapıp yeniden girin (token sürümleri dökümdeki haline döner) ve müşteri sepetinin boş olduğunu kontrol edin (sepet tarayıcıda tutulur).

### Tarayıcı

- [ ] Üç rol için üç ayrı tarayıcı profili ya da pencere; her birinde ilgili hesapla giriş yapılmış.
- [ ] Yakınlaştırma %110–125; pencere 1920 × 1080; tam ekran ya da sekme çubuğu gizli.
- [ ] Yer imleri çubuğu, eklentiler ve otomatik doldurma önerileri kapalı; tarayıcı dili Türkçe.
- [ ] İndirmeler klasörü boş (10. sahnede inen Excel dosyası açılacak); Excel ya da LibreOffice hazır.

### Bilgisayar ve kayıt

- [ ] İşletim sistemi bildirimleri, sohbet uygulamaları ve e-posta kapalı (Windows: Odaklanma yardımı / Rahatsız Etmeyin).
- [ ] Ekran kaydı 1080p, 30 fps; mikrofon seviyesi denenmiş; sessiz oda.
- [ ] Fare imleci vurgusu açık (isteğe bağlı).
- [ ] Anlatım ekranla birlikte ya da sonradan seslendirme olarak kaydedilir; sahneler ayrı dosya olarak çekilip birleştirilebilir.
- [ ] Alt yazı: proje adı, ekip adları, depo adresi (1. ve 12. sahne).

Ekip kontrol etmeli:
- Seed sonrası Kablosuz Mouse stoğunun 3 olduğu ve 2. sahnede sepete S adet eklenebildiği (provada).
- 6. sahnede tek arama sonucunda stok işlemi penceresinin kendiliğinden açılıp açılmadığı (uçtan uca testte açılıyor; `e2e/tests/order-flow.spec.ts`).
- 11. sahnede zilde kritik stok bildiriminin görünüp görünmediği; görünmüyorsa zil adımı atlanır.
- Sahnelerin konuşmacıları ve anlatım metinlerinin son hali.
- Videonun teslim biçimi (dosya mı, bağlantı mı) ve yükleneceği yer.
