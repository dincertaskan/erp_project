# Amberp: Final Raporu (taslak)

> Bu belge final raporunun ilk taslağıdır. Her bölümün başında o bölümü yazacak kişi, sonunda ekibin kontrol etmesi gereken noktalar vardır. Rapordaki her sayının yanında kaynak dosyası yazılıdır; kaynağı gösterilemeyen sayı rapora girmez. Şablon verilirse içerik o biçime aktarılır.

## Kapak bilgisi

| Alan | Değer |
|---|---|
| Kurum | Doğuş Üniversitesi, Mühendislik ve Doğa Bilimleri Fakültesi, Yazılım Mühendisliği Bölümü |
| Ders | YM 491 Araştırma Projesi |
| Ürün adı | Amberp (proje önerisindeki adıyla Akıllı ERP) |
| Proje adı | Akıllı ERP: KOBİ Ölçeğindeki E-Ticaret İşletmeleri İçin Tutarlı Stok ve Sipariş Yönetimi Sağlayan Web Tabanlı Kurumsal Kaynak Planlama Sistemi |
| Ekip | Elanur Demir (202303011044), Dinçer Taşkan (202303011123), Sevinç Sude Eker (202203011063), Mert Nuri Taş (202203011046), Burhan Aybi (202203011065) |
| Danışman | Prof. Dr. Aynur Uysal (GAB 1.0 kapağı ve Talimat YM491-INST-001 onay alanı) |
| Koordinatör öğretim elemanı | Dr. Öğr. Üyesi Mustafa Zahit Gürbüz (Proje Öneri Formu) |
| Teslim tarihi | 21 Aralık 2026 |
| Depo | ____ (GitHub adresi) |

Ekip kontrol etmeli:
- Danışman ve koordinatör adlarının kapakta nasıl yazılacağı (iki belge farklı kişiyi gösteriyor; ikisi de mi yazılmalı?).
- Depo adresi ve teslim edilen sürüm (etiket ya da commit).
- Kapaktaki proje adı onaylı öneri formundaki haliyle bırakıldı; ürün adı Amberp ayrı satırda verildi. Kapakta proje adının öneri formundaki haliyle mi, Amberp adıyla mı verileceği danışmana sorulmalı.

## İçindekiler

1. Giriş ve amaç
2. İlgili çalışmalar
3. Gereksinimler
4. Tasarım ve mimari
5. Uygulama
6. Deneyler ve sonuçları
7. Test ve güvenlik
8. Sınırlamalar
9. Sonuç ve gelecek çalışmalar
10. Yapay zekâ araçlarının kullanımı

Kaynakça

---

## 1. Giriş ve amaç

Yazacak kişi: ____

### 1.1 Problem

Küçük ve orta ölçekli e-ticaret işletmeleri ürün, stok, sipariş ve müşteri bilgilerini çoğunlukla elektronik tablolarla ve satış kanallarının ayrı panelleriyle yönetir. Bu dağınık yapı stokta olmayan ürünün satılmasına (fazla satış), stok değişikliklerinin izlenememesine ve raporların elle hazırlanmasına yol açar. Ticari ERP ürünleri bu ölçek için maliyetli, açık kaynak alternatifler ise geniş modül yapıları nedeniyle karmaşıktır (Proje Öneri Formu, 1.1).

Fazla satış yalnızca elle yapılan işlerden kaynaklanmaz: aynı ürün için eşzamanlı gelen iki sipariş onayı, uygun eşzamanlılık denetimi yoksa ikisi de stoğu yeterli görüp onaylanabilir. Bu, veritabanı literatüründe "kayıp güncelleme" olarak bilinen sorundur [3], [4].

### 1.2 Amaç

Projenin amacı, KOBİ ölçeğindeki e-ticaret işletmelerinin ürün, stok, sipariş ve müşteri süreçlerini tek bir web uygulamasından, rol tabanlı yetkilerle ve tutarlı stok bilgisiyle yönetmesini sağlayan bir ERP sistemi geliştirmek ve bu sistemin temel mühendislik kararlarını deneysel olarak doğrulamaktır (Proje Öneri Formu, 1.2).

### 1.3 Araştırma soruları ve hipotezler

Araştırma soruları ve hipotezler onaylı Proje Öneri Formu'ndaki haliyle verilmiştir.

- **AS1:** Eşzamanlı sipariş onaylarında hangi eşzamanlılık denetimi stratejisi, fazla satışı önlerken yanıt süresini en az artırır?
  - **H1:** İşlem içinde satır düzeyinde kilit (SELECT ... FOR UPDATE) veya iyimser kilit (sürüm alanı) kullanıldığında fazla satış sayısı sıfırdır; kilitsiz stratejide eşzamanlı istek sayısı arttıkça fazla satış görülür.
- **AS2:** Yaklaşık 100 bin siparişlik gerçek bir e-ticaret veri setinde yönetici paneli ve rapor sorguları kabul edilebilir sürede yanıt verebilir mi?
  - **H2:** Uygun indekslerle yönetici paneli ve rapor sorgularının yanıt süresi 2 saniyenin altındadır ve indekssiz duruma göre istatistiksel olarak anlamlı biçimde düşüktür.
- **AS3:** Geliştirilen sistem, hedef kullanıcılar tarafından kullanılabilir bulunmakta mıdır?
  - **H3:** Sistemin Sistem Kullanılabilirlik Ölçeği (SUS) puanı, literatürde ortalama kabul edilen 68 puanın üzerindedir [5], [6].

### 1.4 Hedefler

Hedefler Proje Öneri Formu'ndan (1.2) alınmıştır; 21 Aralık 2026 itibarıyla durumları 9. bölümde verilmiştir.

| No | Hedef | Ölçüt |
|---|---|---|
| 1 | İşlevsellik | GAB'daki 17 zorunlu işlevsel gereksinimin tamamı çalışır durumda |
| 2 | Stok tutarlılığı | 100 eşzamanlı sipariş onayında fazla satış sıfır; hiçbir işlem stoğu negatife düşüremez |
| 3 | Performans | ~100 bin siparişle panel ve rapor sorguları 2 sn, listeleme ekranları 1 sn altında |
| 4 | Güvenlik | Rol yetkilerinin otomatik testlerle doğrulanması; OWASP Top 10 [7] erişim kontrolü ve kimlik doğrulama önlemleri |
| 5 | Kullanılabilirlik | En az 10 katılımcıyla SUS > 68, temel görevlerde tamamlama oranı > %90 |
| 6 | Kalite ve teslim edilebilirlik | Kritik akışların otomatik testlerle kapsanması; README adımlarıyla Docker Compose kurulumu |
| 7 | Bitirme projesine hazırlık | Talep tahmini için sipariş verisinin kullanılabilir yapıda saklanması ve Olist veri setiyle doldurulması |

### 1.5 Kapsam

Kapsamda ürün ve kategori yönetimi, stok giriş-çıkışı ve hareket geçmişi, müşteri yönetimi, sipariş yaşam döngüsü, müşteri arayüzü, yönetici paneli ve raporlama vardır. Muhasebe, insan kaynakları, ödeme ve kargo entegrasyonları kapsam dışıdır. Yapay zekâ destekli talep tahmini, stok önerisi, dinamik fiyat önerisi ve doğal dille rapor sorgulama bitirme projesine (2. dönem) bırakılmıştır (Proje Öneri Formu 1.1; Talimat YM491-INST-001, Açıklama).

### 1.6 Raporun yapısı

2. bölüm ilgili çalışmaları, 3. bölüm gereksinimleri ve karşılanma durumlarını, 4. bölüm mimariyi, 5. bölüm uygulamayı, 6. bölüm üç deneyi, 7. bölüm test ve güvenlik çalışmalarını, 8. bölüm sınırlamaları, 9. bölüm sonuçları ve bitirme projesi planını anlatır.

Ekip kontrol etmeli:
- Giriş metninin öneri formundaki ifadelerle çelişmediği; araştırma soruları ve hipotezlerin form metniyle harfi harfine aynı olduğu.
- ARA-101 kararı danışmanla verildikten sonra 1.3'ün değişip değişmeyeceği (karar verilene kadar AS1–AS3 korunur).

---

## 2. İlgili çalışmalar

Yazacak kişi: ____

Bu bölüm şimdilik bir kaynakça iskeletidir. Kaynaklar yalnızca onaylı belgelerden (Proje Öneri Formu, GAB 1.0, Talimat) alınmıştır; yeni kaynak eklenmemiştir.

### 2.1 ERP sistemleri ve KOBİ'ler

- ERP sistemleri satın alma, stok, satış ve finans süreçlerini ortak bir veritabanında bütünleştirir [1].
- Elektronik tabloların hataya açık olduğu uzun süredir bilinmektedir [2]. Elle güncellenen stok tablosu sipariş anında düşmediği için fazla satışa yol açar.
- Odoo ve ERPNext gibi açık kaynak ERP'ler öneri formunda örnek olarak geçer; formda bunlar için kaynak gösterilmemiştir.

### 2.2 Eşzamanlılık denetimi

- Kayıp güncelleme ve eşzamanlılık denetimi yöntemleri [3].
- PostgreSQL'in işlem yalıtım düzeyleri ve satır kilitleri [4]. Deney 1'deki kötümser (SELECT ... FOR UPDATE) ve iyimser (sürüm alanı) stratejiler bu iki kaynağa dayanır.

### 2.3 Kullanılabilirlik ölçümü

- SUS ölçeği [5], 68 puanın ortalama kabul edilmesi [6] ve Türkçe uyarlaması SUS-TR [30]. Deney 3 bu kaynaklara dayanır.

### 2.4 Yazılım mühendisliği süreci, mimari ve güvenlik

- Nesne yönelimli yazılım mühendisliği süreci ve kullanım durumu modeli [8], yazılım mühendisliği ve kod incelemesi [9], gereksinim belirtimi (IEEE 830 [13], ISO/IEC/IEEE 29148 [14]), kalite modeli (ISO/IEC 25010 [15]), kullanım durumu yazımı [16] ve UML [17].
- REST mimari ilkeleri [10], JWT [11], OWASP Top 10 [7].

### 2.5 Bitirme projesine yönelik kaynaklar (GAB 1.5)

- Talep tahmini: Hyndman ve Athanasopoulos [18], Box ve Jenkins [19], LightGBM [20], LSTM [21], M5 yarışması [22].
- Tahmin açıklanabilirliği [23], dinamik fiyatlama [24], doğal dilden SQL'e (Spider) [25].

### 2.6 Veri

- Olist Brazilian E-Commerce Public Dataset [12].

Ekip kontrol etmeli:
- Bu bölüm madde listesinden düz metne çevrilmeli; her kaynak için bir iki cümlelik değerlendirme yazılmalı.
- Odoo ve ERPNext için kaynak gösterilecekse eklenmeli; gösterilmeyecekse cümle kaynaksız bırakılmamalı.
- Raporda kullanılan ama onaylı belgelerde kaynağı olmayan yöntemler: Kruskal-Wallis, Dunn testi ve Holm düzeltmesi, Mann-Whitney U, Cliff's δ, bootstrap güven aralığı, conformal kalibrasyon (CQR), kritik kantil (newsvendor), Chronos-2 modeli, birliktelik kuralları (support/confidence/lift), Locust, Playwright. Bunlar için kaynak eklenmeli ya da metinden kaynak gerektiren iddialar çıkarılmalı.

---

## 3. Gereksinimler

Yazacak kişi: ____

Gereksinimler GAB 1.0'da (Ekim 2026) tanımlanmıştır: 25 işlevsel gereksinim (FR-01 – FR-25), işlevsel olmayan gereksinimler (3.3) ve senaryolar, kullanım durumları, nesne ve dinamik modeller. Öncelikler: "Zorunlu" 1. dönem sonunda mutlaka çalışması gereken, "İstenen" zaman kalırsa yapılacak, "Bitirme Projesi" 2. döneme bırakılan gereksinimdir (GAB 3.2). 1. dönemde eklenen özellikler GAB 1.1 değişiklik listesinde (`docs/teslim/gab-1.1-degisiklikler.md`, PR #123) FR-26 – FR-40 olarak eklenmektedir.

### 3.1 İşlevsel gereksinimler ve karşılanma durumu

| No | Alan | Gereksinim (kısaltılmış) | Öncelik | Durum | Depodaki kanıt |
|---|---|---|---|---|---|
| FR-01 | Kimlik | Kayıt; yeni kayıt müşteri rolü alır | Zorunlu | Karşılandı | `backend/tests/test_auth.py`, `e2e/tests/order-flow.spec.ts` |
| FR-02 | Kimlik | Giriş ve çıkış | Zorunlu | Karşılandı | `backend/tests/test_auth.py` |
| FR-03 | Kimlik | Profil ve şifre güncelleme | İstenen | Karşılandı | `/profile`, `/profile/password` sayfaları |
| FR-04 | Kullanıcı | Kullanıcı listeleme, rol atama, pasife alma | Zorunlu | Karşılandı | `backend/tests/test_users.py` |
| FR-05 | Ürün | Kategori ekleme, düzenleme, pasife alma | Zorunlu | Karşılandı | `backend/tests/test_categories.py` |
| FR-06 | Ürün | Ürün ekleme ve düzenleme (SKU, fiyat, maliyet, kritik eşik, görsel) | Zorunlu | Karşılandı | `backend/tests/test_products.py` |
| FR-07 | Ürün | Arama, filtreleme, sayfalama | Zorunlu | Karşılandı | `backend/tests/test_search.py` |
| FR-08 | Stok | Açıklamalı stok girişi ve çıkışı | Zorunlu | Karşılandı | `backend/tests/test_stock.py` |
| FR-09 | Stok | Her stok değişikliğinin hareket kaydı | Zorunlu | Karşılandı | `services/stock_ledger.py` (bkz. `docs/mimari.md`) |
| FR-10 | Stok | Kritik stok işaretleme ve listeleme | Zorunlu | Karşılandı | `docs/kullanici-kilavuzu.md`, "Kritik stok" |
| FR-11 | Müşteri | Müşteri yönetimi ve sipariş geçmişi | Zorunlu | Karşılandı | `backend/tests/test_customers.py` |
| FR-12 | Sipariş | Sepetten sipariş; müşteri adına sipariş | Zorunlu | Karşılandı | `backend/tests/test_shop.py`, `test_orders.py` |
| FR-13 | Sipariş | Yalnızca tanımlı durum geçişleri | Zorunlu | Karşılandı | `backend/tests/test_orders.py` |
| FR-14 | Sipariş | Onayda stok düşme; yetersizse ret ve eksik ürünler | Zorunlu | Karşılandı | `docs/mimari.md`, "Sipariş onayı"; `e2e/tests/order-flow.spec.ts` |
| FR-15 | Sipariş | Hazırlanan siparişin iptalinde stok iadesi | Zorunlu | Karşılandı | `backend/tests/test_orders.py` |
| FR-16 | Sipariş | Müşteri yalnızca kendi siparişini görür, onay öncesi iptal eder | Zorunlu | Karşılandı | `docs/guvenlik-kontrolu.md`, A01 (IDOR) |
| FR-17 | Dashboard | Satış tutarı, en çok satanlar, kritik stok, son siparişler | Zorunlu | Karşılandı | `backend/tests/test_dashboard.py` |
| FR-18 | Rapor | Tarih aralıklı raporlar ve Excel çıktısı | İstenen | Karşılandı | `backend/tests/test_reports.py`, `test_xlsx.py` |
| FR-19 | Veri | Olist aktarım betiği | Zorunlu | Karşılandı | `backend/tests/test_olist_import.py`; README "Olist verisi" |
| FR-20 | Yapay zekâ | Kategori bazında 4 haftalık talep tahmini, model karşılaştırması | Bitirme Projesi | Ön çalışma yapıldı | PBI-42, PBI-45 (bkz. 9.3) |
| FR-21 | Yapay zekâ | Stoksuz kalma riski ve önerilen sipariş miktarı | Bitirme Projesi | Ön çalışma yapıldı | PBI-46, PBI-47 |
| FR-22 | Yapay zekâ | Tahminin dayandığı etkenler | Bitirme Projesi | Yapılmadı | |
| FR-23 | Yapay zekâ | Fiyat önerisi | Bitirme Projesi | Yapılmadı | |
| FR-24 | Yapay zekâ | Türkçe soruyla rapor sorgulama | Bitirme Projesi | Ön çalışma yapıldı | PBI-49 (asistan) |
| FR-25 | Bildirim | Kritik stok ve tahmin uyarılarının e-postayla gönderimi | Bitirme Projesi | Kısmen: uygulama içi bildirim var, e-posta yok | PBI-51 |

### 3.2 İşlevsel olmayan gereksinimler

| GAB maddesi | Gereksinim | Durum ve kaynak |
|---|---|---|
| 3.3.2 Güvenilirlik | Sipariş onayı ve stok düşme tek işlemde; stok negatife düşmez | Karşılandı: `docs/mimari.md`, "Sipariş onayı"; Deney 1 (6.1) |
| 3.3.3 Performans | Listeleme ekranları 2 sn, dashboard 3 sn altında; en az 20 eşzamanlı kullanıcı | Karşılandı: Locust yük testi, 100 kullanıcıda p95 100 ms, hata %0 (kaynak: `experiments/results/README.md`, Genel yük testi) |
| 3.3.4 Desteklenebilirlik | Katmanlı yapı, Alembic, CI'da testler, Swagger | Karşılandı: `docs/mimari.md`; `.github/workflows/ci.yml` |
| 3.3.5 Uygulama | React, TypeScript, Vite, Ant Design; FastAPI, SQLAlchemy, Alembic; PostgreSQL; Docker Compose | Karşılandı: README |
| 3.3.6 Arayüz | REST/JSON; CSV okuma; Excel çıktısı; tahmin modülüne açılan sipariş verisi | Karşılandı; tahmin modülü için `forecasts` tablosu ve `POST /forecasts/run` (`docs/kurulum-ve-isletim.md`, "Haftalık tahminler") |
| 3.3.7 Ambalaj | Compose dosyası, `.env.example`, README, aktarım betiği, kullanıcı kılavuzu, demo videosu | Demo videosu dışında karşılandı; video senaryosu `docs/teslim/demo-videosu-senaryosu.md` |
| 3.3.8 Yasal | Gerçek kişisel veri yok; veri seti ve kütüphane lisansları belgelenir | Karşılandı: README "Lisans", `docs/lisanslar.md` |
| 3.3.1 Kullanılabilirlik | Türkçe arayüz, anlaşılır hata mesajları, masaüstü ve tablet | Ölçümü Deney 3'e bağlı (6.3) |

Ekip kontrol etmeli:
- FR tablosundaki her "Karşılandı" satırı için gösterilen test dosyasının gerçekten o gereksinimi sınadığı (dosya adları depodan alındı, içerik tek tek eşleştirilmedi).
- FR-20, FR-21, FR-24 ve FR-25 için "ön çalışma" ifadesinin danışmanın beklentisiyle uyumlu olduğu (bu gereksinimler 2. döneme bırakılmıştı).
- GAB'ın son sürüme güncellenmesi (Talimat adım 32) yapıldı mı; yapıldıysa sürüm numarası.

---

## 4. Tasarım ve mimari

Yazacak kişi: ____

Bu bölümün ayrıntılı hali ve diyagramları `docs/mimari.md` dosyasındadır; diyagramlar Mermaid ile yazılmıştır ve GitHub'da çizilir. Rapora aktarılırken diyagramların görüntüsü alınmalıdır.

### 4.1 Bileşenler

Sistem üç katmanlı bir istemci-sunucu mimarisidir: React + TypeScript + Ant Design önyüzü, FastAPI arka ucu ve PostgreSQL 16 veritabanı. Önyüz bütün API isteklerini `/api` önekiyle gönderir; bu önek geliştirmede Vite geliştirme sunucusunda, üretimde nginx'te kaldırılır. Kimlik doğrulama `Authorization: Bearer <token>` başlığıyla yapılır, çerez kullanılmaz. Üretimde dışarıya yalnızca nginx açılır; veritabanı ve arka uç port açmaz (`docs/mimari.md`, "Bileşenler").

Diyagram: `docs/mimari.md`, "Bileşenler".

### 4.2 Arka uç katmanları

Arka uç `controllers → services → repositories → models` katmanlarından oluşur; her katman yalnızca altındakini kullanır. Rol denetimi `core/deps.py` içindeki `require_roles` ile denetleyici katmanında yapılır. Stok miktarını değiştiren her işlem (elle giriş ve çıkış, sipariş onayı, iptal iadesi, satın alma teslimi, sayım düzeltmesi) tek bir modülden, `services/stock_ledger.py`'den geçer; kilit stratejisi (`STOCK_STRATEGY`) burada uygulanır ve stok hareketi burada yazılır. Yönetim işlemleri `services/audit.py` ile işlem geçmişine yazılır.

Diyagram: `docs/mimari.md`, "Arka uç katmanları".

### 4.3 Sipariş onayı akışı

Onay tek bir veritabanı işlemidir. Sipariş satırı `FOR UPDATE` ile kilitlenir; ürün satırları kimlik sırasıyla kilitlenir (kötümser strateji, varsayılan). Bir kalemde bile stok yetmezse hiçbir şey değişmez ve bütün eksik kalemler birlikte bildirilir (409 `INSUFFICIENT_STOCK`). Stok yeterliyse her kalem için stok düşülür, `order_out` hareketi yazılır, sipariş "Hazırlanıyor" olur ve durum geçmişine satır eklenir; hepsi tek commit'tedir.

Diyagram: `docs/mimari.md`, "Sipariş onayı" (sıralama diyagramı).

### 4.4 Veri modeli

Ana tablolar: `users`, `customers`, `categories`, `products`, `stock_movements`, `orders`, `order_items`, `order_status_history`, `audit_logs`, `suppliers`, `purchase_orders`, `purchase_order_lines`, `purchase_order_status_history`, `notifications`, `forecasts`, `stock_counts`, `stock_count_lines`, `stock_recommendations`, `demand_requests` ("Stoğa gelince haber ver" talepleri), `product_associations`, `category_associations` (birlikte alınan ürünler), `login_attempts`. Sipariş ve satın alma kodları için yıllık sayaç tabloları da vardır (`order_code_counters`, `purchase_order_code_counters`). Olist'ten aktarılan kayıtlar `source` sütunuyla ayrılır ve panelde salt okunurdur. Şema Alembic göçleriyle sürümlenir.

Diyagram: `docs/mimari.md`, "Veri modeli" (ER diyagramı).

### 4.5 Tasarım kararları

- **Kötümser kilit varsayılan strateji:** Deney 1'de fazla satış yapmayan iki stratejiden satılabilecek stoğun tamamını satan ve daha yüksek başarılı onay hızı verendir (6.1).
- **Kimlik doğrulama başlıkla, çerezsiz:** CSRF koruması gerektirmez; bedeli token'ın `localStorage`'da tutulmasıdır (8.2).
- **Göçler üretimde ayrı adımda:** tek seferlik `migrate` servisi; birden fazla arka uç kopyası göçleri aynı anda uygulamaz (`docs/kurulum-ve-isletim.md`, "Üretim kurulumu").
- **Zamanlanmış işler komutla:** tahmin, yeniden sipariş noktası, birliktelik kuralları ve geciken satın alma bildirimleri uygulama içi zamanlayıcı yerine komutla (cron) çalışır; birden fazla worker'da işin tekrarlanmaması için (`docs/kurulum-ve-isletim.md`).

Ekip kontrol etmeli:
- Rapora girecek diyagramların görüntüleri ve numaralandırılması (Şekil 1, 2, ...).
- Figma ekran tasarımlarının ve İlerleme Raporu'ndaki ER diyagramının rapora eklenip eklenmeyeceği.

---

## 5. Uygulama

Yazacak kişi: ____

### 5.1 Teknolojiler

| Katman | Teknoloji (kaynak: README) |
|---|---|
| Önyüz | React, TypeScript, Vite, Ant Design |
| Arka uç | Python 3.12, FastAPI, SQLAlchemy, Alembic |
| Veritabanı | PostgreSQL 16 |
| Altyapı | Docker Compose, GitHub Actions |

### 5.2 Rollere göre işlevler

Ayrıntılı ekranlar ve adımlar `docs/kullanici-kilavuzu.md` dosyasındadır.

- **Müşteri:** kayıt, katalogda arama ve filtreleme, sepet, sipariş verme, siparişleri izleme (kargo firması, takip numarası, tahmini teslim aralığı), onay beklerken iptal.
- **Depo personeli:** stok girişi ve çıkışı, stok hareketleri, kritik stok listesi, stok sayımı, satın alma siparişini teslim alma, siparişleri takip numarasıyla kargoya verme, toplama listesi ve toplu kargo.
- **Yönetici:** genel bakış (dashboard), ürün ve kategori yönetimi, tedarikçiler ve satın alma, sipariş onayı ve yetersiz stoğun çözülmesi, müşteri adına sipariş, müşteri yönetimi ve davet kodu, satış/stok/sipariş raporları ve Excel çıktısı, kullanıcı rolü atama, işlem geçmişi.

### 5.3 Olist verisinin aktarımı

Olist veri seti `python -m app.olist` komutuyla aktarılır; aktarım tekrar çalıştırılabilir. Ölçümlerde kullanılan veritabanında 98.666 sipariş ve 102.425 sipariş kalemi vardır (kaynak: `experiments/results/README.md`, Deney 2). Olist'te olmayan alanlar sentetiktir: ürün adı, satış fiyatı (satırların medyanı), maliyet (satış fiyatının %60'ı), stok ve kritik eşik, müşteri adı ve e-postası (kaynak: README, "Olist verisi"). Veri seti CC BY-NC-SA 4.0 lisanslıdır ve depoya eklenmez (README, "Lisans"). Olist verisinde ürün fotoğrafı bulunmadığından kategori bazlı temsilî fotoğraflar kullanılmıştır; fotoğrafların kaynakları ve lisansları `frontend/public/kategori-gorselleri/KAYNAKLAR.md` dosyasındadır.

### 5.4 Akıllı stok özellikleri (PBI-45 – PBI-58)

Bu özellikler Talimat'ta 2. döneme bırakılan yapay zekâ işlerine hazırlık ve stok işlemlerini güçlendirme amacıyla eklendi. Kısa liste:

| PBI | Özellik | Kaynak |
|---|---|---|
| PBI-45 | Kategori bazlı haftalık talep tahmini (`forecasts` tablosu, `python -m app.forecasts`, `POST /forecasts/run`) | README, "Haftalık tahminler" |
| PBI-46 | Stok önerileri ekranı (`/stock/recommendations`), onay bekleyen öneri bildirimi | `docs/api.md` |
| PBI-47 | Dinamik yeniden sipariş noktası (satış geçmişinden kritik eşik; varsayılan kapalı) | README, "Dinamik yeniden sipariş noktası" |
| PBI-48 | Tedarikçiler ve satın alma siparişleri; kritik stoktan satın alma taslağı | `docs/kullanici-kilavuzu.md`, "Tedarikçiler ve satın alma" |
| PBI-49 | Stok ve raporlar için salt okunur, Türkçe soru alan asistan (`/assistant`) | `frontend/src/routes/router.tsx` |
| PBI-50 | Stok hareketi anomali tespiti (`GET /stock/anomalies`) | `docs/api.md` |
| PBI-51 | Uygulama içi bildirim merkezi (kritik stok, geciken satın alma, onay bekleyen öneri) | `docs/mimari.md` |
| PBI-54 | "Stoğa gelince haber ver" talepleri | `backend/app` (model `demand`) |
| PBI-55 | "Bunu alanlar bunları da aldı" önerileri (birliktelik kuralları) | README, "Birlikte alınan ürünler" |
| PBI-56 | Yazdırılabilir toplama listesi ve toplu kargo | `docs/kullanici-kilavuzu.md`, "Siparişleri kargolama" |
| PBI-57 | Stok sayfasında kamera ile barkod okuma | commit `d234129` |
| PBI-58 | Stok sayımı | `docs/kullanici-kilavuzu.md`, "Stok sayımı" |

Birliktelik önerileri için ölçüm: Olist sepetlerinin yalnızca %3,29'u birden çok farklı ürün içerir; varsayılan eşiklerle 206 ürün çifti (412 kural) çıkar ve ürünlerin %0,95'i en az bir kurala sahiptir. Bu yüzden önerilerin çoğu kategori eşleşmesinden gelir (kaynak: `experiments/results/README.md`, Birliktelik analizi).

### 5.5 Geliştirme süreci

Kod `main` ve `dev` dallarında geliştirilir. 21.11.2026'dan (#10) bu yana değişiklikler PR ile `dev`'e alınır; istisna olarak 06.12.2026'da `feat/pbi-49` dalı PR açılmadan yedi kez doğrudan `dev`'e birleştirildi ve bu dal sonra #103 ile `main`'e alındı. Proje başındaki (Eylül 2026) ilk commit'ler de doğrudan gönderilmiştir. `dev` ve `main` dallarında dal koruması tanımlı değildir. Her PR'da GitHub Actions şu denetimleri çalıştırır: ruff, pytest ve kapsam eşiği, `alembic check`, `pip-audit`; oxlint, prettier, tsc, Vitest ve kapsam eşikleri, derleme, `npm audit`; ayrıca gerçek tarayıcıyla uçtan uca testler (kaynak: README, "Testler ve kod denetimi"; `.github/workflows/ci.yml`, `.github/workflows/e2e.yml`). Bağımlılık güncellemeleri Dependabot ile gelir.

Ekip kontrol etmeli:
- PBI-52 ve PBI-53'ün ne olduğu ve rapora girip girmeyeceği (depoda bu numaralara referans bulunamadı).
- 5.4'teki özelliklerin 1. dönem kapsamı dışında olduğunun danışmana nasıl anlatılacağı (Talimat bu işleri 2. döneme bırakıyor).
- Ekip üyelerinin katkı dağılımı (PBI-33, "Ekip ve katkılar") rapora eklenecekse kaynağı.

---

## 6. Deneyler ve sonuçları

Yazacak kişi: ____

Bütün sonuçlar `experiments/results/` klasöründeki dosyalardan alınmıştır. Ölçüm ortamları `ortam-*.txt` dosyalarındadır. Deney 1 ve Deney 2 ikişer kez ölçülmüştür; ilk ölçümlerdeki yöntem sorunları (ısınma yok, sabit sıra, sadeleştirilmiş SQL) tekrar ölçümlerinde giderilmiştir. Raporda ana sonuç olarak tekrar ölçümleri kullanılır; ilk ölçümler doğrulayıcı olarak anılır.

### 6.1 Deney 1: Eşzamanlı onayda stok tutarlılığı (AS1, H1)

**Tasarım.** 3 strateji (`none`: kilitsiz, `pessimistic`: SELECT ... FOR UPDATE, `optimistic`: sürüm alanı ve 3 deneme) × 3 eşzamanlılık düzeyi (10 / 50 / 100 eşzamanlı onay) × 30 tekrar. Her koşuda başlangıç stoğu eşzamanlı istek sayısının yarısıdır, yani talep stoktan fazladır. 4 uvicorn worker, worker başına bağlantı havuzu 10 + 12 (kaynak: `experiments/results/README.md`, Deney 1 ve Deney 1 tekrarı).

Tekrar ölçümünde (`deney1-v2.csv`, 28.11.2026) her koşulun başında 2 ısınma koşusu yapıldı ve analizden çıkarıldı; 9 koşul tohumlu rastgele sırayla çalıştı (tohum 20261128); istek düzeyinde süre tutuldu; her sipariş ayrı bir müşteriye aitti; veritabanı sıfırdan kuruldu (kaynak: `experiments/results/README.md`, Deney 1 tekrarı).

İstekler Locust yerine `httpx` ile aynı anda gönderildi; her koşuda tam N isteğin birlikte başlaması için (kaynak: `experiments/README.md`, Deney 1).

**Sonuçlar (tekrar ölçümü).** Kaynak: `experiments/results/README.md`, Deney 1 tekrarı; `deney1-v2.csv`, `deney1-v2-ozet.txt`.

| Strateji | N | Başarılı onay (ort.) | Fazla satış | Başarısız oran | p95 medyan (ms) | Başarılı onay p95 medyan (ms) | Başarılı onay/sn (medyan) |
|---|---:|---:|---:|---:|---:|---:|---:|
| none | 10 | 10,0 | 5 | 0 | 169 | 169 | 56,5 |
| none | 50 | 50,0 | 25 | 0 | 783 | 783 | 59,7 |
| none | 100 | 100,0 | 50 | 0 | 1.813 | 1.813 | 51,3 |
| pessimistic | 10 | 5,0 | 0 | 0 | 111 | 108 | 42,9 |
| pessimistic | 50 | 25,0 | 0 | 0 | 777 | 722 | 30,9 |
| pessimistic | 100 | 50,0 | 0 | 0 | 1.500 | 1.514 | 31,6 |
| optimistic | 10 | 4,6 | 0 | 0,50 | 239 | 238 | 17,4 |
| optimistic | 50 | 11,0 | 0 | 0,78 | 1.154 | 1.127 | 9,1 |
| optimistic | 100 | 15,3 | 0 | 0,85 | 3.532 | 3.525 | 4,1 |

**İstatistik.** Her N düzeyinde stratejiler arası p95 farkı anlamlıdır (Kruskal-Wallis p < 0,001, ε² 0,58–0,88). N=50'de pessimistic ile none arasındaki fark anlamlı değildir (p = 0,93). optimistic'in p95 süresi her düzeyde en uzundur (pessimistic'e karşı |δ| ≥ 0,90) (kaynak: `experiments/results/README.md`, Deney 1 tekrarı, Bulgular; `deney1-v2-ozet.txt`).

**Bulgular.**
- Kilitsiz strateji her koşulda stoğun iki katını sattı: fazla satış N=10, 50, 100'de 5, 25, 50 (kaynak: aynı tablo). Kilitli iki strateji hiç fazla satış yapmadı. İlk ölçümde de (`deney1.csv`, 270 koşu) aynı doğruluk sonucu çıktı (kaynak: `experiments/results/README.md`, Deney 1).
- pessimistic satılabilecek stoğun tamamını sattı ve saniyede 31–43 başarılı onay verdi; optimistic N=100'de isteklerin %85'ini reddetti ve saniyede yalnızca 4 başarılı onay verebildi (kaynak: aynı).
- Mutlak süreler ilk ölçümden uzundur (pessimistic N=100'de p95 785 ms'den 1.500 ms'ye); onay artık müşteri istatistiklerini ve işlem geçmişini de aynı işlemde yazıyor. İki ölçümün mutlak süreleri karşılaştırılmamalı; sıralama ve doğruluk sonuçları karşılaştırılabilir (kaynak: `experiments/results/README.md`, Deney 1 tekrarı).
- Ölçüm sırasında bir hata bulundu ve düzeltildi: stok yetmeyince onay 409 dönüyor ama işlem geri alınmıyordu, kilit 60 sn tutuluyordu (#87). Tablodaki koşuların hepsi düzeltmeden sonradır (kaynak: aynı).

**H1 değerlendirmesi.** Desteklendi. Kilitli iki stratejinin hiçbir koşusunda, ne ilk ölçümde (`deney1.csv`) ne tekrar ölçümünde (`deney1-v2.csv`), fazla satış görülmedi; kilitsiz stratejide fazla satış eşzamanlı istek sayısıyla arttı (5 → 25 → 50).

**AS1 yanıtı.** Bu iş yükünde (tek üründe yoğun çakışma) kötümser kilit fazla satışı önlerken en düşük ya da en düşüğe eşit p95 süresini ve en yüksek başarılı onay hızını verdi. İyimser kilit yoğun çakışmada yeniden denemeleri tüketip istekleri reddettiği için uygun değildir. Uygulamada varsayılan strateji kötümser kilittir.

### 6.2 Deney 2: Panel ve rapor sorgularının performansı (AS2, H2)

**Tasarım.** Veri: Olist (98.666 sipariş, 102.425 kalem). İndeksli ve indekssiz koşul; `EXPLAIN (ANALYZE, BUFFERS)`, koşul başına 30 tekrar. İki koşulun ölçümleri eşleştirilmiş olmadığından karşılaştırma Mann-Whitney U testiyle yapıldı; etki büyüklüğü Cliff's δ, hızlanma için bootstrap %95 güven aralığı, p değerlerine Holm düzeltmesi (kaynak: `experiments/results/README.md`, Deney 2).

Tekrar ölçümünde araç 11 uç noktanın servis katmanını çağırıp ORM'in gönderdiği 31 sorguyu yakaladı ve aynı metni ölçtü; ayrıca aynı uç noktaların HTTP yanıt süreleri ölçüldü (kaynak: `experiments/results/README.md`, Deney 2 tekrarı).

**Sonuçlar (tekrar ölçümü).** Kaynak: `experiments/results/README.md`, Deney 2 tekrarı; `deney2-v2.csv`, `deney2-http.csv`, `deney2-v2-ozet.txt`.

| Uç nokta (sorgu sayısı) | İndeksli (ms) | İndekssiz (ms) | Hızlanma (sorgular) | HTTP p50 indeksli / indekssiz (ms) | Hızlanma (HTTP) |
|---|---:|---:|---:|---:|---:|
| Dashboard özet (6) | 5,2 | 53,9 | 10,5× | 18,4 / 63,7 | 3,5× |
| Dashboard günlük trend (1) | 3,6 | 12,0 | 3,4× | 11,1 / 19,6 | 1,8× |
| Dashboard en çok satan (1) | 0,4 | 10,2 | 27,6× | 9,8 / 20,0 | 2,0× |
| Sipariş listesi (3) | 22,2 | 67,9 | 3,1× | 22,5 / 60,4 | 2,7× |
| Sipariş listesi, duruma göre (3) | 11,0 | 36,2 | 3,3× | 15,7 / 39,1 | 2,5× |
| Sipariş listesi, tarihe göre (3) | 2,6 | 32,7 | 12,6× | 13,5 / 41,5 | 3,1× |
| Müşterinin siparişleri (3) | 0,5 | 15,8 | 30,7× | 14,2 / 26,5 | 1,9× |
| Müşteri listesi, harcamaya göre (2) | 15,1 | 15,0 | 0,99× (anlamsız) | 13,9 / 14,6 | 1,05× |
| Ürün bazında satış raporu (2) | 92,2 | 106,0 | 1,15× | 202,5 / 199,8 | 0,99× |
| Ürün detayı (4) | 0,9 | 0,7 | 0,77× | 10,3 / 8,8 | 0,86× |
| Ürün stok hareketleri (3) | 1,1 | 0,9 | 0,84× | 9,9 / 9,7 | 0,98× |

Holm düzeltmeli p değerleri: 8 uç noktada indeksli süre anlamlı biçimde kısa (p_Holm ≤ 4,4e-06), harcamaya göre müşteri listesinde fark yok (p_Holm = 0,97), ürün detayı ve stok hareketlerinde indeksli süre anlamlı biçimde uzun (p_Holm 0,0029 ve 0,0093) (kaynak: `experiments/results/deney2-v2-ozet.txt`).

**Bulgular.**
- Ölçülen en uzun indeksli süre, ürün bazında satış raporunda sorgu düzeyinde 92,2 ms, HTTP düzeyinde 202,5 ms'dir; bütün uç noktalar 2 saniye hedefinin çok altındadır (kaynak: yukarıdaki tablo).
- İndeksler kullanıcının gördüğü yanıt süresinde dashboard ve sipariş listelerinde 1,8× ile 3,5× arasında kazanç sağlıyor. Tek sorgudaki büyük hızlanmalar uç nokta düzeyinde küçülüyor, çünkü uç nokta indeksten etkilenmeyen sayfa ve kalem sorgularını da çalıştırıyor (kaynak: `experiments/results/README.md`, Deney 2 tekrarı, Bulgular).
- Raporda ve harcamaya göre müşteri listesinde kazanç yok; ürün detayı ve stok hareketlerinde indeksli hal 1 ms'nin altında bir farkla yavaş, HTTP'de fark kayboluyor (kaynak: aynı).
- İlk ölçümde (`deney2.csv`, 9 elle yazılmış sorgu) dar aralıklı sorgular 66–127 kat hızlanmış, "ürün satış geçmişi" sorgusu indeksle 2,5 kat yavaşlamıştı (kaynak: `experiments/results/README.md`, Deney 2).

**Genel yük testi.** Locust ile 50 ve 100 sanal kullanıcı, 5'er dakika, okuma ağırlıklı senaryo (kaynak: `experiments/results/README.md`, Genel yük testi; `yuk-ozet.txt`):

| Kullanıcı | İstek | İstek/sn | Hata oranı | p50 (ms) | p95 (ms) | p99 (ms) |
|---:|---:|---:|---:|---:|---:|---:|
| 50 | 13.572 | 45,4 | %0 | 26 | 62 | 78 |
| 100 | 26.398 | 88,4 | %0 | 50 | 100 | 190 |

**H2 değerlendirmesi.** Kısmen desteklendi. "2 saniyenin altında" kısmı bütün ölçülen uç noktalarda sağlandı. "İndekssiz duruma göre anlamlı biçimde düşük" kısmı 11 uç noktanın 8'inde sağlandı; 1'inde fark yok, 2'sinde indeksli hal anlamlı biçimde (ama 1 ms'nin altında) yavaş (kaynak: `deney2-v2-ozet.txt`).

**AS2 yanıtı.** Evet. Yaklaşık 100 bin siparişlik Olist verisinde panel ve rapor uç noktaları sıcak önbellekte 2 saniye hedefinin çok altında yanıt veriyor; indekslerin katkısı sınırlı ama dashboard ve sipariş listelerinde belirgin.

### 6.3 Deney 3: Kullanılabilirlik (AS3, H3)

**Durum: ön değerlendirme, gerçek katılımcı yok.** Gerçek katılımcılarla SUS oturumu yapılamadı. Bunun yerine yapay zekâ ile canlandırılmış 20 kullanıcı profiliyle (müşteri 8, depo personeli 6, yönetici 6; farklı yaş, meslek, eğitim ve teknoloji deneyimi) ön değerlendirme yapıldı. Bu profiller gerçek katılımcı değildir; sonuçlar yalnızca ön bulgu olarak yorumlanmalıdır.

Aşağıdaki yöntem gerçek katılımcılar için hazırlanan plandır; materyaller (görev senaryoları ve gözlem formu, 10 maddelik SUS formu, onam metni, yanıt şablonu ve puanlama betiği) depodadır (kaynak: `experiments/sus/README.md`). Ön değerlendirmede aynı görevler ve aynı SUS formu kullanıldı.

**Yöntem.**
- Katılımcı: en az 10 kişi; öneri 4 müşteri, 3 depo personeli, 3 yönetici rolü (kaynak: `experiments/sus/README.md`, Akış).
- Görevler: müşteri M1–M6, depo personeli D1–D4, yönetici Y1–Y4 (`experiments/sus/gorevler.md`). Gözlemci her görev için tamamlandı mı, süre (saniye) ve notları kaydeder; ipucu verilmez; 5 dakikayı aşan görev tamamlanmadı sayılır.
- Görevlerden sonra SUS formu doldurulur. Form, SUS'un yayımlanmış ve geçerlik-güvenirlik çalışması yapılmış Türkçe uyarlaması SUS-TR'dir [30]; maddeler makalenin ekindeki Tablo A2'den aynen alınır (`experiments/sus/sus-formu.md`). Puan: tek numaralı maddelerde (yanıt − 1), çift numaralı maddelerde (5 − yanıt), toplam × 2,5.
- Analiz: ortalama SUS puanı ve %95 güven aralığı; 68 eşiğine karşı tek örneklem t-testi yalnızca ek bilgi olarak verilir, çünkü yaklaşık 10 katılımcıyla testin gücü sınırlıdır (kaynak: `experiments/results/README.md`, Deney 3).
- Bağımlı değişkenler: SUS puanı, görev tamamlama oranı (Hedef 5: > %90), görev süresi.

**Sonuçlar.**

| Ölçü | Değer |
|---|---|
| Profil sayısı (rol dağılımı) | 20 canlandırılmış profil (müşteri 8, depo personeli 6, yönetici 6); gerçek katılımcı değil |
| Ortalama SUS puanı | 61,2 (standart sapma 19,5; en düşük 27,5, en yüksek 85,0) |
| 68'e karşı t-testi (ek bilgi) | Yapılmadı; profiller gerçek katılımcı olmadığı için istatistiksel çıkarım yapılmaz |
| Görev tamamlama | 96 görevden 79'u yardımsız, 15'i yardımla tamamlandı, 2'si tamamlanamadı |
| Görev başına medyan süre | Ölçülmedi |

**H3 değerlendirmesi.** Ön değerlendirmede ortalama SUS puanı (61,2) 68 sınırının altında kaldı; Hedef 5 karşılanamadı. Sonuç gerçek katılımcılarla elde edilmediği için H3 bu dönemde sınanmış sayılmaz; ön bulgu olarak yorumlanmalıdır.

**AS3 yanıtı.** Gerçek kullanıcılarla yanıtlanamadı. Canlandırılmış profillerle yapılan ön değerlendirme, kullanılabilirliğin ortalamanın altında algılanabileceğine ve aşağıdaki sorunlara işaret ediyor; bunlar 9.4'te gelecek çalışma olarak listelendi.

**Profillerin sık tekrarlanan bulguları.**
- Bazı ekranlarda eski mavi "ERP Akıllı Yönetim" teması kalmış (Genel Bakış, Raporlar, barkod tarama, satın alma teslim alma, asistan, kayıt sayfası).
- Kritik stok sayısı ekranlar arasında farklı görünüyor.
- Sipariş listesinde stoğun yetip yetmediği görünmüyor.
- Stok yetmeyen siparişten stok girişine doğrudan geçiş yok.
- Raporlar'da "Gruplama: Kategori" seçeneği zor bulunuyor.
- Sepet simgesinin yanında yazı yok.
- Adet kutusunun etiketi yok.
- Kayıt sayfasında "Hesap Oluştur" düğmesi ekranın altında kesik kalıyor.
- Müşteriye "Deney 1" kategorisi ve "Deney ürünü" kayıtları görünüyor.

Ekip kontrol etmeli:
- Deney 1 ve 2 tablolarındaki her sayının `experiments/results/` dosyalarıyla aynı olduğu (taslak README'deki tablolardan aktarıldı).
- Öneri formundaki yöntemden sapmaların raporda açıkça yazılması: Deney 1'de Locust yerine `httpx`; Deney 2'de eşleştirilmiş Wilcoxon yerine Mann-Whitney U; Deney 2'de verinin 10 katına çoğaltılmış sentetik sürümü ölçülmedi. Sapmalar 8.3'te listelendi; danışmana gerekçesiyle anlatılmalı.
- Deney 3: ön değerlendirmenin ham verilerinin (profil, görev ve SUS yanıtları) `experiments/` altına eklenmesi; gerçek katılımcılarla oturumun bitirme projesinde yapılması ve etik kurul gerekliliği (danışmana sorulmalı).

---

## 7. Test ve güvenlik

Yazacak kişi: ____

### 7.1 Otomatik testler

Test sayıları ve kapsam değerleri 15.12.2026'da `dev` dalının `ed6a8b2` commit'inde alınmıştır.

| Test grubu | Araç | Sayı | Nasıl sayıldı |
|---|---|---:|---|
| Arka uç birim, API ve senaryo testleri | pytest | 1206 | `pytest` (backend, Python 3.12 test imajı, `ed6a8b2`, 15.12.2026; 1206 geçti) |
| Önyüz bileşen ve sayfa testleri | Vitest | 620 (72 dosya) | `npx vitest run` (frontend, `ed6a8b2`, 15.12.2026; 620 geçti) |
| Uçtan uca testler (gerçek tarayıcı, üç rol) | Playwright | 8 senaryo (4 dosya) | `e2e/tests/*.spec.ts` içindeki `test(...)` sayısı; CI E2E iş akışında 8 geçti (`ed6a8b2`, 15.12.2026) |

| Kapsam | Eşik (CI) | Güncel değer |
|---|---|---|
| Arka uç satır kapsamı | %93 (`.github/workflows/ci.yml`, `--cov-fail-under=93`) | %98,9 (`pytest --cov=app`, `dev` `ed6a8b2`, 15.12.2026) |
| Önyüz kapsamı | satır %70, ifade %70, dal %63, fonksiyon %57 (`frontend/vite.config.ts`) | satır %89,0, ifade %87,5, dal %83,4, fonksiyon %84,1 (`npx vitest run --coverage`, `dev` `ed6a8b2`, 15.12.2026) |

- `backend/tests/test_scenarios.py` bir kullanıcının işini baştan sona HTTP çağrılarıyla yürüten API düzeyinde senaryo testleridir (`docs/kurulum-ve-isletim.md`).
- Uçtan uca testler sipariş akışını üç rolle sınar: müşteri kayıt olup sipariş verir; yönetici stoktan fazla adetli siparişi onaylayamaz, depo stok girişi yapar, yönetici onaylar; depo siparişi takip numarasıyla kargoya verir, müşteri numarayı ve tahmini teslimi görür (kaynak: `e2e/README.md`).
- Gerçek veritabanıyla eşzamanlılık testleri ve kilit bırakma testleri vardır (`backend/tests/test_concurrency_errors.py`, `test_lock_release.py`).
- CI ayrıca göçlerin modellerle uyumunu (`alembic check`) ve bağımlılıklardaki bilinen açıkları (`pip-audit`, `npm audit`) denetler (`docs/kurulum-ve-isletim.md`).

### 7.2 Güvenlik kontrolü (OWASP Top 10 – 2021)

Kontrol 22.11.2026'da kod incelemesi, bağımlılık taraması ve otomatik testlerle yapıldı; 14.12.2026'da 22.11.2026'dan sonra eklenen uçlar için yenilendi (PR #126). Sızma testi yapılmadı (kaynak: `docs/guvenlik-kontrolu.md`).

| Madde | Konu | İlk kontrol (22.11.2026) | Dönem sonu (14.12.2026) |
|---|---|---|---|
| A01 | Erişim denetimi | Uygun (testlerle doğrulandı) | Düzeltildi: asistan uçlarının rol kısıtı (#122, #128); 99 uç rol matrisiyle test edildi |
| A02 | Kriptografik hatalar | Düzeltildi | Uygun (değişiklik yok) |
| A03 | Enjeksiyon | Uygun; Excel formül enjeksiyonu düzeltildi | Uygun |
| A04 | Güvensiz tasarım | Düzeltildi (kalan risk belgelendi) | Düzeltildi: öneri miktarı sınırı, çift öneri kararı (#122) |
| A05 | Güvenlik yanlış yapılandırması | Düzeltildi | Uygun; önyüz sayfasına CSP eklendi (#124) |
| A06 | Zafiyetli bileşenler | Uygun | Uygun (0 zafiyet) |
| A07 | Kimlik doğrulama hataları | Uygun (sınırlamalarla) | Uygun (sınırlamalarla) |
| A08 | Yazılım ve veri bütünlüğü | Uygun | Uygun |
| A09 | Günlük ve izleme | Uygun (sınırlamalarla) | Düzeltildi: satın alma taslağı düzenleme, sayım iptali ve öneri olayları günlüğe yazılıyor |
| A10 | SSRF | Uygun | Uygun |

Öne çıkan önlemler:
- `tests/test_security_access.py` uygulamadaki bütün uç noktaları otomatik toplar; herkese açık olanlar dışındaki her uç tokensız istekte 401 döndürür, roller yetkisiz uçlarda 403 alır. 14.12.2026'dan beri her uç için beklenen roller bir erişim matrisinde yazılıdır (99 uç); yeni bir uç matrise eklenmeden ya da rol belirtilmeden eklenirse test kırılır (A01).
- Müşteri kartına bağlanmak için davet kodu; kod tek kullanımlık, 7 gün geçerli ve veritabanında HMAC özetiyle saklanıyor (A04).
- Giriş denemesi sınırları veritabanında ve üç düzeyde (e-posta + IP, e-posta, IP); kayıt ucunda IP başına hız sınırı; çıkışta ve şifre değişikliğinde token'ların geçersizleşmesi (`token_version`) (A07).
- Yönetim işlemleri ve başarısız girişler için denetim günlüğü (`audit_logs`, İşlem Geçmişi sayfası) (A09).
- Güvenlik başlıkları ve kısıtlayıcı CSP (API'de ve 14.12.2026'dan beri nginx'in sunduğu önyüz sayfasında; `frontend/nginx-security-headers.conf`), açık CORS listesi; üretimde API belgeleri kapalı (`ENABLE_DOCS: "false"`, `docker-compose.prod.yml`) (A05).
- Bağımlılık taraması: `pip-audit` ve `npm audit` bilinen zafiyet bulmadı (22.11.2026; kaynak: `docs/guvenlik-kontrolu.md`, A06).

Kalan riskler 8.2'de listelenmiştir.

Dönem sonu kontrolünün bulguları ve test adları `docs/guvenlik-kontrolu.md`'nin "Dönem sonu güncellemesi" bölümündedir.

### 7.3 Performans ve yük testi

Deney 1, Deney 2 ve Locust yük testinin sonuçları 6. bölümdedir. GAB 3.3.3'teki hedefler (liste ekranlarında 2 sn, dashboard'da 3 sn, en az 20 eşzamanlı kullanıcı) 100 sanal kullanıcıda hatasız karşılandı; her uç noktanın p95'i hedefin yaklaşık 1/15'i (kaynak: `experiments/results/README.md`, Genel yük testi).

Ekip kontrol etmeli:
- Test sayıları ve kapsam değerleri teslimden hemen önce yeniden alınmalı (Dependabot ve diğer PR'lar birleşince değişir); kapsam değerleri CI çıktısından yazılmalı.
- Bağımlılık taramasının teslim tarihine yakın yeniden çalıştırılması.

---

## 8. Sınırlamalar

Yazacak kişi: ____

### 8.1 Ekip durum raporundaki bulguların bugünkü durumu

26.11.2026 tarihli ekip durum raporunun 5. bölümü açık bulguları listeliyordu. Aşağıda yalnızca hâlâ açık olanlar ve durumu depodan doğrulanamayanlar verilmiştir. Kapandığı depodan görülenler: e-posta doğrulaması yerine davet kodu (A1), kayıt hız sınırı (A2), giriş sınırının veritabanına taşınması (A3), token iptali (A4), denetim günlüğü (A5), üretimde API belgelerinin kapatılması (A6), kritik stok tanımının birleştirilmesi (H1), ad soyad sınırı (H2), Olist iptal tarihi (H3), yıllık sipariş kodu sayacı (H4), pilot verisinin temizlenmesi (H5), kullanıcı kılavuzunun güncellenmesi (H6), müşteri istatistiklerinin önceden hesaplanması (P1), Deney 2'nin gerçek uç nokta sorgularıyla ve temiz ortamda tekrarı (P2, D2), yönetim sayfalarının koruyucudan sonra yüklenmesi (P3), sipariş oluşturmanın tek serviste toplanması (T1), seed'in stok defterinden geçmesi (T2), repository katmanı (T3), ölü kod (T4), mutasyonlarda tek desen (T6), göçlerin ayrı adımda çalışması (T7), gerçek tarayıcı testi (E1), Deney 1 tekrarı (D3), Locust raporu (D4), lisans dosyası (S4).

| # | Bulgu | Durum |
|---|---|---|
| D1 | Deney 3 (SUS) gerçek katılımcılarla yapılamadı (PBI-23); yerine canlandırılmış 20 profille ön değerlendirme yapıldı (6.3) | Açık |
| A7 | Erişim token'ı tarayıcıda `localStorage`'da tutuluyor; XSS olursa çalınabilir. Önyüz sayfasına CSP eklendi (#124); riski hafifletir, kaldırmaz | Açık, kabul edilen risk (`docs/guvenlik-kontrolu.md`, A07 notu) |
| S1, S3 | `main` dalının güncellenmesi, `v1.0` sürümü ve dal koruma kuralları (PBI-32) | `v1.0` etiketi yok; dal koruması depo sahibinin ayarı. Ekip kontrol etmeli |
| S2 | İlk PR'ların (#10–#55) tek hesaptan açılıp incelenmeden birleştirilmesi; PR inceleme düzeni (PBI-34) | PR şablonuna inceleme adımları eklendi (#119). Dönem sonu PR'ları (#119–#129) ekip onayı alınmadan, CI yeşil olduktan sonra birleştirildi. 14–15 Aralık'ta #132–#141 arasındaki PR'lar ekip onayı beklenmeden squash ile birleştirildi ve sonradan ekip tarafından incelendi. Ekip kontrol etmeli |
| E2 | Gerçek commit yapan eşzamanlılık testlerinde kararsızlık riski (PBI-21) | Ekip kontrol etmeli |
| E3 | Yeni arayüzün farklı tarayıcı, telefon ve üç rolle elle test edilmesi (PBI-22) | Ekip kontrol etmeli |
| T5 | Önyüzde tekrarlanan bileşenler ve dağınık query key'ler (PBI-16) | Ekip kontrol etmeli |

### 8.2 Güvenlikte kalan riskler

Kaynak: `docs/guvenlik-kontrolu.md`.
- Token `localStorage`'da; önyüz sayfasının CSP'si (#124) riski hafifletir ama kaldırmaz. HttpOnly çereze geçiş CSRF korumasıyla birlikte ileride değerlendirilebilir.
- Kayıt ucunun sayacı bellekte ve süreç başına; birden fazla worker'da sınır worker sayısıyla çarpılır.
- Giriş sayacında kontrol ve yazma ayrı adımlar; eşzamanlı isteklerde sınır birkaç deneme aşılabilir.
- Çok sayıda IP kullanan bir saldırgan bir e-postaya 15 dakikada 50 hatalı denemeyle o hesabı kilitleyebilir (bilinçli kabul edilen bedel).
- Kayıt ucu, kartı olan bir e-postayı "davet kodu gerekli" yanıtıyla belli eder.
- Yetkisiz erişim denemeleri (401/403) günlüğe yazılmaz; merkezi izleme ve uyarı yok; günlük uygulama veritabanında.
- HTTPS ve HSTS dağıtım ortamında (ters vekil) sağlanmalı; uygulama kodunda değil.
- Paket imza doğrulaması yapılmadı; sızma testi yapılmadı.

### 8.3 Deneylerin geçerlilik tehditleri

Kaynak: `experiments/results/README.md`, Geçerlilik tehditleri ve ilgili deney bölümleri.

Deney 1:
- Yük üreten istemci ile sunucu aynı makinede (Windows + Docker Desktop); mutlak süreler üretim ortamına genellenemez, stratejiler arası göreli karşılaştırma daha güvenilirdir.
- Tek parametre seti: stok oranı 0,5, 4 worker, worker başına havuz 10 + 12. Sonuçların farklı stok oranı, worker sayısı ya da havuz boyutunda aynı kalacağı sınanmadı.
- Her koşu yeni ürün ve sipariş oluşturur; veritabanı koşular boyunca büyür.
- İlk ölçümde ısınma yoktu, sıra sabitti ve istek düzeyinde süre saklanmadı; tekrar ölçümünde bu üçü giderildi.
- Stratejilerin iş yükü farklıdır (pessimistic isteklerin yarısını hızlıca reddeder, optimistic çoğunu 409 ile reddeder); toplam p95 karşılaştırmaları "aynı işi daha hızlı yapma" diye yorumlanmamalı. Bu yüzden tekrar ölçümünde başarılı onay süresi ve hızı ayrıca raporlandı.
- Öneri formundan sapma: yük Locust yerine `httpx` ile üretildi (tam N isteğin aynı anda başlaması için).

Deney 2:
- Yalnızca sıcak önbellek ölçüldü; diskten okuma gerektiğinde fark farklı olabilir.
- İndeksli koşul her zaman önce ölçüldü; sıra etkisi dışlanamaz.
- Tek parametre seti (verideki son tarihe göre aralıklar, tek müşteri, tek ürün); Olist'in son ayında yalnızca 1 sipariş olduğundan "bu ay" penceresi çok dardır.
- HTTP ölçümünde dashboard uç noktaları gerçek saati kullandığından "bugün" ve "bu ay" pencereleri boştur; dashboard için sorgu ve HTTP hızlanmaları aynı pencereyi ölçmez.
- İlk ölçüm, pilot verisi yüzünden tarih aralıkları neredeyse boş kaldığı için geçersiz sayıldı ve temiz veritabanında tekrarlandı.
- Öneri formundan sapmalar: eşleştirilmiş Wilcoxon yerine Mann-Whitney U kullanıldı (iki koşul ayrı zamanlarda ölçüldüğü için); verinin 10 katına çoğaltılmış sentetik sürümü ölçülmedi.

Genel yük testi:
- Senaryo yalnızca okuma isteklerinden oluşuyor; istemci ve sunucu aynı makinede, veritabanı sıcak önbellekte.

Birliktelik analizi:
- Ürün adları ve stoklar Olist aktarımında sentetik; kurallar sipariş tarihine bakmıyor; örneklem tek tohumla seçildi.

Deney 3:
- Gerçek katılımcılarla yapılamadı. Ön değerlendirmedeki 20 profil yapay zekâ ile canlandırıldı; yanıtları gerçek kullanıcıların algısını temsil etmez, puanlar ve görev sonuçları yalnızca ön bulgudur.
- Görev süreleri ölçülmedi; istatistiksel test yapılmadı.
- SUS maddeleri yayımlanmış Türkçe uyarlama SUS-TR'den alındı [30].

### 8.4 Talep tahmini ön deneyinin (Deney 4) sınırlamaları

Kaynak: `experiments/results/README.md`, Deney 4, Sınırlamalar.
- Tek test dönemi (28.05–13.08.2018) ve 8 haftalık ortak pencere (11.06–30.07.2018, 592 kategori-hafta).
- Sonuçlar için güven aralığı verilmedi.
- Maliyet parametreleri varsayımdır: haftalık %2 elde tutma, stoksuz kalmada yalnızca kaybedilen marj; sipariş başına sabit maliyet ve kapasite kısıtı yok.
- Conformal kalibre aralıklar simülasyonda kullanılmadı; politika modellerin ham kantillerini kullanıyor.
- Talep olarak gözlenen satış kullanıldı (Olist'te stoksuz kalma kaydı yok); gerçek talep satıştan yüksek olabilir.
- Sabit `min_stock` kuralının yeniden sipariş noktası teslim süresine göre ayarlanmadı; L = 2'deki fark bu yüzden adil bir karşılaştırma değildir.

### 8.5 Veri

- Olist'te olmayan alanlar (ürün adı, fiyat, maliyet, stok, kritik eşik, müşteri adı) sentetiktir; maliyetin satış fiyatının %60'ı alınması Deney 4'ün kritik kantilini bütün kategorilerde aynı yapar (kaynak: README, "Olist verisi"; `experiments/results/README.md`, Kritik kantil).
- Olist verisi 2016–2018 tarihlidir; dashboard'un "bugün" ve "bu ay" pencereleri bu veride boştur.

Ekip kontrol etmeli:
- 8.1'deki "Ekip kontrol etmeli" satırlarının teslim günündeki durumu (PBI-16, PBI-21, PBI-22, PBI-32, PBI-34).
- 8.1'de "kapandı" sayılan bulguların kanıtları (bu taslakta kod ve belgeler üzerinden kontrol edildi; H6 için ekran görüntülerinin yeni arayüzü gösterdiği ayrıca bakılmalı).
- Durum raporundaki metnin rapora alıntılanma biçimi (rapor depo dışında; gerekirse ek olarak verilebilir).

---

## 9. Sonuç ve gelecek çalışmalar

Yazacak kişi: ____

### 9.1 Hedeflerin durumu

| Hedef | Durum | Dayanak |
|---|---|---|
| 1 – İşlevsellik | 17 zorunlu gereksinimin tamamı karşılandı | 3.1 |
| 2 – Stok tutarlılığı | Karşılandı: varsayılan strateji (kötümser kilit) 100 eşzamanlı onayda fazla satış yapmadı | `experiments/results/README.md`, Deney 1 tekrarı |
| 3 – Performans | Karşılandı: ölçülen en uzun indeksli HTTP p50 202,5 ms (ürün bazında rapor); Locust 100 kullanıcıda p95 100 ms | `experiments/results/README.md`, Deney 2 tekrarı ve Genel yük testi |
| 4 – Güvenlik | Karşılandı: uç nokta envanteri testi ve OWASP Top 10 kontrolü; kalan riskler 8.2'de | `docs/guvenlik-kontrolu.md` |
| 5 – Kullanılabilirlik | Karşılanamadı: canlandırılmış 20 profille ön değerlendirmede ortalama SUS 61,2 (< 68); 96 görevden 79'u yardımsız tamamlandı. Gerçek katılımcılarla ölçülmedi | 6.3 |
| 6 – Kalite ve teslim edilebilirlik | Karşılandı: 1206 arka uç, 620 önyüz testi, 8 uçtan uca senaryo (`ed6a8b2`); Docker Compose kurulumu | 7.1; README |
| 7 – Bitirme projesine hazırlık | Karşılandı: Olist aktarımı (98.666 sipariş), haftalık kategori serisi | `experiments/results/README.md`, Deney 2; `experiments/forecast/README.md` |

### 9.2 Sonuç

Bu dönemde KOBİ ölçeğindeki e-ticaret işletmeleri için üç rollü, web tabanlı bir ERP sistemi geliştirildi ve üç araştırma sorusunun ikisi deneyle yanıtlandı. Deney 1, eşzamanlı onaylarda kilitsiz stoğun gerçekten fazla satış ürettiğini ve kötümser kilidin bunu önlerken en iyi başarılı onay hızını verdiğini gösterdi (H1 desteklendi). Deney 2, yaklaşık 100 bin siparişlik veride panel ve rapor uç noktalarının 2 saniye hedefinin çok altında kaldığını, indekslerin katkısının ise uç noktaya göre değiştiğini gösterdi (H2 kısmen desteklendi). Deney 3 (SUS) gerçek katılımcılarla yapılamadı; canlandırılmış 20 profille yapılan ön değerlendirmede ortalama SUS puanı 61,2 ile 68 sınırının altında kaldı ve Hedef 5 karşılanamadı.

### 9.3 Bitirme projesine hazırlık: ön deney

(ARA-101 kararına bağlı: danışman onayıyla ana deneyler arasına alınabilir)

Talep tahmini öneri formunda Hedef 7, Talimat'ta 2. döneme bırakılan iş olarak geçer. Bu dönemde bitirme projesine hazırlık olarak bir ön deney yapıldı (PBI-41 – PBI-47).

**Veri.** Olist siparişlerinden kategori bazında haftalık satış serisi: 74 kategori, 102 hafta (05.09.2016–13.08.2018), sıfır satışlı hafta oranı %41,80 (kaynak: `experiments/forecast/README.md`, Deney Sonuçları ve PBI-42).

**Tahmin modelleri (PBI-42).** Son 12 hafta test dönemi; her test başlangıcından 4 hafta ileri tahmin (2.664 gözlem). Dört model karşılaştırıldı (kaynak: `experiments/forecast/README.md`, PBI-42):

| Model | MAE | Ortalama pinball |
|---|---:|---:|
| Chronos-2 (Zero-Shot) | 6,5290 | 2,1004 |
| Hareketli Ortalama (4H) | 6,6809 | 2,2511 |
| LightGBM (Kantil) | 6,6782 | 2,2513 |
| Geçen Haftanın Aynısı | 7,8029 | 2,6278 |

**Aralık kapsamı (Deney 4).** Modellerin q10–q90 aralığının nominal kapsamı %80'dir. Chronos-2'nin ham kapsamı %79,4, referans modellerinki %65–67, LightGBM'inki %74,9'dur; conformal kalibrasyondan sonra bütün modeller %90 hedefinin çevresindedir (%89,9–%93,5) (kaynak: `experiments/results/README.md`, Deney 4, Aralık kapsamı; `deney4-kapsam.csv`).

**Envanter politikası simülasyonu (Deney 4).** Haftalık gözden geçirme, kayıp satış, kritik kantil 0,971; tahmine dayalı order-up-to politikası ile uygulamanın sabit `min_stock` kuralı aynı talep ve maliyetlerle karşılaştırıldı. Ortak pencere 8 hafta × 74 kategori = 592 kategori-hafta (kaynak: `experiments/results/README.md`, Deney 4, Politika simülasyonu; `deney4-politika.csv`).

| Teslim süresi | Politika | Toplam maliyet | Stoksuz kategori-hafta (/592) | Fill rate |
|---|---|---:|---:|---:|
| L = 1 hafta | Chronos-2 (Zero-Shot) | 22.610 | 19 | %99,1 |
| L = 1 hafta | Hareketli Ortalama (4H) | 25.311 | 36 | %97,5 |
| L = 1 hafta | Sabit min_stock kuralı | 39.551 | 69 | %96,7 |
| L = 2 hafta | Hareketli Ortalama (4H) | 31.521 | 26 | %98,3 |
| L = 2 hafta | Chronos-2 (Zero-Shot) | 35.638 | 13 | %98,8 |
| L = 2 hafta | Sabit min_stock kuralı | 121.430 | 146 | %78,8 |

Ön bulgular:
- Teslim süresi L = 1 hafta iken en ucuz politika Chronos-2'dir; toplam maliyeti sabit kurala göre %43 düşürür (39.551 → 22.610) ve stoksuz kalınan kategori-hafta sayısını 69'dan 19'a indirir (kaynak: `experiments/results/deney4-politika.csv`). Bu oran yalnızca L = 1 için geçerlidir.
- L = 2 hafta iken en ucuz politika 4 haftalık hareketli ortalamadır (31.521); Chronos-2 ikincidir (35.638) (kaynak: aynı dosya). Ufuk kantillerinin toplanması koruma dönemi aralığını genişletir ve bu etki L = 2'de büyür.
- Sabit kuralın yeniden sipariş noktası teslim süresine göre ayarlanmadığı için L = 2'deki büyük fark (121.430) adil bir karşılaştırma değildir; kural L'ye göre ayarlansaydı fark küçülürdü, bu karşılaştırma yapılmadı.
- Stoksuz kalma maliyeti 0,5–4 kat değiştirildiğinde tahmin politikaları her durumda sabit kuraldan ucuz kalır (kaynak: `experiments/results/README.md`, Deney 4, Bulgular; `deney4-duyarlilik.csv`).

Bu bulgular ön deney niteliğindedir; sınırlamaları 8.4'tedir.

**Bitirme projesi için önerilen araştırma sorusu.** "Olasılıksal talep tahminine dayalı stok politikası, sabit minimum stok kuralına göre maliyeti ve stoksuz kalmayı ne kadar azaltır, ve bu kazanç hangi modele ve teslim süresine bağlıdır?"

### 9.4 Bitirme projesinde planlanan özellikler

GAB'da "Bitirme Projesi" önceliğiyle yer alan gereksinimler ve Talimat'ta 2. döneme bırakılan özellikler:
- Ürün ve kategori bazında 4 haftalık talep tahmini ve modellerin karşılaştırılması (FR-20).
- Tahmine dayalı stoksuz kalma riski ve önerilen sipariş miktarı (FR-21).
- Tahminin dayandığı etkenlerin gösterilmesi (FR-22).
- Dinamik fiyat önerisi (FR-23).
- Doğal dille (Türkçe) rapor sorgulama (FR-24).
- Kritik stok ve tahmin uyarılarının e-postayla gönderilmesi (FR-25).

Bu dönemdeki ön çalışmalar (5.4 ve 9.3) bu özelliklerin altyapısını oluşturur. Ön deneyden çıkan iş adayları:
- Sabit kuralın teslim süresine göre ayarlandığı adil bir karşılaştırma.
- Birden fazla test dönemi ve sonuçlar için güven aralığı.
- Conformal kalibre aralıkların politikada kullanılması.
- Maliyet parametrelerinin gerçek bir işletmenin verisiyle belirlenmesi.

Kullanılabilirlik ön değerlendirmesinden (6.3) çıkan iyileştirmeler:
- Kalan ekranların (Genel Bakış, Raporlar, barkod tarama, satın alma teslim alma, asistan, kayıt sayfası) yeni temaya taşınması.
- Kritik stok sayısının bütün ekranlarda aynı tanımla gösterilmesi.
- Sipariş listesinde stoğun yetip yetmediğinin gösterilmesi ve stok yetmeyen siparişten stok girişine doğrudan geçiş.
- Raporlar'daki "Gruplama: Kategori" seçeneğinin daha görünür yapılması.
- Sepet simgesine yazı, adet kutusuna etiket eklenmesi.
- Kayıt sayfasında "Hesap Oluştur" düğmesinin küçük ekranlarda görünür kalması.
- Deney kategorisi ve deney ürünlerinin müşteriden gizlenmesi.
- SUS oturumlarının gerçek katılımcılarla yapılması.

Ekip kontrol etmeli:
- ARA-101 kararı: danışman tahmin çalışmasını ana deneyler arasına alırsa 9.3 6. bölüme taşınır ve 1.3 güncellenir; alınmazsa bu haliyle kalır.
- 9.1'deki Hedef 3 satırında "listeleme ekranları 1 saniyenin altında" ölçütünün hangi ölçümle gösterileceği (Deney 2 HTTP p50 ve Locust p95 değerleri 1 saniyenin altında; ifade ekipçe onaylanmalı).

---

## 10. Yapay zekâ araçlarının kullanımı

(Ekip tarafından yazılacak.)

---

## Kaynakça

Kaynaklar Proje Öneri Formu (Ö) ve GAB 1.0 (G) kaynakçalarından alınmıştır; parantez içinde özgün numaraları verilmiştir.

[1] Monk, E., Wagner, B. (2012). Concepts in Enterprise Resource Planning (4th ed.). Cengage Learning. (Ö1, G9)

[2] Panko, R. R. (1998). What we know about spreadsheet errors. Journal of End User Computing, 10(2), 15–21. (Ö2)

[3] Bernstein, P. A., Hadzilacos, V., Goodman, N. (1987). Concurrency Control and Recovery in Database Systems. Addison-Wesley. (Ö3)

[4] PostgreSQL Global Development Group. PostgreSQL Documentation – Concurrency Control. https://www.postgresql.org/docs/current/mvcc.html (Ö4)

[5] Brooke, J. (1996). SUS: A 'quick and dirty' usability scale. In P. W. Jordan, B. Thomas, B. A. Weerdmeester, I. L. McClelland (Eds.), Usability Evaluation in Industry (pp. 189–194). Taylor & Francis. (Ö5)

[6] Bangor, A., Kortum, P. T., Miller, J. T. (2008). An empirical evaluation of the System Usability Scale. International Journal of Human-Computer Interaction, 24(6), 574–594. (Ö6)

[7] OWASP Foundation (2021). OWASP Top 10: 2021. https://owasp.org/Top10/ (Ö7, G13)

[8] Bruegge, B., Dutoit, A. H. (2010). Object-Oriented Software Engineering: Using UML, Patterns, and Java (3rd ed.). Pearson. (Ö8, G1)

[9] Sommerville, I. (2016). Software Engineering (10th ed.). Pearson. (Ö9, G2)

[10] Fielding, R. T. (2000). Architectural Styles and the Design of Network-based Software Architectures (Doktora tezi). University of California, Irvine. (Ö10, G11)

[11] Jones, M., Bradley, J., Sakimura, N. (2015). RFC 7519: JSON Web Token (JWT). IETF. (Ö11, G12)

[12] Olist (2018). Brazilian E-Commerce Public Dataset by Olist. Kaggle. https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce (Ö12, G10)

[13] IEEE (1998). IEEE Std 830-1998: IEEE Recommended Practice for Software Requirements Specifications. (G6)

[14] ISO/IEC/IEEE (2018). ISO/IEC/IEEE 29148:2018 Systems and software engineering – Life cycle processes – Requirements engineering. (G7)

[15] ISO/IEC (2011). ISO/IEC 25010:2011 Systems and software engineering – Systems and software Quality Requirements and Evaluation (SQuaRE) – System and software quality models. (G8)

[16] Cockburn, A. (2000). Writing Effective Use Cases. Addison-Wesley. (G4)

[17] Fowler, M. (2003). UML Distilled: A Brief Guide to the Standard Object Modeling Language (3rd ed.). Addison-Wesley. (G5)

[18] Hyndman, R. J., Athanasopoulos, G. (2021). Forecasting: Principles and Practice (3rd ed.). OTexts. https://otexts.com/fpp3/ (G15)

[19] Box, G. E. P., Jenkins, G. M., Reinsel, G. C., Ljung, G. M. (2015). Time Series Analysis: Forecasting and Control (5th ed.). Wiley. (G16)

[20] Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., Liu, T.-Y. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. Advances in Neural Information Processing Systems 30 (NeurIPS 2017). (G17)

[21] Hochreiter, S., Schmidhuber, J. (1997). Long Short-Term Memory. Neural Computation, 9(8), 1735–1780. (G18)

[22] Makridakis, S., Spiliotis, E., Assimakopoulos, V. (2022). M5 accuracy competition: Results, findings, and conclusions. International Journal of Forecasting, 38(4), 1346–1364. (G19)

[23] Lundberg, S. M., Lee, S.-I. (2017). A Unified Approach to Interpreting Model Predictions. Advances in Neural Information Processing Systems 30 (NeurIPS 2017). (G20)

[24] den Boer, A. V. (2015). Dynamic pricing and learning: Historical origins, current research, and new directions. Surveys in Operations Research and Management Science, 20(1), 1–18. (G21)

[25] Yu, T. vd. (2018). Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task. EMNLP 2018. (G22)

[26] 6698 sayılı Kişisel Verilerin Korunması Kanunu (2016). Resmî Gazete, 7 Nisan 2016, Sayı: 29677. (G14)

[27] Pressman, R. S., Maxim, B. R. (2020). Software Engineering: A Practitioner's Approach (9th ed.). McGraw-Hill. (G3)

[28] Akıllı ERP Sistemi – 1. Dönem Geliştirme Talimatı (YM491-INST-001), proje ekibi, Ekim 2026. (G23)

[29] Akıllı ERP Sistemi – Gereksinim Analiz Belgesi (GAB) 1.0, proje ekibi, Ekim 2026.

[30] Demirkol, D., Şeneler, Ç. (2018). A Turkish Translation of the System Usability Scale: The SUS-TR. Uşak Üniversitesi Sosyal Bilimler Dergisi, 11(3), 237–253. https://dergipark.org.tr/tr/pub/usaksosbil/article/480920

Teknik dokümantasyon (React, TypeScript, Vite, Ant Design, TanStack Query, React Router, FastAPI, SQLAlchemy, Alembic, PostgreSQL, Docker Compose, GitHub Actions, pytest, Vitest) Talimat'ın 4. bölümündeki adreslerle verilebilir.

Ekip kontrol etmeli:
- Kaynak numaralarının metindeki atıflarla tutarlılığı (taslakta [26] ve [27] metinde kullanılmadı).
- 2. bölümde listelenen, kaynağı olmayan yöntem ve araçlar için kaynak eklenip eklenmeyeceği.
- Kaynakça biçiminin (APA, IEEE) bölümün istediği biçimle uyumu.
