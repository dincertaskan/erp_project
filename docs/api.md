# API Özeti

Amberp arka ucunun uç noktalarının özeti. Ayrıntılı istek ve yanıt şemaları için çalışan uygulamada Swagger arayüzünü kullanın: http://localhost:8000/docs (OpenAPI belgesi: `/openapi.json`). Bu sayfalar `ENABLE_DOCS` ayarıyla açılıp kapatılır: geliştirmede varsayılan olarak açıktır, `docker-compose.prod.yml` ile kurulan üretim ortamında kapalıdır ve 404 döner.

## Genel kurallar

- **Adres:** Uç noktalar kök dizindedir (ör. `GET /products`). Önyüz geliştirme sunucusu `/api` önekiyle gelen istekleri öneki kaldırarak arka uca iletir.
- **Kimlik doğrulama:** `POST /auth/login` bir JWT döndürür (`access_token`, `token_type: "bearer"`, `user`). Korunan uçlarda `Authorization: Bearer <token>` başlığı gönderilir. Token süresi varsayılan olarak 60 dakikadır (`ACCESS_TOKEN_EXPIRE_MINUTES`). Token kullanıcının token sürümünü (`ver`) taşır; çıkış ve şifre değişikliği sürümü artırır ve o kullanıcının önceki tüm token'ları 401 `INVALID_TOKEN` alır.
- **Roller:** `admin` (Yönetici), `warehouse` (Depo Personeli), `customer` (Müşteri). Aşağıdaki tablolarda "Personel" Yönetici ve Depo Personelini birlikte ifade eder.
- **Sayfalama:** Sayfalı listeler `page` (varsayılan 1) ve `page_size` (varsayılan 20, en fazla 100) parametrelerini alır ve `{items, total, page, page_size}` biçiminde döner.
- **Sıralama:** `sort` parametresi alan adını alır; azalan sıra için başına `-` eklenir (ör. `sort=-stock`).
- **Tarih filtreleri:** Listelerde `from` ve `to` sorgu parametreleri kullanılır.

## Hata biçimi

Tüm hatalar aynı gövdeyle döner:

```json
{ "code": "INSUFFICIENT_STOCK", "message": "Yetersiz stok. Mevcut: 2.", "details": [...] }
```

| HTTP | Kod | Anlamı |
|---|---|---|
| 401 | `UNAUTHORIZED`, `INVALID_TOKEN`, `ACCOUNT_INACTIVE` | Token yok, geçersiz/süresi dolmuş ya da hesap pasif |
| 403 | `FORBIDDEN` | Rolün bu işleme yetkisi yok |
| 404 | `NOT_FOUND` | Kayıt bulunamadı |
| 409 | `CONFLICT` ve alana özgü kodlar | Çakışma (ör. aynı e-posta, yetersiz stok) |
| 422 | `VALIDATION_ERROR` | Girdi doğrulaması başarısız; `details` içinde `{field, message}` listesi |
| 429 | `TOO_MANY_REQUESTS` | Çok fazla hatalı giriş denemesi; `details.retry_after` saniye cinsinden |
| 503 | `SERVER_BUSY` | Veritabanı bağlantı havuzu dolu; `Retry-After: 1` başlığıyla döner |
| 500 | `INTERNAL_ERROR` | Beklenmeyen hata; ayrıntı yalnızca sunucu logunda |

## Health

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/health` | Herkes | Uygulama ve veritabanı bağlantısının durumu | Veritabanına ulaşılamazsa 503 `{status: "error", database: "unavailable"}` |

## Kimlik

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| POST | `/auth/register` | Herkes | Yeni müşteri hesabı oluşturur (rol her zaman Müşteri). Aynı e-postalı, hesabı olmayan bir müşteri kartı varsa yöneticinin ürettiği `invite_code` gerekir; doğru kodla hesap karta bağlanır | `EMAIL_TAKEN` (409), `INVITE_CODE_REQUIRED` (400), `INVALID_INVITE_CODE` (400, yanlış, süresi geçmiş ya da kullanılmış kod), `TOO_MANY_REQUESTS` (429, aynı IP'den 10 dakikada 5'ten fazla deneme; `Retry-After` başlığı ve `details.retry_after` saniye cinsinden bekleme süresini verir. Sınır `REGISTER_RATE_LIMIT` ve `REGISTER_RATE_WINDOW_MINUTES` ile ayarlanır) |
| POST | `/auth/login` | Herkes | E-posta ve şifreyle giriş; JWT döndürür | `INVALID_CREDENTIALS` (401), `ACCOUNT_INACTIVE` (403), `TOO_MANY_REQUESTS` (429, 15 dakika içinde aynı IP'den aynı e-postaya 5, tüm IP'lerden aynı e-postaya 50 ya da aynı IP'den 20 hatalı deneme; `Retry-After` başlığı bekleme süresini saniye olarak verir) |
| GET | `/auth/me` | Giriş yapmış kullanıcı | Oturumdaki kullanıcının bilgileri | `INVALID_TOKEN` (401) |
| PATCH | `/auth/me` | Giriş yapmış kullanıcı | Profil bilgilerini günceller | `NOT_A_CUSTOMER` (400, müşteriye özgü alanlar personel tarafından gönderilirse) |
| POST | `/auth/me/password` | Giriş yapmış kullanıcı | Şifre değiştirir; önceki tüm token'lar geçersizleşir. Bu oturumun devam etmesi için yeni token döndürür (`access_token`, `token_type`, `user`). Hatalı mevcut şifre girişteki hatalı deneme sayacına (kullanıcının e-postası ve IP) yazılır ve `password_change_failed` olarak günlüğe kaydedilir; girişle aynı sınırlar dolunca doğru şifre de 429 alır | `INVALID_PASSWORD` (400), `TOO_MANY_REQUESTS` (429) |
| POST | `/auth/logout` | Giriş yapmış kullanıcı | Kullanıcının tüm cihazlardaki oturumlarını sonlandırır (204); önceki token'lar 401 alır | |

## Kullanıcılar

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/users` | Yönetici | Kullanıcı listesi (sayfalı; `search`, `role`, `is_active`) | |
| PATCH | `/users/{user_id}/role` | Yönetici | Kullanıcıya rol atar | `SELF_CHANGE` (400), `LAST_ADMIN` (409) |
| PATCH | `/users/{user_id}/status` | Yönetici | Hesabı aktif ya da pasif yapar | `SELF_CHANGE` (400), `LAST_ADMIN` (409) |
| GET | `/audit-logs` | Yönetici | İşlem geçmişi (denetim günlüğü), en yeni önce (sayfalı; `from`, `to`, `actor_id`, `event_type` birden fazla verilebilir). Olaylar: `role_changed`, `user_status_changed`, `customer_status_changed`, `product_price_changed`, `order_cancelled`, `order_shipment_updated` (takip numarası / kargo firması düzeltmesi), `stock_count_completed`, `stock_count_cancelled`, `supplier_created`, `supplier_updated`, `purchase_order_created`, `purchase_order_updated`, `purchase_order_sent`, `purchase_order_received`, `purchase_order_cancelled`, `recommendations_generated` (stok önerisi üretimi: `created`, `skipped` ve sebebe göre `skipped_pending`, `skipped_open_order`, `skipped_recently_rejected`, `category_id` ve okunur `category_name`; tüm kategorilerde ikisi de boş), `recommendation_decided` (öneri kararı: `action`, durum, `order_quantity` önerilen → sipariş edilen, `purchase_order_id` / `purchase_order_code` oluşan taslak), `recommendations_cleaned` (`python -m app.recommendations cleanup --apply` temizliği: silinen `ineligible`, `duplicates`, `notifications` sayıları, verildiyse `before` tarihi; işlemi yapan boş), `login_failed`, `login_throttled` (hız sınırına takılan giriş ya da şifre değiştirme), `password_change_failed` (şifre değiştirmede hatalı mevcut şifre; işlemi yapan oturumdaki kullanıcı). Başarısız ve engellenen giriş kayıtları ile `password_change_failed` kayıtları `AUDIT_LOGIN_FAILED_RETENTION_DAYS` gün (varsayılan 90) saklanır. Her kayıtta `actor` (başarısız ve engellenen girişte boş), `entity_type`, `entity_id`, `entity_label`, `old_value`, `new_value`, `ip_address` | |

## Kategoriler

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/categories` | Personel | Kategori listesi (sayfasız; aktif ürün sayısıyla) | |
| POST | `/categories` | Yönetici | Kategori ekler | `CATEGORY_NAME_TAKEN` (409) |
| PUT | `/categories/{category_id}` | Yönetici | Kategoriyi günceller | `CATEGORY_NAME_TAKEN` (409) |
| PATCH | `/categories/{category_id}/status` | Yönetici | Kategoriyi aktif ya da pasif yapar | |

## Ürünler

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/products` | Personel | Ürün listesi (sayfalı; `search`, `category_id`, `stock_status`, `is_active`, `sort`). `stock_status`: `out_of_stock` (stok = 0), `critical` (0 < stok < eşik), `sufficient` (stok ≥ eşik); eşik ürünün `critical_threshold` alanıdır (bkz. `/stock/critical`). Depo personeli yanıtında `cost_price` yoktur | `INVALID_SORT` (400) |
| POST | `/products` | Yönetici | Ürün ekler (başlangıç stoğu yalnızca burada girilir ve stok geçmişine "Başlangıç stoğu" açıklamalı giriş hareketi olarak yazılır). İsteğe bağlı `supplier_id` (varsayılan tedarikçi) ve `lead_time_days` (tedarik süresi, 0–365 gün); yanıtta `supplier` (`id`, `name`) ve `lead_time_days` döner. İsteğe bağlı `image_url` (en fazla 500 karakter) `https://` ile başlamalıdır; `http://`, protokolsüz (`//`), `javascript:` ve `data:` adresleri reddedilir (arayüzün CSP'si yalnızca https görsellere izin verir), boş değer `null` olarak saklanır | `VALIDATION_ERROR` (422, `image_url`: "Görsel adresi https:// ile başlamalıdır."), `SKU_TAKEN` (409), `CATEGORY_NOT_FOUND`, `CATEGORY_INACTIVE`, `SUPPLIER_NOT_FOUND`, `SUPPLIER_INACTIVE` (400) |
| GET | `/products/next-sku` | Yönetici | Seçilen kategori için SKU önerir | |
| GET | `/products/{product_id}` | Personel | Ürün detayı | `NOT_FOUND` (404) |
| PUT | `/products/{product_id}` | Yönetici | Ürünü günceller. Ürünün mevcut tedarikçisi sonradan pasife alınmışsa korunabilir; yeni atama aktif tedarikçiye yapılır. `image_url` için eklemedeki https kuralı yalnızca adres değiştiğinde uygulanır: gönderilen adres üründe kayıtlı adresle aynıysa (ör. kural öncesi kaydedilmiş bir `http://` adresi) kabul edilir, böylece bu ürünler düzenlenebilir kalır; ancak bu adresler arayüzün CSP'si nedeniyle görüntülenmez. Farklı ve boş olmayan bir adres `https://` olmalıdır; boş değer (adresi kaldırmak) her zaman kabul edilir ve `null` saklanır | `VALIDATION_ERROR` (422, `image_url`), `SKU_TAKEN` (409), `CATEGORY_INACTIVE`, `SUPPLIER_INACTIVE` (400) |
| PATCH | `/products/{product_id}/status` | Yönetici | Ürünü aktif ya da pasif yapar | |
| GET | `/products/{product_id}/movements` | Personel | Ürünün stok hareketleri (sayfalı; `type`, `from`, `to`) | |

## Stok

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| POST | `/stock/movements` | Personel | Elle stok girişi ya da çıkışı; işlemi yapan oturumdan alınır | `INSUFFICIENT_STOCK` (409), `STOCK_CONFLICT` (409), `PRODUCT_INACTIVE` (400) |
| GET | `/stock/movements` | Personel | Stok hareketleri (sayfalı; `from`, `to`, `product_id`, `type`, `user_id`, `order_code`) | |
| GET | `/stock/critical` | Personel | Kritik stoktaki (0 < stok < eşik) aktif ürünler, en kritik olan önce (sayfalı). Stoğu 0 olanlar dahil değildir. Eşik ürünün `critical_threshold` alanıdır: `DYNAMIC_REORDER_POINT=true` iken satış geçmişinden hesaplanan `reorder_point`, değilse ya da hesaplanmamışsa `min_stock` | |
| GET | `/stock/critical/count` | Personel | Kritik stoktaki aktif ürün sayısı (`/stock/critical` ile aynı tanım) | |
| GET | `/stock/summary` | Personel | Stok özeti (aktif ürün, kritik stok, bugünkü hareket) | |
| GET | `/stock/anomalies` | Yönetici | Şüpheli stok çıkışları, skoru yüksek olan önce (sayfalı; `from`, `to`, `product_id`, `min_score`, `only_anomalies`). Tarih verilmezse son 30 gün taranır; aralık en fazla 1 yıl | `INVALID_RANGE` (400) |
| GET | `/stock/anomalies/benchmark` | Yönetici | Yapay hata eklenmiş sentetik veride yakalama raporu (`seed`); veritabanını kullanmaz | |

Hareket türleri (`type`): `in` (Giriş), `out` (Çıkış), `order_out` (Sipariş Çıkışı), `cancel_return` (İptal İadesi), `count_in` (Sayım Fazlası), `count_out` (Sayım Eksiği), `purchase_in` (Satın Alma Girişi). Stok raporunda `in`, `cancel_return`, `count_in` ve `purchase_in` giriş, diğerleri çıkış sayılır.

Anomali skoru (PBI-50) yalnızca çıkışlara (`out`, `order_out`, `count_out`) verilir; sayım farkları `count_out` hareketi olarak girer. Miktar sinyali, aynı ürünün o hareketten önceki en fazla 60 çıkışına göre hesaplanan robust z-skorudur (medyan/MAD); hareketin kendisi ve sonraki hareketler taban çizgisine girmez, ürünün 5'ten az önceki çıkışı varsa miktar sinyali üretilmez. En az 10 adetlik elle ya da sayım çıkışı önceki stoğun %70'ini ya da fazlasını götürüyorsa `high_stock_depletion` sayılır (sipariş çıkışında ayrıca z ≥ 2 gerekir). Saat sinyali İstanbul saatine göredir: 08:00–20:00 dışı `off_hours`, sipariş çıkışında daha düşük ağırlıklıdır. İki sinyal `1 − (1 − miktar)(1 − saat)` ile birleşir; skor ≥ 0,5 anomali sayılır. Yanıtta `score`, `quantity_score`, `time_score`, `z_score`, `local_hour` ve nedenler (`reasons`) döner.

### Stok önerileri

Talep tahminlerinden üretilen sipariş önerileri (PBI-46). Durumlar: `pending` (Beklemede), `approved` (Onaylandı), `adjusted` (Düzeltildi), `rejected` (Reddedildi). Karar yalnızca bekleyen öneriye verilir; öneri satırı `SELECT … FOR UPDATE` ile kilitlenir, böylece aynı öneriye eşzamanlı ya da tekrarlanan onay ikinci bir taslak sipariş üretmez. Onay ve düzeltme `PurchaseOrderService.create_drafts` ile taslak satın alma siparişi oluşturur.

Üretim yalnızca yeniden sipariş gereken ürünlere öneri yazar: aktif ve stoğu kritik eşiğin altında olan ürünler (stok < eşik; kritik stok sayfasıyla aynı kural, `DYNAMIC_REORDER_POINT` açıksa hesaplanmış `reorder_point`). Zaten ele alınan ürünler atlanır; her ürün tek sebeple, bu sırayla sayılır: bekleyen önerisi olan (`skipped_pending`; ürün başına en fazla bir bekleyen öneri olur), taslak / sipariş verildi / kısmen teslim alındı durumundaki bir satın alma siparişinde satırı olan (`skipped_open_order`) ve önerisi son 7 gün içinde (`REJECTION_COOLDOWN_DAYS`, karar zamanından) reddedilen (`skipped_recently_rejected`) ürünler. `skipped` bunların toplamıdır. Talep, ürünün kategorisinin bu iş haftasından (İstanbul saatiyle Pazartesi) başlayan `horizon_weeks` haftalık tahmininden okunur; geçmiş haftaların tahminleri kullanılmaz. Aynı hafta için birden çok tahmin satırı varsa (farklı ufuk ya da model) hafta başına tek satır seçilir: en küçük `horizon`, eşitlikte en son `generated_at`. Öneri listesindeki `forecast_band` aynı kuralla en fazla 8 hafta gösterir. Tahmin yoksa eşik kadar talep varsayılır.

**Bilinen sınırlama:** tahminler kategori düzeyindedir ve kategorinin tüm talebi kategorideki her ürüne ayrı ayrı uygulanır (ürünlere paylaştırılmaz). Aynı kategoride birden çok kritik ürün varsa önerilen miktarlar olduğundan yüksek çıkabilir; yönetici karar verirken miktarı düzeltebilir (`adjust`).

Eşzamanlı üretimler işlem düzeyinde danışma kilidiyle (`pg_advisory_xact_lock`) sıraya girer. Yeni öneri oluşursa yöneticilere üretim başına tek özet bildirim gider. Her üretim `recommendations_generated`, her karar `recommendation_decided` olarak `audit_logs`'a yazılır.

Eski üretim (#122 öncesi) ürün stoğunu okuyamadığı için her basışta her aktif ürüne bekleyen öneri ve her öneri için yöneticilere ayrı bildirim yazıyordu. Bu kayıtlar `python -m app.recommendations cleanup` komutuyla temizlenir; komut varsayılan olarak yalnızca sayar, `--apply` ile tek işlemde siler. Kurallar kaydın yaşına bakmaz: bugünkü kurala artık uymayan her bekleyen öneri, ne zaman oluşturulduğundan bağımsız olarak silinir (örneğin dün üretilmiş, bugün stoğu kritik eşiğin üstüne çıkmış ürünün önerisi). Yalnızca eski kayıtları silmek için `--before YYYY-MM-DD` verilir: üç türde de yalnızca `created_at`'i o günün başından (İstanbul) önce olan kayıtlar sayılır ve silinir; mükerrerlerde sıralama yine tüm bekleyen öneriler üzerinden yapılır, en yeni öneri kalır:

- **Kurala uymayan bekleyen öneri (`ineligible`):** ürünü pasif ya da stoğu kritik eşiğe eşit veya üstünde olan `pending` öneriler (eşik üretimdekiyle aynı).
- **Mükerrer bekleyen öneri (`duplicates`):** aynı ürünün birden fazla `pending` önerisi varsa en yenisi (`created_at`, sonra `id`) dışındakiler.
- **Eski öneri bildirimi (`notifications`):** eski kodun öneri başına yazdığı (`type` `recommendation_pending`, `entity_type` `recommendation`, `entity_id` öneri kimliği) okunmamış bildirimlerden önerisi bu temizlikte silinen ya da artık var olmayanlar.

Karar verilmiş öneriler (`approved`, `adjusted`, `rejected`), satın alma siparişleri, denetim kayıtları, okunmuş bildirimler ve üretim başına özet bildirimler (`entity_type` `recommendation_run`) silinmez. Bir şey silindiyse `recommendations_cleaned` denetim kaydı yazılır (`--before` verildiyse kayıtta `before` tarihi de bulunur); komut tekrar çalıştırılabilir, ikinci çalıştırma bir şey silmez.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/stock/recommendations` | Yönetici | Öneriler, en yeni önce (`status`, `category_id`) ve kabul oranı metrikleri | |
| GET | `/stock/recommendations/metrics` | Yönetici | Kabul oranı metrikleri | |
| POST | `/stock/recommendations/generate` | Yönetici | Stoğu kritik eşiğin altındaki aktif ürünler için öneri üretir (`category_id`, `horizon_weeks` 1–8, `holding_cost` ≥ 0, `shortage_cost` > 0); bekleyen önerisi, açık satın alma siparişi olan ya da önerisi son 7 günde reddedilen ürün atlanır. Yanıt: `{created, skipped, skipped_pending, skipped_open_order, skipped_recently_rejected}` | `VALIDATION_ERROR` (422) |
| POST | `/stock/recommendations/{recommendation_id}/decide` | Yönetici | Karar verir (`action`: `approve`, `adjust`, `reject`; `adjust` için `quantity` ≥ 1; `note`) | `NOT_FOUND` (404), `RECOMMENDATION_ALREADY_DECIDED` (409), `VALIDATION_ERROR` (422, `adjust` miktarsız) |

### Stok sayımı

Sayım durumları: `draft` (Açık), `completed` (Tamamlandı), `cancelled` (İptal). Açık sayıma ürün başına sayılan miktar girilir; stok ancak sayım tamamlanınca değişir. Stok sipariş onayında düşülür ama ürün raftan kargoda çıkar; bu yüzden rafta beklenen miktar (`expected_qty`) sistem stoğu (`system_qty`) ile Hazırlanıyor durumundaki uygulama siparişlerindeki miktarın (`reserved_qty`) toplamıdır. Kargolanmış siparişler ve Olist'ten aktarılan siparişler dahil edilmez. Tamamlanırken her satırın farkı (`difference` = sayılan − beklenen) `count_in` ya da `count_out` hareketiyle, "Sayım düzeltmesi #<sayım no>" açıklamasıyla stoğa işlenir; yeni stok sayılan − `reserved_qty` olur. Farkı 0 olan satır hareket yazmaz. Bir üründe sayılan miktar `reserved_qty`'den azsa sayım tamamlanmaz (`STOCK_COUNT_BELOW_RESERVED`, `details` içinde `product_id`, `sku`, `name`, `counted`, `reserved`). Satırlarda `system_qty`, `reserved_qty`, sayılan miktar (`counted_qty`), `difference`, giriş zamanı (`counted_at`) ve yazılan hareket (`movement_id`) saklanır. Açık sayımda bu değerler güncel stok ve siparişlere göre hesaplanır. Tamamlanma `audit_logs`'a `stock_count_completed`, iptal `stock_count_cancelled` olayı olarak yazılır.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/stock/counts` | Personel | Sayımlar (sayfalı; `status`), açık olanlar önce; `line_count` ve `difference_count` ile | |
| POST | `/stock/counts` | Personel | Yeni açık sayım (`note` isteğe bağlı) | |
| GET | `/stock/counts/{count_id}` | Personel | Sayım ve satırları | |
| PUT | `/stock/counts/{count_id}/lines` | Personel | Ürünün sayılan miktarını girer (`product_id`, `counted_qty` ≥ 0); ürün sayımda varsa günceller | `STOCK_COUNT_CLOSED` (409), `PRODUCT_INACTIVE` (400) |
| DELETE | `/stock/counts/{count_id}/lines/{product_id}` | Personel | Ürünü açık sayımdan çıkarır | `STOCK_COUNT_CLOSED` (409) |
| POST | `/stock/counts/{count_id}/complete` | Personel | Farkları stoğa işler ve sayımı kapatır | `STOCK_COUNT_EMPTY` (400), `STOCK_COUNT_BELOW_RESERVED` (409), `STOCK_COUNT_CLOSED` (409), `STOCK_CONFLICT` (409) |
| POST | `/stock/counts/{count_id}/cancel` | Personel | Açık sayımı stoğa dokunmadan kapatır | `STOCK_COUNT_CLOSED` (409) |

## Tedarikçiler ve satın alma

Tedarikçiler (PBI-48) silinmez, pasife alınır; pasif tedarikçiye yeni satın alma siparişi verilemez. Ad büyük/küçük harf duyarsız tekildir. Ekleme ve güncelleme (durum değişikliği dahil) `audit_logs`'a `supplier_created` / `supplier_updated` olarak yazılır; güncellemede yalnızca değişen alanlar saklanır.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/suppliers` | Personel | Tedarikçiler, ada göre (sayfalı; `search` ad/yetkili/e-posta, `is_active`); `product_count` varsayılan tedarikçisi bu olan aktif ürün sayısıdır | |
| GET | `/suppliers/{supplier_id}` | Personel | Tedarikçi kartı | `NOT_FOUND` (404) |
| POST | `/suppliers` | Yönetici | Tedarikçi ekler (`name`, `contact_name`, `phone`, `email`, `address`, `note`, `is_active`) | `SUPPLIER_NAME_TAKEN` (409) |
| PUT | `/suppliers/{supplier_id}` | Yönetici | Tedarikçiyi günceller | `SUPPLIER_NAME_TAKEN` (409) |
| PATCH | `/suppliers/{supplier_id}/status` | Yönetici | Aktif ya da pasif yapar | |

Satın alma siparişi durumları: `draft` (Taslak), `ordered` (Sipariş Verildi), `partially_received` (Kısmen Teslim Alındı), `received` (Teslim Alındı), `cancelled` (İptal). Kod `SAT-YYYY-NNNNNN` biçimindedir; sıra her yıl 000001'den başlar (`purchase_order_code_counters`, sipariş kodlarındaki yıllık sayaçla aynı yöntem). Taslak oluşturulurken kod alınır. Satırda birim maliyet (`unit_cost`) verilmezse ürünün maliyet fiyatı kullanılır. Sipariş gönderilince `order_date` bugün (İstanbul) olur; `expected_date` boşsa (ya da geçmişte kaldıysa) sipariş günü + satırlardaki en uzun tedarik süresidir. Tedarik süresi girilmemiş ürün için `REORDER_LEAD_TIME_DAYS` (varsayılan 7) kullanılır. Teslim beklenen (`ordered`, `partially_received`) ve beklenen tarihi bugünden önce olan sipariş `is_late: true` döner.

Teslim alma kalan miktarları `purchase_in` hareketiyle, "Satın alma siparişi SAT-…" açıklamasıyla ve `stock_movements.purchase_order_id` bağlantısıyla stoğa işler. İşlem tek veritabanı işlemidir: sipariş satırı `SELECT … FOR UPDATE` ile, ürünler stok defterinin kilidiyle kilitlenir; eşzamanlı ikinci teslim alma ilkinin bitmesini bekler ve kalan miktarı görür, böylece aynı miktar iki kez stoğa girmez. Gövde boşsa kalanın tamamı alınır; `lines` (`line_id`, `quantity`) verilirse yalnızca o satırlar alınır (kısmi teslim). Tümü gelince durum `received` olur. Teslim alınmış ya da kısmen teslim alınmış siparişin iptalinde gelen miktarlar stokta kalır. Oluşturma, taslak düzenleme (tedarikçi, beklenen tarih, satır sayısı ya da toplam maliyet değiştiyse), gönderme, teslim alma ve iptal `audit_logs`'a `purchase_order_created`, `purchase_order_updated`, `purchase_order_sent`, `purchase_order_received`, `purchase_order_cancelled` olarak yazılır. Durum geçişleri (kısmi teslimler dahil) `history` içinde işlemi yapan kişiyle döner.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/purchase-orders` | Personel | Siparişler, en yeni önce (sayfalı; `status` birden çok, `supplier_id`, `search` kod, `late=true` gecikenler); `line_count`, `total_cost`, `is_late` ile | |
| POST | `/purchase-orders` | Yönetici | Taslak (`supplier_id`, `expected_date`, `note`, `lines`: `product_id`, `quantity`, `unit_cost`) | `SUPPLIER_NOT_FOUND`, `SUPPLIER_INACTIVE`, `PRODUCT_INACTIVE`, `INVALID_EXPECTED_DATE` (400), `NOT_FOUND` (404) |
| POST | `/purchase-orders/drafts` | Yönetici | (ürün, miktar) listesinden ürünlerin varsayılan tedarikçisine göre gruplanmış taslaklar (`items`: `product_id`, `quantity`; `note`). Aynı ürün tekrar verilirse miktarlar toplanır. Tedarikçisi olmayan, tedarikçisi ya da kendisi pasif olan ürünler `skipped` içinde döner. Yanıt: `orders`, `skipped` | `NO_DEFAULT_SUPPLIER` (400, hiç taslak oluşmadıysa), `NOT_FOUND` (404) |
| GET | `/purchase-orders/{order_id}` | Personel | Sipariş, satırlar (`received_qty`, `remaining_qty`) ve durum geçmişi | `NOT_FOUND` (404) |
| PUT | `/purchase-orders/{order_id}` | Yönetici | Taslağı günceller; satırlar verilen listeyle değiştirilir | `PURCHASE_ORDER_NOT_DRAFT` (409) |
| POST | `/purchase-orders/{order_id}/send` | Yönetici | Taslak → sipariş verildi | `PURCHASE_ORDER_NOT_DRAFT` (409), `SUPPLIER_INACTIVE` (400) |
| POST | `/purchase-orders/{order_id}/receive` | Personel | Teslim alır ve stoğa işler (gövde isteğe bağlı: `lines`) | `PURCHASE_ORDER_ALREADY_RECEIVED`, `PURCHASE_ORDER_NOT_RECEIVABLE`, `RECEIPT_EXCEEDS_REMAINING`, `STOCK_CONFLICT` (409), `PURCHASE_ORDER_LINE_NOT_FOUND`, `RECEIPT_EMPTY` (400) |
| POST | `/purchase-orders/{order_id}/cancel` | Yönetici | Taslak, verilmiş ya da kısmen teslim alınmış siparişi iptal eder | `PURCHASE_ORDER_CLOSED` (409) |

Öneri ekranı (PBI-46) için giriş noktası `POST /purchase-orders/drafts` ya da servis düzeyinde `PurchaseOrderService.create_drafts(actor, items, note)`'tur: onaylanan önerilerin (ürün, miktar) listesi verilir, taslaklar varsayılan tedarikçiye göre oluşur. Kritik stok sayfasındaki "Satın Alma Taslağı Oluştur" da aynı ucu kullanır; önerilen miktar ürünün eksik miktarıdır (`shortage` = kritik eşik − stok).

## Bildirimler

Uygulama içi bildirimler (PBI-51, FR-25) alıcı kullanıcı başına satır olarak tutulur; okundu işareti (`read_at`) kişiseldir. Türler (`type`): `critical_stock` (Kritik Stok), `purchase_order_late` (Geciken Satın Alma), `recommendation_pending` (Onay Bekleyen Öneri). Her bildirimde `title`, `body`, önyüz rotası `link`, `entity_type` / `entity_id`, `created_at`, `read_at` döner. Aynı kayıt için kullanıcı başına tek okunmamış bildirim olur (kısmi tekil indeks); durum sürdükçe yeni bildirim üretilmez.

- **critical_stock:** stok defteri (`apply_movement`) bir hareket ürünün stoğunu kritik eşiğin altına indirdiğinde (önceki stok ≥ eşik > yeni stok; eşik `critical_threshold`, 0 ise bildirim yok, pasif ürün hariç) aktif yönetici ve depo personeline, hareketle aynı işlemde yazar. Hareket başarısız olursa bildirim de yazılmaz. Stok yeniden eşiğe ulaşınca o ürünün okunmamış kritik stok bildirimleri okundu sayılır.
- **purchase_order_late:** `python -m app.notifications [--date YYYY-MM-DD]` komutu (cron ile, ör. her sabah) teslim beklenen (`ordered`, `partially_received`) ve `expected_date`'i bugünden önce olan siparişleri aktif yönetici ve depo personeline bildirir. Her kullanıcıya sipariş başına bir kez bildirilir; komut tekrar çalıştırılabilir. Uygulama içinde zamanlayıcı yoktur.
- **recommendation_pending:** öneri üretimi (PBI-46) `app.services.notifications.notify_recommendation_pending(db, count=…, first_recommendation_id=…, link="/stock/recommendations")` işlevini önerileri yazdığı işlemde bir kez çağırır (commit çağıranındır). Aktif yöneticilere üretim başına tek özet bildirim gider ("N yeni stok önerisi onay bekliyor"; `entity_type` `recommendation_run`, `entity_id` üretimin ilk yeni önerisi). Yeni öneri yoksa bildirim yazılmaz.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/notifications` | Personel | Oturumdaki kullanıcının bildirimleri, en yeni önce (sayfalı; `unread=true` yalnızca okunmamışlar) | |
| GET | `/notifications/unread-count` | Personel | Okunmamış bildirim sayısı (`count`) | |
| POST | `/notifications/{notification_id}/read` | Personel | Bildirimi okundu işaretler; okunmuşsa değiştirmez | `NOT_FOUND` (404, başkasının bildirimi dahil) |
| POST | `/notifications/read-all` | Personel | Kullanıcının tüm okunmamış bildirimlerini okundu işaretler; işaretlenen sayıyı (`count`) döner | |

## Siparişler

Durumlar: `pending` (Onay Bekliyor), `preparing` (Hazırlanıyor), `shipped` (Kargolandı), `completed` (Tamamlandı), `cancelled` (İptal). Stok, sipariş onaylanırken düşülür. Olist'ten aktarılan siparişler salt okunurdur.
Olist'te gerçek iptal tarihi bulunmadığından, iptal edilen siparişlerin
`cancelled_at` alanı gerçekleşmiş son bilinen işlem tarihiyle doldurulur.
Başka işlem tarihi yoksa siparişin oluşturulma tarihi kullanılır.
Bu değer gerçek iptal tarihi değil, kaynak veriden türetilen tahmini tarihtir.

Kargo bilgisi: kargoya verilen siparişte `tracking_number` (5–40 karakter; yalnızca harf, rakam ve tire; baştaki ve sondaki boşluklar silinir) ve isteğe bağlı `carrier` (kargo firması, en fazla 40 karakter, serbest metin) tutulur. Sipariş detayında (`/orders/{order_id}` ve `/me/orders/{order_id}`) bu alanlar ile `estimated_delivery` (`{earliest, latest}`, `YYYY-MM-DD`) döner: kargo tarihinden (`shipped_at`, İstanbul saati) sonraki 1. ve 3. iş günü; Cumartesi ve Pazar sayılmaz, resmi tatiller dikkate alınmaz. `estimated_delivery` yalnızca Kargolandı durumunda doludur. Olist'ten aktarılan ve bu özellikten önce kargolanan siparişlerde `tracking_number` boştur.

**Sipariş kodu** (karar, PBI-10): `SIP-YYYY-NNNNNN`. `YYYY` siparişin oluşturulduğu yıldır (İstanbul saati; 31 Aralık 23:59'da verilen sipariş eski yıla, 1 Ocak 00:00'da verilen yeni yıla yazılır). `NNNNNN` o yıl içindeki sıradır ve **her yıl `000001`'den yeniden başlar**; kod yıl ile birlikte benzersizdir (`SIP-2026-000001` ile `SIP-2027-000001` farklı siparişlerdir). Sayaç `order_code_counters` tablosunda yıl başına bir satırdır ve siparişle aynı işlemde artırılır: eşzamanlı siparişler aynı numarayı alamaz, hata veren sipariş oluşturma numara tüketmez. Bir yılda 999.999'u aşan sıra 7 haneye uzar. Olist'ten aktarılan siparişler kendi `OL-` önekli kodlarını taşır ve bu sayaca dahil değildir.

İş kuyrukları yalnızca uygulamada oluşturulan siparişleri (`source=app`) kapsar: depo personelinin sipariş listesi, durum sayıları ve detay erişimi ile dashboard'daki onay bekleyen sayısı Olist siparişlerini içermez; yönetici listesi ve sayıları tüm siparişleri gösterir.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/orders` | Personel | Sipariş listesi (sayfalı; `status`, `search`, `customer_id`, `from`, `to`). Depo personeli yalnızca Hazırlanıyor ve Kargolandı durumlarını görür. Her satırda `stock_sufficient` döner: Onay Bekliyor siparişte bütün kalemlerin stoğu yetiyorsa `true`, en az bir kalemde yetmiyorsa `false`, diğer durumlarda `null` (liste sorgusunun içinde hesaplanır, sayfadaki sipariş sayısı kadar ek sorgu çalışmaz) | |
| POST | `/orders` | Yönetici | Müşteri adına sipariş girer (Onay Bekliyor); stok yetmeyen kalemler `shortages` alanında bildirilir | `CUSTOMER_NOT_FOUND`, `CUSTOMER_INACTIVE`, `PRODUCT_NOT_FOUND`, `PRODUCT_INACTIVE` (400) |
| POST | `/orders/pick-list` | Personel | Toplama listesi: `{order_ids}` (1–200) siparişlerin kalemleri ürün başına toplanır, SKU sırasıyla | `ORDERS_NOT_PREPARING` (422, `details.order_codes`), `NOT_FOUND` (404) |
| POST | `/orders/bulk-ship` | Personel | `{order_ids, shipments?}` (1–200) siparişleri tek işlemde Hazırlanıyor → Kargolandı yapar; biri bile uygun değilse hiçbiri değişmez. `shipments` isteğe bağlı `[{order_id, tracking_number, carrier?}]` listesidir; takip numarası verilmeyen siparişler numarasız kargolanır, numara sonradan `PUT /orders/{order_id}/shipment` ile eklenir | `ORDERS_NOT_PREPARING` (409, `details.order_codes`), `NOT_FOUND` (404), `VALIDATION_ERROR` (422; seçilmeyen ya da tekrarlanan sipariş, geçersiz takip numarası) |
| GET | `/orders/{order_id}` | Personel | Sipariş detayı ve izin verilen işlemler (`allowed_actions`); Onay Bekliyor siparişte stoğu yetmeyen kalemler `shortages` alanında, özet `stock_sufficient` alanında döner (diğer durumlarda `null`) | `NOT_FOUND` (404) |
| POST | `/orders/{order_id}/approve` | Yönetici | Onay Bekliyor → Hazırlanıyor; tüm kalemlerin stoğu tek işlemde düşülür | `INSUFFICIENT_STOCK` (409, `details` içinde tüm eksikler), `INVALID_TRANSITION` (409) |
| POST | `/orders/{order_id}/ship` | Personel | Hazırlanıyor → Kargolandı; gövde `{tracking_number, carrier?}`, takip numarası zorunlu | `VALIDATION_ERROR` (422), `INVALID_TRANSITION` (409) |
| PUT | `/orders/{order_id}/shipment` | Personel | Kargolandı durumundaki uygulama siparişinin takip numarasını ve kargo firmasını düzeltir (`{tracking_number, carrier?}`); değişiklik denetim günlüğüne `order_shipment_updated` olarak yazılır | `SHIPMENT_NOT_EDITABLE` (409), `VALIDATION_ERROR` (422), `NOT_FOUND` (404) |
| POST | `/orders/{order_id}/complete` | Yönetici | Kargolandı → Tamamlandı | `INVALID_TRANSITION` (409) |
| POST | `/orders/{order_id}/cancel` | Yönetici | Onay Bekliyor ya da Hazırlanıyor → İptal; hazırlanan siparişte düşülen stok geri eklenir | `INVALID_TRANSITION` (409) |

## Müşteriler

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/customers` | Yönetici | Müşteri listesi; sipariş sayısı, toplam harcama, son sipariş (sayfalı) | |
| POST | `/customers` | Yönetici | Müşteri kaydı ekler | `EMAIL_TAKEN` (409) |
| GET | `/customers/cities` | Yönetici | Şehir filtresi için kayıtlı şehirler | |
| GET | `/customers/{customer_id}` | Yönetici | Müşteri detayı. Geçerli bir davet kodu varsa `invite_expires_at` son geçerlilik zamanını verir | `NOT_FOUND` (404) |
| PUT | `/customers/{customer_id}` | Yönetici | Müşteriyi günceller | `EMAIL_TAKEN` (409), `EMAIL_LOCKED` (400, giriş hesabı olan müşterinin e-postası), `READ_ONLY` (400, Olist kaydı) |
| PATCH | `/customers/{customer_id}/status` | Yönetici | Müşteriyi aktif ya da pasif yapar | |
| POST | `/customers/{customer_id}/invite` | Yönetici | Kayıtta bu karta bağlanmak için tek kullanımlık, 7 gün geçerli davet kodu üretir (`code`, `expires_at`); önceki kod geçersizleşir. Kod yalnızca bu yanıtta döner | `HAS_ACCOUNT` (409), `CUSTOMER_INACTIVE` (400), `READ_ONLY` (400, Olist kaydı) |
| GET | `/customers/{customer_id}/orders` | Yönetici | Müşterinin siparişleri (sayfalı; `status`, `from`, `to`) | |

## Dashboard

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/dashboard/summary` | Yönetici | Bugünkü ve bu ayki satış, onay bekleyen sipariş (yalnızca `source=app`) ve kritik stok sayıları | |
| GET | `/dashboard/sales-trend` | Yönetici | Satış trendi (`granularity`: `day` ya da `month`) | |
| GET | `/dashboard/top-products` | Yönetici | En çok satan ürünler (`period`: `today`, `week`, `month`; `limit` 1–20) | |

Olist siparişleri 2016–2018 tarihlidir; dashboard'un güncel dönemlerde veri göstermesi için aktarım `--shift-to-today` ile yapılabilir (`python -m app.olist --data-dir data/olist --shift-to-today`). Tüm sipariş zamanları tek bir sabit süreyle ileri kaydırılır, en son sipariş aktarım anına (İstanbul saatiyle bugün) düşer; sıra ve aralar korunur, aktarım anından sonraya düşen onay/kargo/teslim olayları henüz gerçekleşmemiş sayılır. Olist ürünlerinin başlangıç stoğu son 8 haftanın satışına göre (haftalık ortalamanın 4 katı, en az 2) stok defterinden "Başlangıç stoğu" girişi olarak yazılır; ayrıntılar `app/olist/importer.py` belgesindedir.

## Raporlar

Tüm raporlar `from` ve `to` (tarih, iki uç dahil, İstanbul saati) alır. `format=xlsx` ile aynı rapor Excel dosyası olarak iner.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/reports/sales` | Yönetici | Satış raporu: ciro, maliyet, brüt kâr (`group_by`, `category_id`) | `INVALID_RANGE` (400, ters aralık ya da 3 yıldan uzun) |
| GET | `/reports/stock` | Yönetici | Dönem başı/sonu stok, dönem içi giriş-çıkış ve stok değeri (`category_id`) | `INVALID_RANGE` (400) |
| GET | `/reports/orders` | Yönetici | Sipariş raporu (`status`; JSON sayfalı, `page_size` en fazla 200; Excel en fazla 10.000 satır; kesilirse dosyadaki not satırı bunu belirtir) | `INVALID_RANGE` (400) |

## Tahminler

Kategori bazlı haftalık talep tahminleri (PBI-45). Haftalar İstanbul saatiyle Pazartesi başlar; `forecast_week` tahmin edilen haftanın Pazartesi'sidir. `horizon` tahminin üretildiği haftadan kaçıncı hafta olduğunu verir (1 = üretildiği hafta); aynı hafta için farklı haftalarda üretilmiş tahminler ayrı satırlardır. `q10`, `q50`, `q90` haftalık satış adedinin %10, %50 ve %90 kantilleridir. Model (`model_name`: `moving_average_4w`): medyan son 4 tamamlanmış haftanın ortalaması, alt ve üst sınır bu yöntemin son 8 haftadaki hatalarının kantilleridir; satış ciroya giren siparişlerden (Hazırlanıyor, Kargolandı, Tamamlandı) sayılır. Yalnızca aktif kategoriler için üretilir. Kategori silinirse tahminleri de silinir.

Tahminler haftada bir `python -m app.forecasts` komutuyla üretilir (`--weeks-ahead`, `--as-of`); uygulama içinde zamanlayıcı yoktur. Aynı hafta için yeniden üretmek kaydın üzerine yazar.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/forecasts` | Yönetici | Tahminler, en yeni hafta önce (sayfalı; `category_id`, `from`, `to`: tahmin edilen haftanın tarihi, iki uç dahil) | |
| POST | `/forecasts/run` | Yönetici | Tahminleri hemen üretir (`weeks_ahead` 1–12, varsayılan 4); hafta, kategori ve satır sayısını döner | |

## Asistan

Doğal dil ERP asistanı (PBI-49) personel aracıdır. Sorgu ve onay uçları yalnızca Personele açıktır; müşteri bu uçlara istek gönderdiğinde istek servise ulaşmadan `FORBIDDEN` (403) döner. Sorgular mevcut okuma servislerine yönlendirilir ve her araç ayrıca kendi rol kısıtını uygular (stok özeti, kritik stok ve hareketler Personel; tahminler ve satış raporu Yönetici). Veri değiştiren niyetler (`generate_forecasts`, `record_stock_movement`, `create_purchase_draft`) çalıştırılmaz, `confirmation_required` ile onay ister.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/assistant/sample-queries` | Yönetici, Depo Personeli | Asistan ekranındaki hazır sorulardan kullanıcının rolüyle yanıt alabileceklerini döner (`items`); her sorunun yönlendirildiği aracın rol yetkisine göre süzülür (depo personeli satış raporu ve tahmin sorularını görmez) | `FORBIDDEN` (403, müşteri) |
| POST | `/assistant/query` | Yönetici, Depo Personeli | Doğal dil sorgusunu (`query`, 1–500 karakter) okuma aracına yönlendirir ve sonucu döner | `FORBIDDEN` (403, müşteri ya da rol araca yetkili değilse) |
| POST | `/assistant/confirm` | Yönetici, Depo Personeli | Onay isteyen niyeti (`tool`, `query`) onaylar. İşlem çalıştırılmaz; yanıtta `data.executed: false` döner ve kullanıcı işlemi ilgili ekrandan tamamlar | `FORBIDDEN` (403, müşteri), `VALIDATION_ERROR` (422, `tool` bilinen bir işlem değilse) |
| POST | `/assistant/validate` | Yönetici | Dahili doğrulama seti: 30 örnek sorgunun yönlendirme doğruluğu ve rol/onay kontrolleri | `FORBIDDEN` (403, yönetici dışı) |

## Mağaza

Müşteri arayüzünün uçları. Sepet tarayıcıda tutulur; sunucu sipariş anında sepeti yeniden doğrular.

| Yöntem | Yol | Rol | Amaç | Önemli hatalar |
|---|---|---|---|---|
| GET | `/catalog/categories` | Müşteri | İçinde satışta ürün bulunan aktif kategoriler | |
| GET | `/catalog/products` | Müşteri | Katalog (sayfalı; `search`, `category_id`, `min_price`, `max_price`, `in_stock`, `sort`); maliyet dönmez | |
| GET | `/catalog/products/{product_id}` | Müşteri | Ürün detayı | `PRODUCT_UNAVAILABLE` (404) |
| GET | `/catalog/products/{product_id}/also-bought` | Müşteri | "Bunu alanlar bunları da aldı": en fazla `limit` (1–12, varsayılan 4) görünür ve stokta ürün; her biri `reason` ile (`birlikte_alinan`: ürün düzeyi birliktelik kuralı, `kategori`: birlikte alınan kategori ya da aynı kategori). Sıra: kurallar (confidence, lift) → birlikte alınan kategorilerin en çok satanları → aynı kategori | `PRODUCT_UNAVAILABLE` (404) |
| POST | `/catalog/products/{product_id}/demand` | Müşteri | "Stoğa gelince haber ver" talebi açar (gövde isteğe bağlı: `quantity`, 1–10.000, varsayılan 1); yalnızca stokta olmayan ürün için. Açık talep varsa yenisi açılmaz, miktarı güncellenir. Talep, ürünün stoğunu artıran ilk harekette bildirilmiş sayılır | `PRODUCT_IN_STOCK` (409), `PRODUCT_UNAVAILABLE` (404), `NO_CUSTOMER_PROFILE` (403) |
| DELETE | `/catalog/products/{product_id}/demand` | Müşteri | Ürün için açık talebi geri çeker (204); açık talep yoksa da başarılı döner | `NO_CUSTOMER_PROFILE` (403) |
| GET | `/me/demand-requests` | Müşteri | Kendi açık talepleri ve kapatılmamış stok bildirimleri; `notified_at` dolu olanlar stoğa girmiştir | `NO_CUSTOMER_PROFILE` (403) |
| POST | `/me/demand-requests/seen` | Müşteri | Stoğa giren ürün bildirimlerini kapatır (204); kapatılanlar bir daha listelenmez | `NO_CUSTOMER_PROFILE` (403) |
| POST | `/me/cart/validate` | Müşteri | Sepeti güncel fiyat, satış durumu ve stokla karşılaştırır | |
| POST | `/me/orders` | Müşteri | Sipariş verir (Onay Bekliyor) | `CART_CHANGED` (409, `details` içinde sorunlu kalemler), `NO_CUSTOMER_PROFILE`, `CUSTOMER_INACTIVE` (403) |
| GET | `/me/orders` | Müşteri | Kendi siparişleri, en yenisi önce (sayfalı; `status_group`, `search`, `from`, `to`). Her siparişte `payment_method` döner; sepet, son siparişin ödeme yöntemini varsayılan seçer | |
| GET | `/me/orders/{order_id}` | Müşteri | Kendi sipariş detayı; kargolanmışsa `tracking_number`, `carrier` ve `estimated_delivery` dahil | `NOT_FOUND` (404) |
| POST | `/me/orders/{order_id}/cancel` | Müşteri | Onay bekleyen siparişini iptal eder | `CANNOT_CANCEL` (409) |
