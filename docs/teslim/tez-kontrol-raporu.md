# Tez kontrol raporu

YM 491 Araştırma Projesi tezi (proje adı "Akıllı ERP", ürün adı Amberp) için depo incelemesi. Amaç: tezde yazan bilgilerin depoyla tutarlı olması ve bölümün istediklerinden eksik kalanların görülmesi.

- İncelenen sürüm: `dev` dalı, `e764d5d` (19.12.2026). Testler `07857e2` üzerinde çalıştırıldı; iki commit arasında yalnızca final raporu değişti.
- Bu rapor yalnızca inceleme sonucudur; kodda değişiklik yapılmadı.
- Kaynak sütunundaki "DB" ifadesi, yerel demo veritabanında (`erp`) çalıştırılan salt okuma sorgusu anlamına gelir.

---

## 1. Doğrulanmış bilgiler

### 1.1 Teknolojiler ve sürümler

| Bileşen | Sürüm | Kaynak |
|---|---|---|
| Python | 3.12 | `backend/Dockerfile:1` (`python:3.12-slim`), `.github/workflows/ci.yml` |
| FastAPI | 0.167.0 | `backend/requirements.txt` |
| SQLAlchemy | 2.1.10 | `backend/requirements.txt` |
| Alembic | 1.20.1 | `backend/requirements.txt` |
| Pydantic / pydantic-settings | 2.14.4 / 2.16.4 | `backend/requirements.txt` |
| PyJWT / bcrypt | 2.15.1 / 5.0.0 | `backend/requirements.txt` |
| psycopg / uvicorn | 3.3.10 / 0.54.0 | `backend/requirements.txt` |
| pytest / pytest-cov / ruff | 9.2.0 / 7.1.0 / 0.17.6 | `backend/requirements-dev.txt` |
| PostgreSQL | 16 | `docker-compose.yml:3`, `docker-compose.prod.yml:6`, CI servisi |
| Node.js | 22 | `frontend/Dockerfile` (`node:22-alpine`), CI |
| React / React DOM | 18.3.1 | `frontend/package.json` |
| TypeScript | 5.9.3 | `frontend/package.json` |
| Vite | 8.3.8 | `frontend/package.json` |
| Ant Design / ProComponents / Plots / Icons | 5.29.3 / 2.8.10 / 2.6.7 / 5.6.1 | `frontend/package.json` |
| TanStack Query / React Router / axios / dayjs | 5.108.2 / 7.18.6 / 1.22.0 / 1.11.23 | `frontend/package.json` |
| Vitest / Testing Library / oxlint / Prettier | 5.1.0 / 16.3.3 / 1.94.0 / 3.10.1 | `frontend/package.json` |
| Playwright | 1.65.1 | `e2e/package.json` |
| Deney araçları | locust 2.47.0, pandas 3.1.1, scipy 1.18.1, lightgbm 4.7.0, torch 2.15.0, chronos-forecasting 2.3.2 | `experiments/requirements.txt` |

### 1.2 Mimari, veritabanı ve API

| Bilgi | Değer | Kaynak |
|---|---|---|
| Arka uç katmanları | controllers (21 dosya) → services (32) → repositories (17) → models (14); ayrıca schemas (17), domain (4), core (12) | `backend/app/` klasör içeriği; `docs/mimari.md`, README "Proje yapısı" |
| Stok değişikliklerinin tek giriş noktası | `services/stock_ledger.py` | `backend/app/services/stock_ledger.py` |
| Tablo sayısı | 24 (22 iş tablosu ve 2 sayaç tablosu; `alembic_version` hariç) | `__tablename__` olan modeller; final raporu 4.4 ile aynı |
| Ana tablolar | users, customers, categories, products, orders, order_items, order_status_history, stock_movements, suppliers, purchase_orders, purchase_order_lines, stock_counts, stock_count_lines, stock_recommendations, notifications, audit_logs, login_attempts, forecasts, demand_requests, product_associations, category_associations | `backend/app/models/` |
| Alembic göçleri | 20 (`0001_initial_schema` … `0020_stock_recommendations`) | `backend/migrations/versions/`; DB `alembic_version` = 0020 |
| API uç noktası | 99 işlem, 84 farklı yol | Denetleyicilerdeki yönlendirme dekoratörleri; çalışan arka ucun `/openapi.json` çıktısı; `backend/tests/test_security_access.py` ACCESS_MATRIX (99 kayıt); `docs/guvenlik-kontrolu.md:26` |

### 1.3 Roller

Roller `UserRole` içinde tanımlıdır (`backend/app/models/enums.py`). Yetki denetimi `require_roles` ile yapılır (`backend/app/core/deps.py:35`).

| Rol | Yapabildikleri | Kaynak |
|---|---|---|
| Herkese açık | `/health`, kayıt, giriş | denetleyiciler |
| Müşteri | Katalog ve ürün detayı, birlikte alınanlar, sepet doğrulama, sipariş verme, kendi siparişlerini görme ve iptal etme, "stoğa gelince haber ver" talebi | `shop_controller.py`, `demand_controller.py` |
| Depo personeli | Ürün, kategori ve tedarikçileri görme; stok girişi ve çıkışı, kritik stok, stok sayımı; hazırlanan ve kargolanan siparişleri görme, toplama listesi, kargoya verme ve toplu kargo; satın alma teslim alma; bildirimler; asistan sorgusu | ilgili denetleyiciler; `order_service.py:77` (`WAREHOUSE_STATUSES`) |
| Yönetici | Depo personelinin yaptıkları ve ek olarak katalog ve tedarikçi yazma, müşteriler, genel bakış, raporlar, işlem geçmişi, kullanıcı rolleri, sipariş oluşturma, onay, tamamlama ve iptal, satın alma siparişi yönetimi, öneriler ve tahminler | ilgili denetleyiciler; `order_service.py:60-73` (`TRANSITIONS`) |

Sipariş durum geçişleri (`order_service.py:60-73`):

| İşlem | Durum geçişi | Yetkili roller |
|---|---|---|
| Onay | Onay Bekliyor → Hazırlanıyor | Yönetici |
| Kargo | Hazırlanıyor → Kargolandı | Yönetici, depo personeli |
| Tamamlama | Kargolandı → Tamamlandı | Yönetici |
| İptal | Onay Bekliyor veya Hazırlanıyor → İptal | Yönetici |

Olist'ten aktarılan siparişler salt okunurdur (`order_service.py:89`).

### 1.4 İşlevsel gereksinimler ve kod

FR-01–FR-25 GAB 1.0'da tanımlıdır; bu belge depoda yoktur, özeti final raporu 3.1'dedir. FR-26–FR-40 `docs/teslim/gab-1.1-degisiklikler.md:47-61` içindedir.

**Belgede olup kodda olmayan ya da yarım kalanlar:**
- FR-23 (fiyat önerisi): kod yok. Rapor da "Yapılmadı" diyor.
- FR-25 (e-posta bildirimi): e-posta gönderimi yok, yalnızca uygulama içi bildirim var. Kodda SMTP yok.
- FR-20 / FR-38 (talep tahmini): uygulamadaki tek model 4 haftalık hareketli ortalamadır (`backend/app/services/forecast_service.py:3,24`). Chronos-2 ve LightGBM yalnızca `experiments/forecast/` altındaki deneyde kullanılır.
- FR-24 / FR-40 (asistan): kural tabanlıdır. Onay ucu yazma işlemini çalıştırmaz (`"executed": False`, `backend/app/services/assistant_service.py:286-306`).

**Kodda olup belgede eksik olanlar:**
- FR-22 / PBI-52 (tahminin dayandığı etkenler): rapor 3.1 ve GAB 1.1 "Yapılmadı" diyor. Oysa #145 öneri ekranına tahmin bandını ve en etkili 3 özelliği ekledi (`recommendation_service.py:166,192,248`, `schemas/recommendation.py:72`, `StockRecommendationsPage.tsx:121`). Doğru durum "kısmen yapıldı".
- GAB'da ayrı bir maddesi olmayanlar:
  - Koyu tema
  - Öneri kabul ölçümleri (`GET /recommendations/metrics`)
  - Stok anomalisi ölçüm ucu
  - Asistan doğrulama seti (`/assistant/validate`)
  - Dinamik yeniden sipariş noktası (PBI-47; GAB 1.1'de geçiyor, FR numarası yok)

### 1.5 Testler ve kapsama

| Test | Sonuç | Kapsama | Kaynak |
|---|---|---|---|
| Arka uç (pytest) | 1.223 test; 1.223 geçti, 0 kaldı, 0 atlandı | %98,41 (6.589 satırdan 105'i kapsanmadı; CI alt sınırı %93) | Python 3.12 Docker'da yerel çalıştırma, `07857e2`; CI çalıştırması 50503429216 aynı sonucu veriyor |
| Önyüz (Vitest) | 78 dosya, 663 test; hepsi geçti | Satır %89,52; ifade %87,93; dal %83,68; fonksiyon %84,98 (alt sınırlar 70 / 70 / 63 / 57) | Yerel `npm run test:coverage`, `07857e2`; CI çalıştırması 50503429216 |
| Uçtan uca (Playwright) | 8 senaryo (4 dosya); 8 geçti | Ölçülmez | CI çalıştırması 50503429214 (`07857e2`); yerelde çalıştırılmadı |

Notlar:
- Arka uç kapsamasının dışında tutulan dosyalar: `app/benchmarks/*` ve `app/olist/__main__.py` (`backend/pyproject.toml`).
- Önyüz testlerinin ilk yerel çalıştırmasında 2 test, makine aynı anda arka uç testlerini çalıştırırken 5 saniyelik zaman aşımına düştü. Tek başına çalıştırılınca hepsi geçti.

### 1.6 Deney sonuçları

**Deney 1: eşzamanlı onayda kilit stratejileri**

Ana sonuç 28.11.2026'daki tekrar ölçümüdür: 30 tekrar, 2 ısınma koşusu çıkarıldı, stok istek sayısının yarısı. Kaynak: `experiments/results/deney1-v2-ozet.txt`, `deney1-v2.csv`. Hücrelerdeki üç değer sırasıyla N = 10 / 50 / 100 eşzamanlı istek içindir.

| Strateji | Fazla satış | Başarısız oran | Başarılı onay/sn (medyan) | p95 (ms, medyan) |
|---|---|---|---|---|
| Kilitsiz | 5 / 25 / 50 | 0 | 56,5 / 59,7 / 51,3 | 169 / 783 / 1.813 |
| Kötümser | 0 | 0 | 42,9 / 30,9 / 31,6 | 111 / 777 / 1.500 |
| İyimser | 0 | 0,50 / 0,78 / 0,85 | 17,4 / 9,1 / 4,1 | 239 / 1.154 / 3.532 |

Kruskal-Wallis testinde her N düzeyinde p < 0,001.

**Deney 2: performans ve indeks etkisi**

Kaynaklar: `deney2-ozet.txt`, `deney2-v2-ozet.txt`, `deney2-http-ozet.txt`, `experiments/results/README.md`.
- Elle yazılmış tek sorgularda indeks hızlanması:
  - Panel aylık satış 127×, tarihe göre sipariş listesi 109×, duruma göre 105×.
  - Ürün satış geçmişinde ise 0,40× (yavaşlama).
- Uç noktaların bütün sorgularıyla ölçünce:
  - Kullanıcının gördüğü HTTP hızlanması 1,8× ile 3,5× arasında.
  - İndeksli en uzun HTTP p50 süresi 202,5 ms (ürün bazında rapor).

**Yük testi (Locust)**

Kaynaklar: `yuk-ozet.txt`, `yuk-50_stats.csv`, `yuk-100_stats.csv`.

| Kullanıcı | İstek | İstek/sn | Hata | p50 (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---|---|---|---|
| 50 | 13.572 | 45,4 | %0 | 26 | 62 | 78 |
| 100 | 26.398 | 88,42 | %0 | 50 | 100 | 190 |

**Deney 3: SUS**

- Gerçek katılımcıyla oturum yapılmadı; `experiments/results/sus.csv` yok.
- Final raporu 6.3 (#167), yapay zekâ ile canlandırılmış 20 profilin ön değerlendirmesini anlatıyor: ortalama SUS 61,2, 96 görevden 79'u yardımsız tamamlandı. Bu sayıların depoda ham veri dosyası yok.

**Deney 4: talep tahmini**

Kaynaklar: `experiments/forecast/README.md`, `metrics_summary.csv`, `deney4-*.csv`.
- Veri: 74 kategori, 102 hafta, 12 haftalık test dönemi, 2.664 test gözlemi.
- Model karşılaştırması (MAE / ortalama pinball kaybı):

| Model | MAE | Ortalama pinball |
|---|---|---|
| Chronos-2 | 6,5290 | 2,1004 |
| LightGBM (kantil) | 6,6782 | 2,2513 |
| Hareketli ortalama (4 hafta) | 6,6809 | 2,2511 |
| Geçen haftanın aynısı | 7,8029 | 2,6278 |

- Stok politikası simülasyonunda toplam maliyet (`deney4-politika.csv`):

| Politika | L = 1 hafta | L = 2 hafta |
|---|---|---|
| Chronos-2 | 22.610 | 35.638 |
| Hareketli ortalama | 25.311 | 31.521 |
| Sabit kural | 39.551 | 121.430 |
| Teslim süresine uyarlanmış sabit kural (ARA-85, #150) | 39.551 | 59.475 |

  - "%43 maliyet düşüşü" yalnızca L = 1 için geçerli (1 − 22.610 / 39.551 = %42,8).
  - L = 2'de en ucuz politika hareketli ortalama. Bu politika uyarlanmış sabit kurala göre %47 daha ucuz.

### 1.7 Depo, PR ve commit istatistikleri

| Bilgi | Değer | Kaynak |
|---|---|---|
| Commit sayısı | `dev` 201, `main` 202 | `git rev-list --count origin/dev` / `origin/main` |
| İlk commit | 02.09.2026 (`5ffaf71`) | `git log --reverse` |
| Son commit | 19.12.2026 (`e764d5d`, #167) | `git log -1 origin/dev` |
| Katkı veren kişi | 5 (Dependabot hariç). Mert iki e-posta adresiyle görünüyor | `git shortlog -sne origin/dev` |
| Commit dağılımı | elanurdmr 111, dincertaskan 40, merttas0 40, sevincsudeeker 7, burhanaybii 1 | `git shortlog -sne origin/dev` |
| Toplam PR | 168 | `gh pr list --state all` |
| Birleşen / kapanan / açık PR | 143 / 14 / 11 (açıkların 10'u Dependabot) | `gh pr list --state all` |
| Onaylı inceleme alan birleşen PR | 1 (#72); herhangi bir inceleme alan 6 | `gh pr list --json reviews,reviewDecision` |
| PR'sız doğrudan push | Eylül 2026'da 11 commit; 06.12.2026'da 7 birleştirme commit'i | `git log` |

### 1.8 CI, Dependabot ve dallar

- **CI (`.github/workflows/ci.yml`):**
  - Arka uç: ruff (denetim ve biçim), `alembic upgrade head` ve `alembic check`, pip-audit, kapsama alt sınırı %93 olan pytest.
  - Önyüz: `npm audit`, oxlint, Prettier, tsc, Vitest kapsaması, derleme.
- **Uçtan uca testler (`.github/workflows/e2e.yml`):** compose ve seed ile Playwright (Chromium). `dev` ve `main` hedefli PR'larda ve `dev`'e push'ta çalışır.
- **Dependabot (`.github/dependabot.yml`):** Haftalık, hedef dal `dev`. pip, npm (önyüz ve uçtan uca testler), Docker ve GitHub Actions güncellemelerini izler; React, TypeScript ve ikon paketlerinin büyük sürümlerini yok sayar.
- **Dallar:**
  - `main` ve `dev`; bunların yanında `dincer` ve eski özellik dalları.
  - Dal koruması tanımlı değil (API 404 döndü; kural kümesi boş).
- **Etiket ve sürüm:** Tek etiket `proje2-yedek`. `v1.0` etiketi ve GitHub Release yok.
- **Diğer dosyalar:** PR şablonu, CODEOWNERS, issue şablonları, CHANGELOG ve LICENSE (MIT) var.

### 1.9 Güvenlik

- **Sırlar:** Git'te yalnızca `.env.example` dosyaları var.
  - Compose ve CI'daki `SECRET_KEY` değerleri test amaçlı yer tutuculardır.
  - Geçmişte `backend/.env`, `5ffaf71` ile eklenmiş ve aynı gün `1e77c39` ile silinmiş. Dosya git geçmişinde hâlâ duruyor (D1).
- **Şifreler:** bcrypt ile saklanıyor (`backend/app/core/security.py:17`).
- **Kimlik doğrulama:**
  - PyJWT ile JWT kullanılıyor; yalnızca HS256/384/512'ye izin var, süre 60 dakika (`backend/app/core/config.py:32-33`).
  - Token iptali için `token_version` kullanılıyor.
  - Token tarayıcıda `localStorage`'da tutuluyor (kabul edilen risk, A7).
  - `SECRET_KEY` en az 32 karakter olmalı ve yer tutucu değerler reddediliyor (`backend/app/core/config.py`).
- **Yetkilendirme:** Rol tabanlı (`require_roles`). 99 ucun hepsi `test_security_access.py` ile sınanıyor.
- **Hız sınırları:** Kayıtta IP başına 10 dakikada 5 deneme. Giriş denemeleri veritabanında sayılıyor (`login_throttle.py`).
- **Güvenlik başlıkları:** CSP ve diğer başlıklar hem API'de (`core/security_headers.py`) hem nginx'te (`frontend/nginx-security-headers.conf`) var. Üretimde API belgeleri kapalı.

### 1.10 Demo verisi

Sayılar yerel demo veritabanından, 19.12.2026 tarihinde salt okuma sorgusuyla alındı:

| Tablo | Kayıt |
|---|---|
| Ürün | 32.965 (Olist 32.951; uygulamanın 14: 8 demo, 6 deney ürünü) |
| Kategori | 77 (Olist ürünlü 74; ayrıca Ofis Malzemeleri, Yedek Parça ve pilot "Deney 1") |
| Müşteri | 95.421 (Olist 95.420) |
| Sipariş | 98.791 (Olist 98.666, uygulama 125) |
| Sipariş kalemi | 102.551 |
| Kullanıcı | 3 (her rolden bir) |
| Tedarikçi / satın alma siparişi / stok sayımı | 8 / 10 / 2 |

- **Kaynak:** Olist Brezilya e-ticaret açık veri seti. Olist sipariş tarihleri 05.09.2016 – 03.09.2018.
- **Lisans (CC BY-NC-SA 4.0):** `README.md:295`, `docs/lisanslar.md:102,108` ve final raporu kaynakçası [12]'de yazıyor. Mağaza altbilgisinde "Veriler Olist açık veri setinden alınmıştır" yazıyor (`frontend/src/layouts/ShopLayout.tsx:72`).
- **Fotoğraflar:** Kaynakları `frontend/public/kategori-gorselleri/KAYNAKLAR.md` ve `frontend/public/urun-gorselleri/KAYNAKLAR.md` dosyalarında.

### 1.11 Bilinen sınırlamalar ve yarım işler

- **Kod içi notlar:** `backend/app`, `frontend/src`, `e2e`, `scripts` ve `experiments` altında TODO, FIXME, XXX ya da HACK yok.
- **Issue'lar:** GitHub'da açık issue yok; depoda hiç issue açılmamış.
- **Teslim belgelerindeki boş yerler:**

| Dosya | "Ekip kontrol etmeli" | "____" içeren satır |
|---|---|---|
| `final-raporu.md` | 17 | 10 |
| `sunum-taslagi.md` | 2 | 23 |
| `demo-videosu-senaryosu.md` | 1 | 12 |
| `gab-1.1-degisiklikler.md` | 1 | 1 |

- **Final raporundaki boşluklar:**
  - Dokuz bölümün "Yazacak kişi" alanı
  - Depo adresi
  - 10. bölüm (Yapay zekâ araçlarının kullanımı)
- **Final raporu 8.1'de açık kalan bulgular:**
  - D1: SUS gerçek katılımcıyla yapılmadı.
  - A7: token'ın `localStorage`'da tutulması.
  - S1/S3: `v1.0` sürümü ve dal koruması.
  - S2: PR incelemesi.
  - E2, E3, T5.

---

## 2. Kural kontrolü

### 2.1 Tez biçimi (2025 Senato Yönergesi)

Bu kuralların çoğu Word belgesinin biçimiyle ilgili. Final raporu depoda Markdown taslağı olarak duruyor (`docs/teslim/final-raporu.md`); bu kurallar Word'e aktarılırken uygulanmalı.

| Kural | Durum | Not |
|---|---|---|
| Kenar boşlukları (sol 4 cm, diğerleri 2,5 cm), Times New Roman 12 punto, 1,5 satır aralığı, iki yana yaslı, ilk satır girintisi 1,25 cm | Repoyla ilgili değil | Word aşamasında uygulanmalı |
| Sayfa numarası altta ortada; ön sayfalar küçük Roma rakamıyla | Repoyla ilgili değil | Word aşamasında uygulanmalı |
| Ana metin en az 40 sayfa | Doğrulanamadı | Taslak 731 satır ve 8.295 sözcük; sayfa sayısı Word'e aktarınca ölçülmeli |
| Yemin metni | Eksik | Final raporunda yok |
| Ciltli kopya ve USB kopya | Repoyla ilgili değil | |
| İntihal raporu (%30'un altında) | Repoyla ilgili değil | Depoda intihal raporu yok |
| Jüri (en az 3 kişi) | Repoyla ilgili değil | Kapakta danışman ve koordinatör adı var, jüri yok |

### 2.2 Tezde bulunması gereken bölümler

Durumlar `docs/teslim/final-raporu.md`'ye göredir.

| Bölüm | Durum | Not |
|---|---|---|
| İç ve dış kapak | Eksik | Yalnızca "Kapak bilgisi" tablosu var (satır 5) |
| Yemin metni | Eksik | |
| Önsöz | Eksik | |
| Türkçe özet | Eksik | |
| İngilizce özet (Abstract) | Eksik | |
| İçindekiler | Var | Satır 24 |
| Şekil listesi | Eksik | |
| Tablo listesi | Eksik | |
| Simgeler ve kısaltmalar | Eksik | |
| Gereksinim analizi | Var | 3. bölüm |
| Proje planı | Eksik | Yalnızca 5.5 "Geliştirme süreci" var; zaman planı ve iş paketleri yok |
| Tasarım ve gerçekleştirme | Var | 4. ve 5. bölüm |
| Deneyler ve sonuçlar | Var | 6. bölüm; Deney 4 9.3'te |
| Sonuç ve tartışma | Var | 9. bölüm |
| Kaynaklar | Var | [1]–[30] |
| Ekler | Eksik | |
| Özgeçmiş | Eksik | |

### 2.3 Notlandırma kalemleri

| Kalem (puan) | Hazır olan | Eksik olan |
|---|---|---|
| Final ürün (30) | Çalışan uygulama; Docker Compose kurulumu ve README; demo sıfırlama komutu; kullanıcı kılavuzu (`docs/kullanici-kilavuzu.md`, 37 ekran görüntüsü); yayın hazırlığı (Supabase, Render, Vercel; #168) | Yayında çalışan bir adres yok; `v1.0` sürümü yok |
| Final rapor (20) | Markdown taslak (`docs/teslim/final-raporu.md`) | 2.2'deki eksik bölümler; 17 "Ekip kontrol etmeli" notu; 10. bölüm; Word biçimi |
| Final sunum (10) | `docs/teslim/sunum-taslagi.md` | Slayt dosyası yok; taslakta 23 boş satır |
| Kod inceleme (10) | PR şablonunda inceleme adımları; CODEOWNERS; 143 birleşen PR; CI denetimleri | Onaylı inceleme yalnızca 1 PR'da; dal koruması yok |
| İlerleme raporu (10) | Final raporunda adı geçiyor (satır 231) | Depoda dosya yok |
| Diğer kalemler (5'er) | Repoyla ilgili değil | |

### 2.4 Danışman görüşmeleri

- **Durum: Eksik.** Depodaki dosyalarda danışmanla yapılmış görüşmelerin tarih ya da not kaydı yok.
- "Danışman" sözcüğü yalnızca kapakta ve "danışmana sorulmalı" notlarında geçiyor.
- El kitabı en az 3 görüşme istiyor; kayıtlar depo dışında tutuluyorsa tezin ekine konmalı.

### 2.5 Teslimler

| Teslim | Durum | Not |
|---|---|---|
| Final raporu (20 Aralık) | Taslak | 2.2 ve 2.3'teki eksikler |
| Final teslim (21 Aralık) | Kısmen | Kod ve belgeler hazır; `main` güncel (#156), `v1.0` etiketi yok |
| Sunum | Eksik | Yalnızca taslak var |
| Tanıtım videosu | Eksik | Yalnızca senaryo var (`docs/teslim/demo-videosu-senaryosu.md`) |
| README "Ekip ve katkılar" | Eksik | Bölüm yok; hiçbir üyenin bu bölüm için PR'ı yok |

---

## 3. Tutarsızlıklar

| # | Konu | Çelişen yerler | Doğru olan ve kanıtı |
|---|---|---|---|
| 1 | Uyarlanmış sabit kural karşılaştırması (ARA-85) | Final raporu 8.4 (satır 538 civarı), 9.3 ("bu karşılaştırma yapılmadı") ve 9.4 (gelecek iş olarak); sunum taslağı satır 165: karşılaştırma yapılmadı | Karşılaştırma yapıldı (#150): L = 2'de 59.475. Kanıt: `experiments/results/README.md:257-281`, `deney4-politika.csv` |
| 2 | FR-22 / PBI-52 durumu | Final raporu 3.1 (satır 167, "Yapılmadı") ve satır 286; GAB 1.1 satır 43 ve 298–306 | Kısmen yapıldı (#145): tahmin bandı ve en etkili 3 özellik. `docs/api.md`'de `top_features` alanı yok |
| 3 | Test sayıları | Final raporu 7.1 (satır 414–425) ve 9.1; sunum taslağı satır 127–128: 1.206 arka uç, 620 önyüz (72 dosya), kapsama %98,9 / %89,0 (`ed6a8b2`) | Güncel: 1.223 arka uç (%98,41), 663 önyüz testi, 78 dosya (satır %89,52), 8 uçtan uca senaryo; `07857e2`, bkz. 1.5 |
| 4 | Önyüzde CSP | Sunum taslağı satır 153: CSP yok | CSP var (#124): `frontend/nginx-security-headers.conf:12`; final raporu 7.2 ve `docs/guvenlik-kontrolu.md` |
| 5 | Uygulamadaki tahmin modeli | README ve final raporu 5.4 "talep tahmini" diyor; okuyan Chronos-2'nin uygulamada olduğunu sanabilir | Uygulama 4 haftalık hareketli ortalama kullanıyor (`forecast_service.py:3,24`); Chronos-2 yalnızca deneyde |
| 6 | Hedef 3 eşiği | Final raporu satır 74 (öneri formu): listeleme 1 sn; satır 177 ve 463 ile GAB 3.3.3: 2 sn | Ölçülen değerler ikisini de karşılıyor (HTTP p50 en fazla 202,5 ms, Locust p95 100 ms); hangi eşiğin geçerli olduğu ekipçe seçilmeli (rapor satır 630) |
| 7 | Tarihler | Final raporu kapağı (satır 16): teslim 21 Aralık; sunum taslağı satır 3: sunum 22–23 Aralık | Bölüm takvimine göre final raporu 20 Aralık, final teslim 21 Aralık; 20 Aralık depoda hiç geçmiyor. Sunum tarihi koordinatör takvimiyle karşılaştırılmalı |
| 8 | Kategori ve ürün sayıları | Experiments README satır 297–299 ve README satır 200: 32.959 ürün, 76 kategori | Bu sayılar ölçüm anındaki tarih kaydırmalı veritabanına ait. Bugünkü demo veritabanında 32.965 ürün ve 77 kategori var (1.10); tezde hangi anın sayısı verildiği belirtilmeli |
| 9 | Demo hazırlama komutu | Sunum taslağı satır 218 ve demo videosu senaryosu satır 83: yalnızca `--with-orders`; senaryo satır 90'da tedarikçi elle ekleniyor | README satır 29: `--with-orders --with-modules`; tedarikçiler `--with-modules` ile geliyor (#147) |
| 10 | Dış kaynak lisansları | README satır 297, lisanslar için `docs/lisanslar.md`'yi gösteriyor; bu dosyada fotoğraflar yok | Fotoğraf kaynakları yalnızca iki `KAYNAKLAR.md` dosyasında (#153, #155). Final raporu kategori fotoğraflarını anıyor, ürün fotoğraflarını anmıyor |
| 11 | Mimari belgesi | `docs/mimari.md` veri modelinde `demand_requests` ve `stock_recommendations` yok | Kodda 24 tablo var (1.2); final raporu 4.4 doğru |
| 12 | CHANGELOG | `CHANGELOG.md` #131'de kalıyor | #133–#168 arası değişiklikler (PBI-52, ARA-85, fotoğraflar, yayın hazırlığı) yok |
| 13 | SUS sonuçlarının kaynağı | Final raporu 6.3: ortalama SUS 61,2, 96 görev; aynı raporun kuralı: kaynağı gösterilemeyen sayı rapora girmez | `experiments/results/sus.csv` ya da başka bir ham veri dosyası yok; ön değerlendirme verisi `experiments/` altına eklenmeli |
| 14 | PR inceleme kuralı | `.github/pull_request_template.md`: her PR en az bir ekip üyesinin onayıyla birleşir | Birleşen 143 PR'dan yalnızca 1'inde onaylı inceleme var (#72); final raporu 8.1 S2 bunu açık bulgu olarak yazıyor |
| 15 | Ürün adı | `frontend/package.json:2` ve `e2e/package.json:2`: `akilli-erp-*`; `gab-1.1-degisiklikler.md:9`: "Akilli_ERP" dosya adı önerisi | Ürün adı Amberp (`frontend/index.html`, `backend/app/main.py:57`, README başlığı). Kapaktaki proje adı "Akıllı ERP" bilerek bırakıldı. "ERP Akıllı Yönetim" adı kodda ve belgelerde hiç geçmiyor; ön değerlendirmede bu adın görüldüğü ekranların nereden geldiği depodan doğrulanamadı |
| 16 | Final raporu 1.6 | "6. bölüm üç deneyi" anlatıyor | Deney 4 9.3'te; ARA-101 kararına bağlı |
| 17 | Demo verisi | Demo videosu senaryosu: seed 8 ürün oluşturur | Boş veritabanında seed için doğru; bugünkü demo veritabanında 14 uygulama ürünü ve pilot "Deney 1" kategorisi var |

---

## 4. YM 492'ye devreden işler

- **Talep tahmini:** Deneyin (Deney 4) ana araştırma sorusu olarak ele alınması (ARA-101 kararı). Gerekli adımlar:
  - Birden fazla test dönemi ve güven aralıkları
  - Conformal aralıkların stok politikasında kullanılması
  - Maliyet parametrelerinin gerçek bir işletmenin verisiyle belirlenmesi
- **Tahmin modelinin uygulamaya alınması:** Uygulama bugün hareketli ortalama kullanıyor. Ayrıca FR-22'nin (tahminin dayandığı etkenler) tamamlanması gerekiyor.
- **Kullanılabilirlik:**
  - Gerçek katılımcılarla SUS oturumu (en az 10 kişi, üç rol).
  - Ön değerlendirmede bulunan sorunların düzeltilmesi (final raporu 9.4).
- **Yayına alma:** #168 ile hazırlanan Supabase, Render ve Vercel kurulumunun yapılması. Yapılması gerekenler:
  - Önyüz güvenlik başlıklarının (CSP) Vercel'de de uygulanması
  - Ücretsiz servisin uyku süresinin demoya etkisinin değerlendirilmesi
- **Depo düzeni:**
  - `main` ve `dev` için dal koruması.
  - `v1.0` sürüm etiketi ve GitHub Release.
  - PR'ların ekip onayıyla birleştirilmesi.
- **Güvenlik:**
  - Git geçmişindeki eski `SECRET_KEY`'in kullanılmadığının doğrulanması (D1).
  - Token'ın `localStorage` yerine daha güvenli bir yerde tutulması (A7).
- **Gereksinimler:**
  - E-posta bildirimi (FR-25)
  - Fiyat önerisi (FR-23)
  - Asistanın onaylı yazma işlemleri (FR-24 / FR-40)
- **Belgeler:**
  - `CHANGELOG.md`, `docs/mimari.md`, `docs/api.md` (`top_features`) ve `docs/lisanslar.md` (fotoğraf kaynakları) güncellenmeli.
  - README "Ekip ve katkılar" bölümü yazılmalı.
- **2. döneme bırakılan arayüz işleri:**
  - A10, A12, A13 ve K5 (sunucu hata mesajlarının Türkçeleştirilmesi)
  - Öneri listesine sayfalama
  - Siparişler sekmelerinin taşması
