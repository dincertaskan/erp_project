# Güvenlik Kontrolü (OWASP Top 10 – 2021)

Tarih: 14.12.2026 (dönem sonu güncellemesi; ilk kontrol 22.11.2026). Kapsam: `backend/` (FastAPI API) ve `frontend/` bağımlılıkları; bu güncellemede ayrıca 22.11.2026'dan sonra eklenen uçlar (aşağıda). Kontrol kod incelemesi, bağımlılık taraması ve otomatik testlerle yapıldı; sızma testi yapılmadı.

Sonuç değerleri: **Uygun** (sorun bulunmadı), **Düzeltildi** (bu çalışmada giderildi), **Açık** (bulundu, giderilmedi), **Kapsam dışı** (gerekçesiyle), **doğrulanmadı** (kontrol edilemedi). Önem: **Orta**, **Düşük**, **Bilgi**.

## Özet

| Madde | Konu | Sonuç (14.12.2026) |
|---|---|---|
| A01 | Erişim denetimi hataları | Bulgu 1 (`/assistant/validate`, #122) ve bulgu 7 (asistan uçlarında uç düzeyinde rol kısıtı, #128) ayrı PR'larda düzeltiliyor; `/assistant/validate` dışındaki 98 uç rol matrisiyle test edildi |
| A02 | Kriptografik hatalar | Uygun (değişiklik yok) |
| A03 | Enjeksiyon | Uygun |
| A04 | Güvensiz tasarım | Düzeltildi (öneri miktarı sınırı); çift öneri kararı ayrı dalda düzeltiliyor |
| A05 | Güvenlik yanlış yapılandırması | Uygun |
| A06 | Zafiyetli ve güncel olmayan bileşenler | Uygun (0 zafiyet) |
| A07 | Kimlik doğrulama hataları | Uygun (sınırlamalarla); önyüz CSP'si ayrı PR'da |
| A08 | Yazılım ve veri bütünlüğü hataları | Uygun |
| A09 | Güvenlik günlüğü ve izleme eksikleri | Düzeltildi (iki eksik olay); öneri olayları ayrı dalda (#122) düzeltiliyor |
| A10 | Sunucu taraflı istek sahteciliği (SSRF) | Uygun |

## Dönem sonu güncellemesi (14.12.2026)

### Kapsam: yeni uçlar

Uygulamadaki 99 uç nokta (yöntem ve yol çifti) `tests/test_security_access.py` içindeki `ACCESS_MATRIX`'te tek tek, beklenen rolüyle listelenir. Test üç şeyi denetler: (1) uygulamadaki uçlar ile matris birebir aynıdır (yeni bir uç matrise yazılmadan eklenirse test kırılır); (2) her ucun bağımlılığındaki `require_roles` kısıtı matristeki rolle aynıdır; (3) her uç için anonim istek 401, izinli olmayan rol 403 alır, izinli rol yetki katmanını geçer (401/403 dışında bir kod). İncelenen yeni uçlar:

| Uç grubu | Anonim | Müşteri | Depo | Yönetici |
|---|---|---|---|---|
| `POST /assistant/query` | 401 | 403 (okuma araçları); yazma niyetinde yalnızca onay sorusu döner | stok araçları 200; satış raporu ve tahmin 403 | 200 |
| `POST /assistant/confirm` | 401 | 403 | 200 | 200 |
| `POST /assistant/validate` | 401 | **200** (hedef 403, ayrı dalda) | **200** (hedef 403, ayrı dalda) | 200 |
| `/stock/recommendations*` (liste, metrik, üret, karar) | 401 | 403 | 403 | 200 |
| `GET /purchase-orders`, `GET /purchase-orders/{id}`, `POST /purchase-orders/{id}/receive` | 401 | 403 | 200 | 200 |
| `POST /purchase-orders`, `/drafts`, `PUT /{id}`, `/{id}/send`, `/{id}/cancel` | 401 | 403 | 403 | 200 |
| `GET /suppliers`, `GET /suppliers/{id}` | 401 | 403 | 200 | 200 |
| `POST /suppliers`, `PUT /suppliers/{id}`, `PATCH /suppliers/{id}/status` | 401 | 403 | 403 | 200 |
| `/notifications*` (yalnızca kendi bildirimleri) | 401 | 403 | 200 | 200 |
| `/stock/counts*` | 401 | 403 | 200 | 200 |
| `/stock/anomalies`, `/stock/anomalies/benchmark` | 401 | 403 | 403 | 200 |
| `GET /forecasts`, `POST /forecasts/run` | 401 | 403 | 403 | 200 |
| `GET /catalog/products/{id}/also-bought` | 401 | 200 | 403 | 403 |
| Barkod arama (`GET /products?search=<barkod>`) | 401 | 403 | 200 | 200 |

Barkod okutma tarayıcının kendi `BarcodeDetector` arayüzüyle ve kamerayla yapılır; yeni bir paket eklenmedi. Okunan değer yalnızca ürün listesinin `search` parametresine gönderilir (en fazla 100 karakter, SKU ve ada göre ILIKE; `%`, `_` ve `\` kaçışlanır).

### Bulgular

| No | Madde | Önem | Bulgu | Durum | Test |
|---|---|---|---|---|---|
| 1 | A01 | Orta | `POST /assistant/validate` rol kısıtı olmadan giriş yapmış her kullanıcıya (müşteri dahil) açıktı. Veri döndürmez ama dahili doğrulama setini ve sonuçlarını gösterir. | Ayrı dalda (#122, `fix/recommendations-and-assistant`) düzeltiliyor: yalnızca yönetici. Matriste hedef rol (yönetici) yazılı; bu ucun matris testleri o dal birleşene kadar beklenen hata (`xfail`, `strict=True`) olarak çalışır. Düzeltme gelince testler beklenmedik biçimde geçer ve takım kırılır; o zaman `FIXED_ON_OTHER_BRANCH` kümesi boşaltılmalı. | O dalda `test_assistant_validation_suite_is_admin_only` |
| 2 | A04 | Orta | `POST /stock/recommendations/{id}/decide` önerinin durumunu denetlemiyor ve satırı kilitlemiyordu; aynı öneriye iki kez (ya da eşzamanlı) karar verilince iki satın alma taslağı oluşuyordu. | Ayrı dalda düzeltiliyor (satır kilidi ve `RECOMMENDATION_ALREADY_DECIDED` 409). | O dalda `tests/test_recommendations.py` |
| 3 | A04 | Düşük | Öneri düzeltmesinde (`action: adjust`) `quantity` için üst sınır yoktu. Satın alma satırı sınırını (1.000.000) aşan miktar servisteki taslak doğrulamasında yakalanmayan hataya, yani 500 yanıtına yol açıyordu. | **Düzeltildi:** `quantity` en fazla `MAX_ORDER_QTY`; aşan değer 422 döner, öneri beklemede kalır (`app/schemas/recommendation.py`). | `tests/test_security_review.py::test_adjusted_recommendation_quantity_is_bounded` |
| 4 | A09 | Düşük | Satın alma taslağının düzenlenmesi (`PUT /purchase-orders/{id}`) günlüğe yazılmıyordu. Taslak oluşturulduktan sonra tedarikçi, satır ve maliyet değişse de günlükte yalnızca oluşturma anındaki toplam görünüyordu. | **Düzeltildi:** `purchase_order_updated` olayı; tedarikçi, beklenen tarih, satır sayısı ve toplam maliyetin eski ve yeni değeri yazılır. Kayıt yalnızca bu dört değerden en az biri değiştiyse yazılır (yalnızca ürün ya da birim maliyet değişip toplam aynı kalırsa yazılmaz). İşlem Geçmişi sayfasına etiketi eklendi. | `tests/test_security_review.py::test_purchase_order_draft_edit_is_audited` |
| 5 | A09 | Düşük | Stok sayımının iptali günlüğe yazılmıyordu (yalnızca sayım kaydındaki `closed_by` alanında kalıyordu). Depo personeli başkasının açtığı sayımı da iptal edebildiği için İşlem Geçmişi'nde görünmesi gerekir. | **Düzeltildi:** `stock_count_cancelled` olayı (satır sayısıyla). | `tests/test_security_review.py::test_stock_count_cancellation_is_audited` |
| 6 | A09 | Düşük | Öneri üretme ve öneri kararı (onay, düzeltme, ret) denetim günlüğüne yazılmıyor. Karar veren ve zaman öneri kaydında (`decided_by`, `decided_at`) tutulur; onaydan oluşan taslak `purchase_order_created` olarak günlüğe yazılır. | Ayrı dalda (#122) düzeltiliyor: `recommendations_generated`, `recommendation_decided` ve `recommendations_cleaned` olayları eklenir. Bu dal birleşene kadar `dev`'de açıktır. | – |
| 7 | A01 | Düşük | `POST /assistant/query` rol kısıtı olmadan açık; denetim serviste yapılıyor. Müşteri okuma araçlarında 403 alır; yazma niyetli bir soruda yalnızca "onaylıyor musunuz" yanıtı (veri yok, işlem yok) döner. | **Açık**, ayrı PR'da (#128) düzeltiliyor: `/assistant/query` ve `/assistant/confirm` yalnızca yönetici ve depo personeline açılır. Bu arada veri sızmıyor. | `tests/test_security_access.py::test_assistant_read_tools_follow_the_role_rules`, `test_customer_cannot_confirm_assistant_actions` |
| 8 | A01 | Bilgi | Yöneticiden depo rolüne alınan kullanıcı, daha önce aldığı "onay bekleyen öneri" bildirimlerini (ürün adı, miktar) görmeye devam eder; öneri sayfası 403 döner. | Kabul edildi. Bildirimler kullanıcıya özeldir, başka kullanıcıya açılmaz. | `tests/test_notifications.py::test_mark_read_is_personal_and_idempotent`, `tests/test_security_access.py::test_notification_list_and_count_show_only_own_notifications` |
| 9 | A03 | Bilgi | `GET /stock/recommendations?status=` serbest metin alır (enum doğrulaması yok). Değer ORM parametresi olarak gider, enjeksiyon yoktur; bilinmeyen değer boş liste döndürür. | Kabul edildi (dosya ayrı dalda). | – |

### Maddelere göre yeni uçlar

- **A01:** Yukarıdaki matris. IDOR: bildirim listesi, okunmamış sayısı ve "tümünü okundu işaretle" yalnızca oturumdaki kullanıcının satırlarını kapsar; başkasının bildirimini okundu işaretleme 404 döner (`tests/test_notifications.py`, `tests/test_security_access.py`). Müşteri yalnızca kendi siparişini görür ve iptal eder (önceki kontrol). Satın alma siparişini depo personeli görür ve teslim alır; oluşturamaz, düzenleyemez, gönderemez, iptal edemez (`tests/test_purchase_orders.py::test_warehouse_can_view_and_receive_only`, matris). Tedarikçileri depo görür, değiştiremez (`tests/test_suppliers.py`). Kombinasyon önerileri (`also-bought`) yalnızca müşteriye açıktır ve yalnızca satıştaki, stokta olan ürünleri döndürür.
- **A03:** Asistan sorguyu küçük harfe çevirip anahtar kelimeyle eşler; SQL, `eval` ya da dinamik kod çalıştırma yoktur. Okuma araçlarının parametreleri (sayfa, tarih aralığı) sunucuda sabittir; sorgu en fazla 500 karakterdir. `confirm` yanıtındaki sorgu metni JSON olarak döner ve önyüzde React tarafından kaçışlanır. Arama parametreleri sınırlıdır ve kaçışlanır: satın alma kodu 40, tedarikçi 100, ürün ve barkod 100 karakter (`app/repositories/search.py`).
- **A04:** Çift teslim alma: sipariş satırı kilitlenir, tamamı alınmış sipariş 409 döner, kalan miktardan fazlası reddedilir (`test_order_cannot_be_received_twice`, `test_concurrent_receipts_add_stock_once`, `RECEIPT_EXCEEDS_REMAINING`). Taslak ya da iptal edilmiş sipariş teslim alınamaz (`test_drafts_and_cancelled_orders_cannot_be_received`). Kapanmış sayım: tamamlanmış ya da iptal edilmiş sayıma satır eklenemez, silinemez, yeniden tamamlanamaz ve iptal edilemez (409 `STOCK_COUNT_CLOSED`; `test_completed_count_cannot_be_changed`, `test_cancelled_count_leaves_stock_alone`); eşzamanlı tamamlama farkı bir kez işler (`test_concurrent_completions_apply_the_difference_once`). Bekleyen siparişlerden az sayım reddedilir (`STOCK_COUNT_BELOW_RESERVED`). Çift öneri kararı ve öneri miktarı: bulgu 2 ve 3.
- **A05:** Güvenlik başlıkları ara katmanla tüm yeni uçlara da eklenir. Swagger ve ReDoc üretimde kapalıdır (`docker-compose.prod.yml`: `ENABLE_DOCS: "false"`); geliştirmede açıktır.
- **A07:** Yeni bir kimlik doğrulama yolu eklenmedi; tüm yeni uçlar aynı token ve sürüm denetimini kullanır.
- **A08:** Bu dönemde arka uç ve önyüz bağımlılıklarında değişiklik yok; barkod için paket eklenmedi.
- **A09:** Durum değiştiren yeni işlemler ve günlük olayları: tedarikçi ekleme/güncelleme/durum (`supplier_created`, `supplier_updated`), satın alma oluşturma, taslak düzenleme, gönderme, teslim alma, iptal (`purchase_order_created`, `purchase_order_updated`, `purchase_order_sent`, `purchase_order_received`, `purchase_order_cancelled`), sayım tamamlama ve iptali (`stock_count_completed`, `stock_count_cancelled`), kargo bilgisi düzeltmesi (`order_shipment_updated`). Sayım açma ve satır girişi stoğu değiştirmez, günlüğe yazılmaz. Tahminlerin elle çalıştırılması (`POST /forecasts/run`) yazılmaz: yalnızca yönetici yapabilir ve haftalık komutun ürettiği veriyi yeniden üretir (kabul edildi). Öneriler: bulgu 6.
- **A10:** Yeni uçlar dış adrese istek atmaz. Kargo takibi yalnızca takip numarası ve firma adını saklar, tahmini teslim aralığını sunucuda hesaplar.
- **Hız sınırı:** Giriş ve kayıt dışında hız sınırı yoktur. Ağır hesap yapan uçlar (`POST /forecasts/run`, `POST /stock/recommendations/generate`, `GET /stock/anomalies/benchmark`) yalnızca yöneticiye açıktır ve parametreleri sınırlıdır (`weeks_ahead` 1–12, `horizon_weeks` 1–8, `seed` ≤ 100000). Asistan sorguları sayfa boyutu 20 ile mevcut okuma servislerini çağırır. Kabul edildi (iç personel kullanımı).

### Ayrı düzeltme dalının kapsadıkları (`fix/recommendations-and-assistant`)

Çakışmamak için bu dalda şu dosyalara dokunulmadı: `assistant_service.py`, `recommendation_service.py`, `core/errors.py`, `report_repository.py` ve `/assistant/validate` ucu. O dal şunları içerir:

- `/assistant/validate` yalnızca yönetici (bulgu 1).
- Öneri kararında satır kilidi ve zaten karar verilmiş öneriye 409 `RECOMMENDATION_ALREADY_DECIDED` (bulgu 2).
- Geçersiz karar ve maliyet girdisinde 500 yerine 422.
- `/assistant/confirm` yalnızca bilinen işlem adlarını kabul eder ve hiçbir işlemin çalıştırılmadığını açıkça bildirir.
- Asistan ve önerilerde iş günü İstanbul saatine göre hesaplanır.
- Öneri olaylarının denetim günlüğüne yazılması: `recommendations_generated`, `recommendation_decided`, `recommendations_cleaned` (bulgu 6).

O dal birleştikten sonra yapılacaklar: `tests/test_security_access.py` içindeki `FIXED_ON_OTHER_BRANCH` kümesinin boşaltılması (beklenen hata testleri bunu zorunlu kılar). Asistan uçlarına uç düzeyinde personel kısıtı (bulgu 7) ayrı PR'da (#128) ekleniyor; o PR birleşince matristeki iki uç personel olarak güncellenmeli.

### Bağımlılık taraması (14.12.2026)

| Tarama | Araç | Sonuç |
|---|---|---|
| Arka uç (`requirements.txt`) | pip-audit 2.10.1 | Bilinen zafiyet yok |
| Arka uç geliştirme (`requirements-dev.txt`) | pip-audit 2.10.1 | Bilinen zafiyet yok |
| Önyüz üretim bağımlılıkları | `npm audit --omit=dev` (npm 11.21.0, `npm ci` sonrası) | 0 zafiyet |
| Önyüz tüm bağımlılıklar | `npm audit` | 0 zafiyet |

Sürüm yükseltmesi yapılmadı; bağımlılık güncellemeleri ayrı PR'da (#120) ele alınıyor.

### Kalan kabul edilmiş riskler

- **A07 – token `localStorage`'da:** Önyüz sayfasının kendi `Content-Security-Policy` başlığı henüz yok. nginx yapılandırmasına CSP ekleyen değişiklik ayrı bir PR'da hazırlanıyor (dönem kapanışı işleri, 6. madde: `script-src 'self'`, `style-src 'self' 'unsafe-inline'`, `img-src 'self' data: https:`, `connect-src 'self'`, `frame-ancestors 'none'`). O PR birleşince aşağıdaki A07 notu güncellenecek.
- Bulgu 6, 7, 8 ve 9 (yukarıda).
- İlk kontrolde kabul edilen sınırlamalar (A04 kayıt ucu, A07 sayaçlar, A09 merkezi izleme) geçerliliğini korur.

## Ayrıntılar (ilk kontrol, 22.11.2026)

### A01 – Erişim denetimi

- `tests/test_security_access.py` uygulamadaki tüm uç noktaları otomatik toplar. Herkese açık olanlar (`/health`, `/auth/register`, `/auth/login`, Swagger/ReDoc/OpenAPI) dışındaki her uç nokta tokensız istekte 401 döndürür.
- Müşteri tokenı personel uçlarında (`/users`, `/products`, `/stock`, `/orders`, `/customers`, `/dashboard`, `/reports`, `/categories`) 403 alır. Depo personeli yalnızca yönetici uçlarında 403 alır. Personel mağaza uçlarında (`/catalog`, `/me`) 403 alır.
- Rol kısıtı olmayan korumalı uç yalnızca profil uçlarıdır (`/auth/me`, `/auth/me/password`). Yeni bir uç rol belirtmeden eklenirse test kırılır.
  - *Not (14.12.2026):* 22.11.2026'dan sonra eklenen asistan uçları (`/assistant/query`, `/assistant/confirm`, `/assistant/validate`) da rol kısıtı olmadan eklendi; bkz. bulgu 1 ve 7.
- IDOR: müşteri başka müşterinin siparişini `/me/orders/{id}` ile göremez, iptal edemez ve listede bulamaz (404). Sorgular oturumdaki müşteriyle sınırlanır.
- Müşteri kartına bağlanma: yöneticinin uygulamada açtığı bir kartın e-postasıyla kayıt olan kişi, davet kodu girmeden karta bağlanamaz ve kartın siparişlerini göremez (aşağıda A04). Hesaba bağlı bir kartın e-postasıyla yeni kayıt 409 döner; kart önceki sahibinden alınamaz (`tests/test_auth.py`, `tests/test_customers.py`).
- Sonuç: **Uygun**.

### A02 – Kriptografik hatalar

- Şifreler bcrypt ile saklanır. JWT HS256 ile imzalanır; `SECRET_KEY` en az 32 karakter olmalıdır; örnek dosyadaki yer tutucu değerle uygulama açılmaz.
- Düzeltme: token doğrulaması artık `exp` alanını zorunlu tutar (süresiz token kabul edilmez). `ALGORITHM` ayarı yalnızca `HS256`, `HS384`, `HS512` değerlerini alabilir; `none` gibi değerler açılışta reddedilir.
- HTTPS ve HSTS dağıtım ortamında (ters vekil) sağlanmalıdır: **Kapsam dışı** – uygulama kodunda değil, sunucu yapılandırmasındadır.
- Sonuç: **Düzeltildi**.

### A03 – Enjeksiyon

- Veritabanı erişimi SQLAlchemy ORM ve parametreli sorgularla yapılır. Ham SQL yalnızca ölçüm betiğinde (`app/benchmarks`) sabit adlarla kullanılır. Sıralama parametreleri desenle sınırlanır.
- Önyüzde `dangerouslySetInnerHTML` ya da `eval` kullanılmaz; React çıktıyı kaçışlar.
- **Düzeltildi:** Excel dışa aktarımında (`app/services/xlsx.py`) `=` ile başlayan metinler formül olarak yazılıyordu; müşteri kendi adını kayıtta serbestçe girdiği için sipariş raporunda formül çalıştırılabilirdi. Raporlar yalnızca veri içerdiğinden tüm hücreler artık metin ya da sayı olarak yazılır, formül olarak yazılmaz (`tests/test_xlsx.py`).

### A04 – Güvensiz tasarım

- Sipariş tutarı sunucudaki fiyatlarla hesaplanır; sepet sunucuda yeniden doğrulanır. Stok güncellemeleri kilitlenir (kötümser kilit). Yeni kayıtlar her zaman müşteri rolüyle açılır.
- **Düzeltildi:** Kayıt olurken ya da kullanıcı müşteri rolüne alınırken aynı e-postalı müşteri kartı hesaba otomatik bağlanıyordu. Olist'ten aktarılan kartların e-postaları tahmin edilebilir (`olist-00001@example.com`) olduğundan bu kartlar artık hiçbir hesaba bağlanmaz; bu e-postayla kayıt 409 döner (`tests/test_auth.py`, `tests/test_users.py`).
- **Düzeltildi:** Yöneticinin uygulamada eklediği müşteri kartı, aynı e-postayla ilk kayıt olan kişiye otomatik bağlanıyordu; kişi kartın sipariş geçmişini, adresini ve telefonunu görüyordu. E-posta gönderimi kapsam dışı olduğundan e-posta doğrulaması yerine **davet kodu** kullanılır:
  - Yönetici müşteri detayında "Davet Kodu Oluştur" ile kod üretir (`POST /customers/{id}/invite`) ve müşteriye kendisi iletir.
  - Kart varken kodsuz kayıt `INVITE_CODE_REQUIRED` (400) ile reddedilir; hesap açılmaz, kart bağlanmaz.
  - Kod tek kullanımlıktır, 7 gün geçerlidir; yeni kod üretmek ve kartın e-postasını değiştirmek eski kodu geçersiz kılar. Yanlış, süresi geçmiş, kullanılmış ya da pasif karta ait kod `INVALID_INVITE_CODE` (400) döner.
  - Kod yaklaşık 49 bit rastgeledir. Veritabanında düz hali değil, `SECRET_KEY` ile anahtarlanmış HMAC-SHA256 özeti saklanır (`app/core/invite_codes.py`).
  - Testler: `tests/test_auth.py`, `tests/test_customers.py`.
- Yönetici bir personel hesabını Müşteri rolüne aldığında aynı e-postalı kart bağlanır. Bu bağlamayı yönetici kendisi yaptığı için yönetici onayı sayılır. Kartı olmayan hesaplar yalnızca personel hesaplarıdır; kayıt olan her hesabın kartı vardır.
- **Kalan risk:** Kayıt ucu, kartı olan bir e-postayı "davet kodu gerekli" yanıtıyla belli eder (e-posta adresinin sistemde olup olmadığı zaten `EMAIL_TAKEN` ile anlaşılabiliyordu). Kod tahmini kayıt ucunun IP başına deneme sınırı (A07), 7 günlük süre ve kodun büyüklüğüyle pratikte önlenir.
- Sonuç: **Düzeltildi**; kalan risk yukarıda belgelendi.

### A05 – Güvenlik yanlış yapılandırması

- Düzeltme: tüm API yanıtlarına `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` ve kısıtlayıcı bir `Content-Security-Policy` eklendi (`app/core/security_headers.py`). Swagger UI ve ReDoc CDN'den betik yüklediği için `/docs`, `/redoc`, `/openapi.json` yollarında CSP eklenmez.
- Düzeltme: CORS'ta `allow_credentials` kapatıldı. Kimlik doğrulama `Authorization` başlığıyla yapılır, çerez kullanılmaz. İzinli kaynaklar açık listedir (`localhost:5173` + `CORS_ORIGINS`); bilinmeyen kaynak reddedilir.
- Beklenmeyen hatalarda ayrıntı istemciye dönmez, yalnızca sunucu loguna yazılır. İstek gövdelerinde tanımsız alanlar reddedilir.
- Not: 500 yanıtları Starlette'in en dıştaki hata katmanında üretildiği için güvenlik başlıklarını taşımaz; gövde ayrıntı içermediği için risk düşüktür.
- Sonuç: **Düzeltildi**.

### A06 – Zafiyetli bileşenler

| Tarama | Araç | Sonuç |
|---|---|---|
| Arka uç (`requirements.txt`) | pip-audit 2.10.1 | Bilinen zafiyet yok |
| Arka uç geliştirme (`requirements-dev.txt`) | pip-audit 2.10.1 | Bilinen zafiyet yok |
| Önyüz üretim bağımlılıkları | `npm audit --omit=dev` (npm 11.21.0) | 0 zafiyet |
| Önyüz tüm bağımlılıklar | `npm audit` | 0 zafiyet |

Sürümler tam olarak sabitlenmiştir (`==` ve `package-lock.json`); değişiklik gerekmedi. Sonuç: **Uygun**.

### A07 – Kimlik doğrulama hataları

- Şifre kuralı: en az 8 karakter, büyük harf, küçük harf ve rakam; en fazla 128 karakter. 15 dakika içinde aynı IP'den aynı e-postaya 5 hatalı denemeden sonra o IP'den o e-postayla giriş engellenir (429). Token süresi 60 dakikadır; pasif hesaplar reddedilir.
- **Düzeltildi:** Giriş sayacı bellekte ve yalnızca e-postaya göre tutuluyordu: uygulama yeniden başlayınca sıfırlanıyor, her uvicorn süreci kendi sayacını tutuyor ve aynı IP'den farklı e-postalar sınırsız denenebiliyordu. Hatalı denemeler artık `login_attempts` tablosunda e-posta ve IP ile saklanır (`app/services/login_throttle.py`). Aynı IP'den 15 dakikada 20 hatalı denemeden sonra o IP 15 dakika engellenir. Sayaçlar yeniden başlatmada korunur ve tüm süreçlerde ortaktır. Başarılı giriş yalnızca o (e-posta, IP) çiftinin sayacını sıfırlar; saldırgan kendi hesabına girerek IP sayacını temizleyemez. Pencereden eski kayıtlar yeni deneme yazılırken silinir (`created_at` indeksiyle, tablo taranmadan) (`tests/test_auth.py`).
- **Düzeltildi:** Kayıt ucunda hız sınırı yoktu; her kayıt bcrypt yüzünden yaklaşık 250 ms CPU harcadığından betikle binlerce hesap açılabilir, sunucu yorulabilirdi. Artık aynı IP'den 10 dakikada en fazla 5 kayıt denemesi yapılabilir (`REGISTER_RATE_LIMIT`, `REGISTER_RATE_WINDOW_MINUTES`). Başarısız denemeler de sayılır. Sınır aşılınca 429 `TOO_MANY_REQUESTS` ve `Retry-After` başlığı döner; giriş ucunun 429 yanıtı da bu başlığı taşır (`tests/test_auth.py`).
- **Düzeltildi (hesap kilitleme):** Katı sınır yalnızca e-postaya bağlıydı; herkes yöneticinin e-postasıyla 15 dakikada 5 yanlış şifre deneyerek yöneticiyi sürekli dışarıda tutabiliyordu. Artık üç sınır var (15 dakikalık pencere): aynı IP'den aynı e-postaya 5 hatalı deneme o IP'den o e-postayı engeller; aynı e-postaya tüm IP'lerden toplam 50 hatalı deneme, dağıtılmış tahmine karşı o e-postayı her IP'den engeller; aynı IP'den 20 hatalı deneme o IP'yi engeller. Başarılı giriş yalnızca o (e-posta, IP) çiftinin sayacını sıfırlar (`app/services/login_throttle.py`, `tests/test_auth.py`).
- **Kalan risk (kabul edildi):** Çok sayıda IP adresi kullanabilen bir saldırgan, bir e-postaya 15 dakikada 50 hatalı deneme yaparak o hesabı yine kilitleyebilir; bu, dağıtılmış şifre tahminini durdurmanın bedelidir. Tek IP'den yapılan kilitleme denemesi yalnızca saldırganın kendi adresini engeller. Saldırı sürerse kaynak adresler denetim günlüğündeki başarısız ve engellenen giriş kayıtlarından görülebilir.
- Gerçek istemci adresi: arka uç nginx'in (üretim) ya da Vite'ın (geliştirme) arkasındadır. nginx `X-Forwarded-For` başlığını istemcinin bağlantı adresiyle ezer; Vite (`xfwd`) bağlantı adresini başlığın sonuna ekler. uvicorn başlığa yalnızca `FORWARDED_ALLOW_IPS`'teki vekilden gelen isteklerde güvenir ve sondan ilk güvenilmeyen adresi alır; istemcinin kendi eklediği değerler dikkate alınmaz.
- **Düzeltildi (dev ortamında `X-Forwarded-For` sahteleme):** Geliştirme ortamında `FORWARDED_ALLOW_IPS: "*"` idi ve arka uç portu bütün arayüzlere açıktı; aynı ağdaki biri doğrudan arka uca sahte başlık göndererek IP bazlı kayıt ve giriş sınırlarını aşabiliyor, `audit_logs.ip_address` alanını sahte yazabiliyordu. Artık compose ağının alt ağı sabittir (dev `172.30.57.0/24`, üretim `172.30.58.0/24`), önyüz konteyneri sabit adres alır (`.10`) ve `FORWARDED_ALLOW_IPS` yalnızca bu adresi içerir. Dev'de arka uç portu yalnızca `127.0.0.1`'e bağlanır; telefon gibi öteki cihazlar önyüzün `/api` vekilini kullanır. Üretimde arka uç zaten yayınlanmıyordu ve nginx başlığı eziyordu; `*` yine de nginx'in adresine daraltıldı. Denetim: önyüz vekili ve doğrudan arka uç üzerinden sahte başlıkla yapılan hatalı girişler günlüğe sahte adresle değil, gerçek bağlantı adresiyle yazıldı. Alt ağ makinedeki başka bir ağla çakışırsa `docker-compose*.yml` içindeki alt ağ, `ipv4_address` ve `FORWARDED_ALLOW_IPS` birlikte değiştirilir.
- **Düzeltildi:** Çıkış yapınca token geçersiz olmuyordu; çalınan bir token süresi bitene kadar (60 dakika) kullanılabiliyor, şifre değiştikten sonra da eski token'lar geçerli kalıyordu. Kullanıcı tablosuna `token_version` eklendi ve JWT'ye `ver` olarak yazılır; her istekte veritabanındaki sürümle karşılaştırılır (`app/core/deps.py`). "Çıkış Yap" sunucuya bildirilir (`POST /auth/logout`) ve sürümü artırır; şifre değişikliği de sürümü artırır ve yalnızca değişikliği yapan oturuma yeni token verir. Böylece eski token'lar (çalınmış kopyalar dahil) 401 alır. Çıkış kullanıcının tüm cihazlardaki oturumlarını kapatır. Bu sürümden önce verilen, `ver` taşımayan token'lar da reddedilir (`tests/test_auth.py`, `tests/test_security_access.py`).
- Testler: bozuk, yanlış anahtarla imzalanmış, süresi dolmuş, `exp` ya da `ver` alanı olmayan, eski sürümlü, `alg: none` ve var olmayan kullanıcıya ait tokenlar 401 alır.
- Sınırlamalar (düzeltilmedi, düşük risk): kayıt ucunun sayacı bellekte ve süreç başınadır (birden fazla uvicorn worker'ında sınır worker sayısıyla çarpılır); giriş sayacında kontrol ve yazma ayrı adımlar olduğundan eşzamanlı isteklerde sınır birkaç deneme aşılabilir; çok sayıda IP'ye dağıtılmış saldırı IP sınırına takılmaz (e-posta başına 50 deneme sınırı yine geçerlidir); kayıtta e-postanın kullanımda olduğu bildirilir (kullanıcı deneyimi gereği); token önyüzde `localStorage`'da tutulur (aşağıda).
- Sonuç: **Uygun** (sınırlamalarla).

#### Token'ın localStorage'da tutulması (A07 notu)

- **Risk:** Erişim token'ı tarayıcıda `localStorage`'da tutulur. Sayfada çalışan herhangi bir betik onu okuyabilir; uygulamada bir XSS açığı olursa saldırgan token'ı çalıp kullanıcı adına istek yapabilir. HttpOnly çerez bu riski kaldırırdı ama CSRF korumasını gerektirir; bu proje kapsamında `Authorization` başlığıyla devam edildi.
- **Alınan önlemler:**
  - React tüm çıktıyı kaçışlar; önyüzde `dangerouslySetInnerHTML` ve `eval` kullanılmaz (A03). Bilinen bir XSS açığı yoktur.
  - API yanıtları kısıtlayıcı bir `Content-Security-Policy` (`default-src 'none'`), `X-Content-Type-Options: nosniff` ve `X-Frame-Options: DENY` taşır; böylece bir API yanıtı tarayıcıda belge olarak açılsa bile betik çalıştıramaz.
  - Excel dışa aktarımında formül enjeksiyonu engellenir (A03).
  - Çalınan bir token'ın ömrü sınırlıdır: en fazla 60 dakika geçerlidir ve kullanıcı çıkış yaptığında ya da şifresini değiştirdiğinde hemen geçersizleşir (token sürümü).
- **Kalan risk:** Önyüz sayfasının (nginx'in sunduğu `index.html`) kendi `Content-Security-Policy` başlığı yoktur (14.12.2026: ekleyen değişiklik ayrı PR'da hazırlanıyor); API'nin CSP'si sayfada çalışan betikleri kısıtlamaz. Önerilen politika: `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' https: data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'` (Ant Design satır içi stil kullandığından `style-src` için `'unsafe-inline'` gerekir). Gerçek tarayıcıda denenerek eklenmelidir.

### A08 – Yazılım ve veri bütünlüğü

- Bağımlılıklar sabit sürümlü ve kilit dosyalıdır; CI her değişiklikte testleri çalıştırır. Güvenilmeyen veriden nesne çözme (pickle vb.) yoktur.
- Paket imza doğrulaması: **doğrulanmadı**.
- Sonuç: **Uygun**.

### A09 – Günlük ve izleme

- **Düzeltildi:** Yönetim işlemlerinin kim tarafından ne zaman yapıldığı yalnızca stok hareketleri ve sipariş geçmişi için izlenebiliyordu. Artık `audit_logs` tablosu (denetim günlüğü) şu olayları kaydeder: rol atama, kullanıcı ve müşteri durum değişikliği (pasife alma ve aktifleştirme), ürün satış fiyatı ya da maliyeti değişikliği, sipariş iptali (yönetici ya da müşteri) başarısız giriş ve hız sınırına takılan (429) giriş denemesi.
- Her kayıtta işlemi yapan kullanıcı, zaman, olay türü, ilgili kayıt (tür, kimlik ve o anki okunur adı: e-posta, SKU ya da sipariş kodu), eski ve yeni değer bulunur. Başarısız girişlerde işlemi yapan bilinmez; denenen e-posta, neden (yanlış şifre ya da kayıtlı olmayan e-posta) ve istemci IP'si tutulur. Engellenen girişlerde denenen e-posta, IP, engelleyen sınır (`email_ip`, `email` ya da `ip`) ve bekleme süresi tutulur; şifre hiçbir kayıtta saklanmaz. Engel süresince her istek kayıt üretmesin diye 15 dakikada bir kayıt yazılır (IP sınırında IP başına, öteki sınırlarda e-posta ve IP başına).
- **Düzeltildi (günlük büyümesi):** Her hatalı giriş, saldırganın yazdığı var olmayan e-postalar dahil süresiz saklanıyordu. Başarısız ve engellenen giriş kayıtları artık `AUDIT_LOGIN_FAILED_RETENTION_DAYS` gün (varsayılan 90) saklanır; eskileri, `login_attempts` temizliğiyle birlikte yeni bir hatalı ya da engellenen denemede silinir. Yönetim işlemlerinin kayıtları silinmez (`tests/test_audit.py`).
- Kayıt, işlemin kendi veritabanı işlemiyle birlikte yazılır: işlem geri alınırsa kayıt da oluşmaz, reddedilen işlemler (ör. kendi rolünü değiştirme) kayıt üretmez. Günlüğü değiştiren ya da silen bir uç nokta yoktur (`app/services/audit.py`).
- Yalnızca yönetici "İşlem Geçmişi" sayfasında (`GET /audit-logs`) kayıtları tarih, kullanıcı ve olay türüne göre süzerek görür; depo personeli ve müşteri 403 alır (`tests/test_audit.py`, `tests/test_security_access.py`).
- Sınırlamalar: yetkisiz erişim denemeleri (401/403) günlüğe yazılmaz; merkezi izleme ve uyarı (ör. çok sayıda başarısız giriş için bildirim) yoktur; yönetim işlemlerinin kayıtları için saklama süresi tanımlı değildir (bu kayıtları yalnızca personel üretir). Günlük uygulama veritabanındadır; veritabanı yöneticisi kayıtları değiştirebilir.
- Sonuç: **Uygun (sınırlamalarla)**.

### A10 – SSRF

- Sunucu kullanıcıdan gelen bir adrese istek atmaz. Ürün görsel adresi (`image_url`) yalnızca `http(s)` olarak doğrulanıp saklanır, sunucu tarafından indirilmez.
- Sonuç: **Uygun**.

## Girdi doğrulama ve sınırlar

- Sayfalama: `page` en fazla 100000, `page_size` en fazla 100 (rapor tablosunda 200), dashboard `limit` en fazla 20.
- Sipariş satır tutarı ve sipariş toplamı `Numeric(12,2)` sınırını (9.999.999.999,99) aşarsa istek 422 ile reddedilir.
- Metin alanları ve arama parametreleri en fazla uzunlukla sınırlıdır (ör. arama 100, adres 1000, açıklama 2000 karakter). Sipariş ve sepet en fazla 100 kalem alır.
- Sonuç: **Uygun**; değişiklik gerekmedi.

## Testler

- `tests/test_security_access.py`: uç nokta envanteri, rol başına erişim matrisi (`ACCESS_MATRIX`: her uç için anonim, müşteri, depo ve yönetici), 401/403 kontrolleri, asistanın servis düzeyindeki rol kuralları, token doğrulaması, IDOR (siparişler, bildirimler).
- `tests/test_security_review.py`: dönem sonu kontrolünde bulunan açıklar (öneri miktarı sınırı, satın alma taslağı düzenleme ve sayım iptali günlüğü).
- `tests/test_security_headers.py`: güvenlik başlıkları ve dokümantasyon yollarında CSP istisnası.
- `tests/test_security_config.py`: CORS davranışı ve JWT algoritma kısıtı.
