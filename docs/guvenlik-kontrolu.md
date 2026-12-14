# Güvenlik Kontrolü (OWASP Top 10 – 2021)

Tarih: 22.11.2026. Kapsam: `backend/` (FastAPI API) ve `frontend/` bağımlılıkları. Kontrol kod incelemesi, bağımlılık taraması ve otomatik testlerle yapıldı; sızma testi yapılmadı.

Sonuç değerleri: **Uygun** (sorun bulunmadı), **Düzeltildi** (bu çalışmada giderildi), **Açık** (bulundu, giderilmedi), **Kapsam dışı** (gerekçesiyle), **doğrulanmadı** (kontrol edilemedi).

## Özet

| Madde | Konu | Sonuç |
|---|---|---|
| A01 | Erişim denetimi hataları | Uygun (testlerle doğrulandı) |
| A02 | Kriptografik hatalar | Düzeltildi |
| A03 | Enjeksiyon | Uygun; Excel formül enjeksiyonu Düzeltildi |
| A04 | Güvensiz tasarım | Düzeltildi (kalan risk belgelendi) |
| A05 | Güvenlik yanlış yapılandırması | Düzeltildi |
| A06 | Zafiyetli ve güncel olmayan bileşenler | Uygun |
| A07 | Kimlik doğrulama hataları | Uygun (sınırlamalarla) |
| A08 | Yazılım ve veri bütünlüğü hataları | Uygun |
| A09 | Güvenlik günlüğü ve izleme eksikleri | Uygun (sınırlamalarla) |
| A10 | Sunucu taraflı istek sahteciliği (SSRF) | Uygun |

## Ayrıntılar

### A01 – Erişim denetimi

- `tests/test_security_access.py` uygulamadaki tüm uç noktaları otomatik toplar. Herkese açık olanlar (`/health`, `/auth/register`, `/auth/login`, Swagger/ReDoc/OpenAPI) dışındaki her uç nokta tokensız istekte 401 döndürür.
- Müşteri tokenı personel uçlarında (`/users`, `/products`, `/stock`, `/orders`, `/customers`, `/dashboard`, `/reports`, `/categories`) 403 alır. Depo personeli yalnızca yönetici uçlarında 403 alır. Personel mağaza uçlarında (`/catalog`, `/me`) 403 alır.
- Rol kısıtı olmayan korumalı uç yalnızca profil uçlarıdır (`/auth/me`, `/auth/me/password`). Yeni bir uç rol belirtmeden eklenirse test kırılır.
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
- Düzeltme (önyüz): nginx önyüzün tüm yanıtlarına (`index.html`, `/assets/`, öteki statik dosyalar) `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin` ve `Permissions-Policy: camera=(self), microphone=(), geolocation=()` ekler (`frontend/nginx-security-headers.conf`). Politika: `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https:; font-src 'self' data:; connect-src 'self'; media-src 'self' blob:; worker-src 'self' blob:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'`. `'unsafe-inline'` yalnızca stil içindir (Ant Design CSS-in-JS); betikte `'unsafe-inline'` ve `'unsafe-eval'` yoktur. Üretim imajında başsız Chrome ile üç rolün tüm ana ekranları (grafikler, dış adresli ürün görselleri, barkod kamerası dahil) açıldı; konsolda CSP ihlali görülmedi.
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
  - Önyüz sayfası da `Content-Security-Policy` taşır (A05): `script-src 'self'` satır içi ve dış kaynaklı betikleri, `connect-src 'self'` başka adreslere istek atılmasını engeller. Bir XSS açığı olsa bile enjekte edilen betik çalışmaz, token başka bir sunucuya `fetch` ile gönderilemez.
- **Kalan risk (kabul edildi):** Token `localStorage`'da kalır; CSP riski hafifletir ama kaldırmaz (ör. uygulamanın kendi betiklerinde bir açık, ya da `img-src https:` üzerinden görsel adresine gömülerek sızdırma). HttpOnly çereze geçiş CSRF korumasıyla birlikte ileride değerlendirilebilir.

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

- `tests/test_security_access.py`: uç nokta envanteri, 401/403 kontrolleri, token doğrulaması, IDOR.
- `tests/test_security_headers.py`: güvenlik başlıkları ve dokümantasyon yollarında CSP istisnası.
- `tests/test_security_config.py`: CORS davranışı ve JWT algoritma kısıtı.
