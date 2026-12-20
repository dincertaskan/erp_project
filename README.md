# Amberp

Küçük ve orta ölçekli e-ticaret işletmeleri için ürün, stok, sipariş ve müşteri yönetimi sunan web tabanlı ERP sistemi. YM 491 Araştırma Projesi kapsamında geliştirilmektedir.

| Katman | Teknoloji |
|---|---|
| Önyüz | React, TypeScript, Vite, Ant Design |
| Arka uç | Python 3.12, FastAPI, SQLAlchemy, Alembic |
| Veritabanı | PostgreSQL 16 |
| Altyapı | Docker Compose, GitHub Actions |

## Özellikler

- **Müşteri:** kayıt olma, ürün kataloğunda arama ve filtreleme, sepet, sipariş verme, siparişleri izleme (kargo firması, takip numarası, tahmini teslim aralığı), onay beklerken iptal etme, stokta olmayan ürün için "Stoğa gelince haber ver" talebi, ürün sayfasında "Bunu alanlar bunları da aldı" önerileri.
- **Depo Personeli:** stok girişi ve çıkışı (kamera ile barkod okuma dahil), stok hareketleri, kritik stok listesi, stok sayımı, satın alma siparişini teslim alma, siparişleri takip numarasıyla kargoya verme, yazdırılabilir toplama listesi ve toplu kargo.
- **Yönetici:** dashboard, ürün ve kategori yönetimi, tedarikçiler ve satın alma siparişleri (kritik stoktan satın alma taslağı), sipariş onayı ve durum takibi, müşteri adına sipariş, müşteri yönetimi ve davet kodu, satış/stok/sipariş raporları ve Excel'e aktarma, kullanıcı rolü atama, işlem geçmişi (denetim günlüğü).
- **Akıllı stok:** kategori bazlı haftalık talep tahmini, stok önerileri ekranı, dinamik yeniden sipariş noktası (varsayılan kapalı), stok hareketi anomali tespiti, uygulama içi bildirim merkezi (kritik stok, geciken satın alma, onay bekleyen öneri) ve personel için stok ve raporlarla ilgili Türkçe soruları yanıtlayan, veri değiştirmeyen ERP asistanı.

## Gereksinimler

- Docker Desktop (Docker Compose ile)
- Yerel geliştirme için: Python 3.12, Node.js 22 veya üstü

## Hızlı başlangıç (Docker Compose)

```bash
cp backend/.env.example backend/.env    # SECRET_KEY değerini değiştirin
docker compose up -d --build            # backend açılırken veritabanı göçlerini uygular (RUN_MIGRATIONS=1)
docker compose exec -e SEED_PASSWORD=Demo1234 backend python -m app.seed --with-orders --with-modules
```

`--with-orders` son 60 güne yayılmış örnek siparişleri ekler. `--with-modules` tedarikçi, satın alma siparişi, stok sayımı, stok önerisi, bildirim ve işlem geçmişi verisini ekler (bkz. "Demo hesaplar"). Bu seçenekler olmadan yalnızca hesaplar, kategoriler ve ürünler oluşur; dashboard, raporlar ve bu ekranlar boş açılır.

`backend/.env.example` içindeki `SECRET_KEY` yalnızca örnektir; en az 32 karakterlik rastgele bir değerle değiştirin. Üretmek için:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

- Uygulama: http://localhost:5173
- API: http://localhost:8000 (Swagger: http://localhost:8000/docs)
- Sağlık kontrolü: http://localhost:8000/health

`package.json` ya da `requirements.txt` değiştiğinde (ör. `git pull` sonrası) imajları yeniden derleyin: `docker compose up -d --build`. Konteynerdeki bağımlılıklar imajın içindedir; yalnızca `frontend/src` klasörü canlı bağlanır.

Bilgisayarınızda 5432, 8000 veya 5173 portu doluysa kök dizindeki `.env.example` dosyasını `.env` olarak kopyalayıp `POSTGRES_PORT`, `BACKEND_PORT` ve `FRONTEND_PORT` değerlerini değiştirin. Veritabanı portunu değiştirirseniz `backend/.env` içindeki adresleri de güncelleyin.

## Yerel geliştirme (arka uç)

Veritabanını Docker ile açıp arka ucu yerelde çalıştırmak için:

```bash
docker compose up -d db
cd backend
cp .env.example .env            # henüz yoksa; SECRET_KEY değerini değiştirin
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; PowerShell: .venv\Scripts\Activate.ps1; Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
SEED_PASSWORD=Demo1234 python -m app.seed     # PowerShell: $env:SEED_PASSWORD="Demo1234"; python -m app.seed
uvicorn app.main:app --reload
```

## Yerel geliştirme (önyüz)

```bash
cd frontend
npm ci
npm run dev          # http://localhost:5173
```

Geliştirme sunucusu `/api` ile başlayan istekleri arka uca iletir (varsayılan `http://localhost:8000`). Arka uç başka bir portta çalışıyorsa `frontend/.env.example` dosyasını `frontend/.env.local` olarak kopyalayıp `VITE_API_PROXY_TARGET` değerini değiştirin.

## Veritabanı göçleri

Şema değişiklikleri Alembic ile yönetilir. Modelleri değiştirdikten sonra:

```bash
cd backend
alembic revision --autogenerate -m "kısa açıklama"   # üretilen dosyayı gözden geçirin
alembic upgrade head
```

Sorgu indeksleri ayrı bir göçtedir (`0002`). İndekssiz ölçüm için `alembic downgrade 0001` kullanmayın: bu komut `0002` ile birlikte sonraki bütün göçleri de geri alır ve şemayı ilk hâline döndürür. Deney 2 aracı indeksleri ayrı ölçüm veritabanında doğrudan kaldırıp geri ekler (`experiments/README.md`, Deney 2).

## Demo hesaplar

Seed betiği her rol için bir hesap oluşturur. Şifre seed çalıştırılırken `SEED_PASSWORD` ile verilir; yukarıdaki komutlarda `Demo1234` kullanılmıştır.

`--with-orders` son 60 güne yayılmış örnek siparişleri de ekler (onaylı olanların stoğu stok defterinden düşülür). `--with-modules` önce Olist ürünlerinin kritik stok eşiğini satış adedine göre ayarlar (toplam satılan adet / 5, aşağı yuvarlanır; az satan ürünlerde 0); böylece yalnızca gerçekten satışı olan ürünler kritik stoğa ve öneri listesine girer (Olist demosunda yaklaşık %1,5). Ardından son 6 haftaya yayılmış modül verisini uygulamanın servisleriyle oluşturur (`backend/app/seed_modules.py`): 8 tedarikçi (2'si pasif); demo ürünlerine ve Olist verisi varsa kategori başına birkaç Olist ürününe (önce kritik stoktakiler, en fazla 400) varsayılan tedarikçi; her durumda satın alma siparişi (taslak, sipariş verildi, kısmen teslim alındı, teslim alındı, iptal; teslim alımlar "Satın alma siparişi" stok hareketi yazar, ikisi gecikmiş); biri tamamlanmış (fazla ve eksik farklı), biri açık iki stok sayımı; öneri üretimi (biri onaylanıp taslak siparişe dönüşür, kalanlar bekler); kritik stok, geciken satın alma ve öneri bildirimleri; fiyat değişikliği, geçici rol değişikliği ve hatalı giriş denemesi gibi denetim kayıtları. Kayıtların zamanı son 6 haftaya çekilir; komut tekrar çalıştırılabilir, var olanlar atlanır. `--cleanup-pilot` Deney 1 pilotundan kalan ürünleri, bu ürünleri içeren siparişleri ve pilot kategorisini siler. `--deactivate-pilot` ise hiçbir kaydı silmeden bu ürünleri ve pilot kategorisini pasife alır; müşteri mağazasında görünmezler, siparişler ve stok hareketleri olduğu gibi kalır.

| Rol | E-posta | Şifre |
|---|---|---|
| Yönetici | yonetici@example.com | Demo1234 |
| Depo Personeli | depo@example.com | Demo1234 |
| Müşteri | musteri@example.com | Demo1234 |

Bu hesaplar yalnızca yerel geliştirme ve demo içindir.

## Canlı demo

Sunum sırasında demo verisi değişir (yeni sipariş, stok hareketi vb.). İki komut veritabanını birkaç saniyede sunum öncesindeki hâline döndürür; internet gerekmez, yalnızca çalışan `db` konteyneri ve yerel imajlar kullanılır.

**Sunumdan önce (bir kez):** demo verisini hazırlayın (seed, Olist aktarımı, tahminler vb.) ve dökümünü alın. Döküm `demo/demo.dump` dosyasına yazılır; bu klasör git dışındadır. Göçler değiştiyse dökümü yeniden alın. `--seed` verilirse dökümden önce kaynak veritabanına `python -m app.seed --with-modules` çalıştırılır (şifre `SEED_PASSWORD` ile; var olan kayıtlar atlanır). Örnek sipariş adımı atlanır, çünkü var olan bir demo veritabanında stoklar değişmiş olabilir; yalnızca tedarikçi, satın alma, sayım, öneri, bildirim ve işlem geçmişi verisi eklenir. Boş veritabanından kurulum (`demo-sifirla`) örnek siparişleri yine ekler. `--seed` olmadan kaynak yalnızca okunur.

```bash
SEED_PASSWORD=Demo1234 scripts/demo-hazirla.sh --seed erp   # PowerShell: $env:SEED_PASSWORD="Demo1234"; .\scripts\demo-hazirla.ps1 --seed erp
scripts/demo-hazirla.sh erp                                 # yalnızca döküm
```

**Sunum sırasında (gerektiğinde):** veritabanını dökümdeki hâline döndürün.

```bash
scripts/demo-sifirla.sh --yes erp    # PowerShell: .\scripts\demo-sifirla.ps1 --yes erp
```

Kaynak ve hedef veritabanı adı her iki komutta da zorunludur (varsayılan yoktur); ad verilmezse komut kullanım bilgisini yazar ve 2 koduyla çıkar.

Komut arka ucu durdurur, hedef veritabanına açık bağlantıları kapatır, veritabanını silip yeniden oluşturur, dökümü `pg_restore` ile yükler, göçleri (`alembic upgrade head`) uygular ve arka ucu yeniden başlatıp sağlıklı olmasını bekler. Göçler geri yüklemeden sonra her durumda çalışır; döküm daha eski bir şemayla alınmış olsa ve arka uç açılışta göç çalıştırmasa da (`RUN_MIGRATIONS`, üretim) şema günceldir. Döküm yoksa veritabanını boş açar, göçleri ve `python -m app.seed --with-orders --with-modules` komutunu çalıştırır; bu durumda demo hesap şifresi `SEED_PASSWORD` ile verilir (ör. `SEED_PASSWORD=... scripts/demo-sifirla.sh --yes erp`). Göçlerle aynı konteynerde, geri yükleme ya da seed'den sonra eski "Öneri Üret" hatasının bıraktığı bekleyen önerileri ve öneri bildirimlerini `python -m app.recommendations cleanup --apply` ile temizler; böylece hatalı sürümle alınmış bir döküm de temiz açılır. Arka uç imajında bu komut yoksa (öneri düzeltmesinden önceki sürüm) kısa bir not yazar ve devam eder.

- Süre: ~33 bin ürün ve ~99 bin siparişlik Olist verisiyle (12 MB döküm) döküm alma ~2–4 sn; geri yükleme, göçler ve öneri temizliği birlikte ~7–9 sn (arka uç yeniden başlatması hariç; ölçüm 0010'dan 0019'a dokuz göç uygulanan bir dökümle); dökümsüz seed yolu ~7–8 sn ve temizlik süresi. Eski hatayla alınmış ~33 bin ürünlük dökümde öneri temizliği (~131 bin kayıt silinir) ~10 sn sürer.
- Hata durumu: arka uç durdurulduktan sonra bir adım başarısız olursa (bozuk döküm, göç hatası, Ctrl+C) arka uç yine de yeniden başlatılır, `db` konteynerindeki geçici döküm silinir ve komut sıfırdan farklı bir kodla çıkar; ekrana veritabanının yarım kalmış olabileceği ve komutun yeniden nasıl çalıştırılacağı yazılır. Arka uç 60 sn içinde sağlıklı duruma geçmezse komut "Tamamlandı" yazmaz, `docker compose logs` önerir ve 4 koduyla çıkar.
- Üretim compose'u: komutlar `docker compose`'un `COMPOSE_FILE` değişkenine uyar; ör. `COMPOSE_FILE=docker-compose.prod.yml scripts/demo-sifirla.sh --yes erp` (PowerShell: `$env:COMPOSE_FILE = 'docker-compose.prod.yml'; .\scripts\demo-sifirla.ps1 --yes erp`). Göç, seed ve temizlik `docker compose run --rm --no-deps backend` ile çalışır; üretim tanımında `DATABASE_URL` ve `SECRET_KEY` backend servisinde tanımlı olduğundan aynı komut çalışır, ancak üretim yığını için gereken `POSTGRES_PASSWORD` ve `SECRET_KEY` (kökteki `.env` ya da ortam) bu sırada da tanımlı olmalıdır. Tek seferlik `migrate` servisi çalıştırılmaz; göçleri betik kendisi uygular.
- Güvenlik: `--yes` verilmezse komut yalnızca ne yapacağını yazar ve çıkar. `erp_deney*`, `erp_w*`, `erp_x*`, `erp_demo` ve `*_test` adlı deney, ölçüm ve test veritabanları her durumda reddedilir; veritabanı adı yalnızca küçük harf, rakam ve alt çizgi içerebilir.

## Olist verisi

Gerçekçi hacimde demo ve ölçüm için Olist açık veri seti aktarılabilir.

1. Kaggle'daki "Brazilian E-Commerce Public Dataset by Olist" veri setini indirin ve CSV dosyalarını `backend/data/olist/` klasörüne çıkarın (klasör git dışındadır). `experiments/requirements.txt` kuruluysa `python -c "import kagglehub; print(kagglehub.dataset_download('olistbr/brazilian-ecommerce'))"` komutu veri setini indirip klasörünü yazdırır; CSV'leri oradan kopyalayın.
2. Aktarımı çalıştırın:

```bash
docker compose exec backend python -m app.olist --data-dir data/olist            # tamamı (~100 bin sipariş)
docker compose exec backend python -m app.olist --data-dir data/olist --sample 1000  # küçük örnek
docker compose exec backend python -m app.olist --data-dir data/olist --reset    # silip yeniden yükle
```

Aktarım uygulamanın sipariş ve stok mantığını atlayıp verileri toplu yazar; Olist siparişleri için stok hareketi üretilmez. Olist'te olmayan alanlar sentetiktir: ürün adı (kategori + kısa kod), satış fiyatı (satırların medyanı), maliyet (satış fiyatının %60'ı), stok ve kritik eşik (sabit tohumlu rastgele), müşteri adı ve e-postası (anonim). Sipariş tutarı kargo ücretini içermez. Olist siparişleri panelde salt okunurdur.

## Haftalık tahminler

Kategori bazlı haftalık talep tahminleri (`forecasts` tablosu) komutla üretilir; uygulama içinde zamanlayıcı yoktur, çünkü arka uç birden fazla worker ile çalıştığında her worker işi ayrı ayrı tetiklerdi. Komut tekrar çalıştırılabilir, aynı hafta için var olan tahminlerin üzerine yazar. Yönetici aynı işi `POST /forecasts/run` ile de tetikleyebilir.

```bash
docker compose exec backend python -m app.forecasts                        # bu hafta ve sonraki 3 hafta
docker compose exec backend python -m app.forecasts --as-of 2018-08-20     # tarihleri kaydırılmamış Olist verisi için
```

Üretimde sunucunun zamanlayıcısına haftalık bir kayıt eklenir, ör. crontab: `0 3 * * 1 cd /srv/erp && docker compose -f docker-compose.prod.yml exec -T backend python -m app.forecasts`.

## Dinamik yeniden sipariş noktası

Kritik eşik, ürün kartında elle girilen değer yerine satış geçmişinden de hesaplanabilir (PBI-47). Komut her aktif ürün için tedarik süresi boyunca beklenen talebin üst kantilini `products.reorder_point` sütununa yazar:

```bash
docker compose exec backend python -m app.reorder_points                     # REORDER_* ayarlarıyla
docker compose exec backend python -m app.reorder_points --lead-time 10 --service-level 0.9 --history-days 365
```

Eşik yalnızca `DYNAMIC_REORDER_POINT=true` iken kullanılır (varsayılan `false`; kapalıyken davranış değişmez). Eşiği hesaplanmamış ürünlerde (ilk satışından bu yana tedarik süresinin iki katından az gün geçmiş ya da hiç satılmamış) ürün kartındaki kritik eşik geçerlidir. Satış verisi değiştikçe komut yeniden çalıştırılmalıdır (ör. her gece). Ayarlar ve varsayılanları `backend/.env.example` dosyasındadır.

## Bildirimler

Kritik stok bildirimleri stok hareketiyle birlikte kendiliğinden oluşur. Beklenen teslim tarihi geçen satın alma siparişlerinin bildirimleri için komut zamanlanmış olarak (cron, ör. her sabah) çalıştırılmalıdır (PBI-51):

```bash
docker compose exec backend python -m app.notifications
```

## Stok önerisi temizliği

Düzeltilmeden önceki "Öneri Üret" her basışta her aktif ürüne bekleyen öneri ve her öneri için yöneticilere ayrı bildirim yazıyordu. Bu sürümden önce öneri üretilmiş veritabanlarında kalan kayıtlar komutla temizlenir. Komut varsayılan olarak yalnızca neyin silineceğini sayar; `--apply` ile tek işlemde siler ve denetim günlüğüne `recommendations_cleaned` olarak yazar:

```bash
docker compose exec backend python -m app.recommendations cleanup            # deneme: sayıları gösterir
docker compose exec backend python -m app.recommendations cleanup --apply    # siler
docker compose exec backend python -m app.recommendations cleanup --apply --before 2026-12-01   # yalnızca eski kayıtlar
```

Silinenler: ürünü bugünkü kurala uymayan (pasif ya da stoğu kritik eşiğin altında olmayan) bekleyen öneriler — **ne zaman oluşturulduklarına bakılmaz**; eski koddan kalanlar kadar, dün üretilip bugün stoğu yükselen ürünün bekleyen önerisi de silinir —, aynı ürünün en yenisi dışındaki bekleyen önerileri ve eski öneri başına bildirimlerden okunmamış olup önerisi artık olmayanlar. Karar verilmiş öneriler, satın alma siparişleri, denetim kayıtları ve yeni özet bildirimler silinmez. Ayrıntılar `docs/api.md` "Stok önerileri" bölümündedir. Yalnızca eski kayıtları temizlemek için `--before YYYY-MM-DD` verin: o zaman yalnızca `created_at`'i bu tarihten (İstanbul saatiyle günün başı) önce olan öneri ve bildirimler sayılır ve silinir. Komut tekrar çalıştırılabilir.

## Birlikte alınan ürünler

Müşteri ürün sayfasındaki "Bunu alanlar bunları da aldı" bölümü (PBI-55), iptal edilmemiş siparişlerden (uygulama ve Olist) çıkarılan birliktelik kurallarını kullanır. Kurallar `product_associations` ve `category_associations` tablolarına komutla yazılır; komut eski kuralları silip yenilerini tek işlemde ekler, tekrar çalıştırılabilir:

```bash
docker compose exec backend python -m app.associations                       # varsayılan eşikler
docker compose exec backend python -m app.associations --min-pair-count 3 --min-category-pair-count 5 --min-lift 1.0
```

Her sipariş bir sepettir. A → B kuralı için support = birlikte sipariş / tüm siparişler, confidence = birlikte sipariş / A'lı siparişler, lift = confidence / (B'li siparişler / tüm siparişler). Varsayılan eşikler:

| Eşik | Varsayılan | Neden |
|---|---|---|
| `--min-pair-count` | 2 | Ürün çifti en az 2 siparişte birlikte geçmeli; tek siparişteki rastlantı kural sayılmaz |
| `--min-category-pair-count` | 3 | Farklı kategoriler en az 3 siparişte birlikte geçmeli |
| `--min-lift` | 1,0 | Yalnızca tesadüften sık birlikte alınanlar (lift > 1) |

Olist verisinde siparişlerin yalnızca %3,3'ü birden çok ürün içerir; varsayılan eşiklerle 412 ürün kuralı (206 çift) çıkar ve ürünlerin %0,95'i (312 / 32.959) en az bir kurala sahiptir; kategori kuralı 4 tanedir (ölçüm: `experiments/README.md`, Birliktelik analizi). Bu yüzden öneri listesi şu sırayla doldurulur: ürün kuralları (confidence, sonra lift) → ürünün kategorisiyle birlikte alınan kategorilerin (lift sırasıyla) en çok siparişe giren ürünleri → aynı kategoriden ürünler (ürün sayfasındaki eski liste). Yalnızca aktif kategorideki aktif ve stokta ürünler önerilir, ürünün kendisi hiç önerilmez. Komut sipariş verisi değiştikçe (Olist aktarımından sonra ve ör. her gece) yeniden çalıştırılmalıdır; kural tabloları boşsa sayfa aynı kategori önerilerine düşer.

## Testler ve kod denetimi

Testler `TEST_DATABASE_URL` ile gösterilen ayrı bir veritabanında çalışır. Docker Compose, `erp_test` veritabanını yalnızca veritabanı birimi (`pgdata`) ilk oluşturulurken otomatik oluşturur. Birim bu özellik eklenmeden önce oluşturulduysa veritabanını bir kez elle oluşturun:

```bash
docker compose exec db createdb -U erp erp_test
```

Arka uç testlerini çalıştırmanın önerilen yolu Docker'dır; testler CI ile aynı Python 3.12 sürümünde, `db` servisindeki `erp_test` veritabanına karşı çalışır. Kod ve testler konteynere canlı bağlanır; yalnızca `requirements*.txt` değişince `--build` ekleyin.

```bash
docker compose --profile test run --rm backend-test                       # tüm testler
docker compose --profile test run --rm backend-test pytest --cov=app      # kapsam raporuyla
docker compose --profile test run --rm --build backend-test               # bağımlılıklar değiştiyse
```

`backend/tests/test_scenarios.py` API düzeyinde senaryo testleridir: bir kullanıcının işini baştan sona HTTP çağrılarıyla yürütür, tarayıcı kullanmaz.

Yerel sanal ortamda ve önyüzde (Windows'ta `TEST_DATABASE_URL` içinde `localhost` yerine `127.0.0.1` yazın; `localhost` önce IPv6'ya çözülüp bağlantıları geciktirdiği için eşzamanlılık testleri zaman aşımına düşebilir):

```bash
cd backend
ruff check . && ruff format --check .
pytest

cd frontend
npm run lint && npm run format:check
npm run typecheck
npm test
```

Kod kapsamı raporu:

```bash
cd backend
pytest --cov=app

cd frontend
npm run test:coverage
```

CI'da arka uç kapsamı `--cov-fail-under`, önyüz kapsamı `vite.config.ts` içindeki `coverage.thresholds` ile denetlenir; kapsam bu eşiklerin altına düşerse CI başarısız olur. CI ayrıca göçlerin modellerle uyumunu (`alembic check`) ve bağımlılıklardaki bilinen açıkları (`pip-audit`, `npm audit`) denetler.

## Üretim kurulumu

`docker-compose.prod.yml` önyüzü derleyip nginx ile sunar. nginx `/api/` isteklerini önekini kaldırarak arka uca iletir; veritabanı ve arka uç dışarıya port açmaz, servisler hata durumunda yeniden başlar.

```bash
# Kök dizindeki .env dosyasına (ya da ortama) yazın:
#   POSTGRES_PASSWORD=<güçlü bir şifre>
#   SECRET_KEY=<en az 32 karakter, yukarıdaki komutla üretin>
#   HTTP_PORT=80                     (isteğe bağlı)
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec -e SEED_PASSWORD=... backend python -m app.seed   # isteğe bağlı demo verisi
```

Üretimde göçler arka uç açılırken değil, ayrı bir adımda uygulanır: tek seferlik `migrate` servisi (aynı arka uç imajı) `alembic upgrade head` çalıştırıp çıkar, arka uç ancak bu adım başarıyla bitince başlar. Böylece birden fazla arka uç kopyası ya da worker göçleri aynı anda uygulamaya çalışmaz. Göç başarısız olursa arka uç açılmaz; hata `docker compose -f docker-compose.prod.yml logs migrate` ile görülür, düzeltmeden sonra `docker compose -f docker-compose.prod.yml run --rm migrate` ile adım yeniden çalıştırılabilir. Geliştirme compose'u ise kolaylık için `RUN_MIGRATIONS=1` ile göçleri arka uç açılışında uygular; bu değişken üretimde tanımlı değildir.

- Uygulama: http://sunucu-adresi (`HTTP_PORT`, varsayılan 80)
- `POSTGRES_PASSWORD` ve `SECRET_KEY` tanımlı değilse compose başlamaz.
- HTTPS için önüne TLS sonlandıran bir ters vekil (ör. sunucudaki nginx ya da Caddy) koyun.
- Geliştirme kurulumu (`docker-compose.yml`) değişmeden kullanılabilir; iki dosya aynı dizinde farklı proje adlarıyla da çalışabilir (`-p`).

## Yayına alma (Supabase, Render, Vercel)

Ücretsiz planlarla yayın: veritabanı Supabase (PostgreSQL), arka uç Render web servisi, önyüz Vercel. Şifre, anahtar ve bağlantı adresleri depoya yazılmaz; hepsi ilgili servisin panelinde ortam değişkeni olarak girilir.

1. **Supabase:** Proje açın ve demo verisini yükleyin (yüklenmiş bir veritabanı varsa bu adımı atlayın). Bağlantı adresini **Connect → Session pooler** bölümünden alın; adresin sonuna `?sslmode=require` ekleyin.
2. **Render:** **New → Blueprint** ile bu depoyu seçin; kökteki `render.yaml` arka ucu (`backend/` klasörü, Python, ücretsiz plan) tanımlar. Servis açılırken önce `alembic upgrade head`, sonra `uvicorn` çalışır; sağlık kontrolü `/health` ucudur. Panelde girilecek değişkenler:
   - `DATABASE_URL`: Supabase Session pooler adresi (`sslmode=require` ile)
   - `CORS_ORIGINS`: önyüzün Vercel adresi (ör. `https://amberp.vercel.app`; birden fazlaysa virgülle)
   - `SECRET_KEY`: Render rastgele üretir; elle girmeye gerek yoktur
3. **Vercel:** **Add New → Project** ile depoyu seçin. Ayarlar:
   - Root Directory: `frontend`
   - Framework: Vite; derleme komutu `npm run build`, çıktı klasörü `dist` (`frontend/vercel.json`)
   - Ortam değişkeni `VITE_API_URL`: Render servisinin adresi (ör. `https://amberp-api.onrender.com`, sonunda `/api` olmadan)

   `vercel.json` bütün yolları `index.html`'e yönlendirir; sayfa yenilenince 404 alınmaz.
4. Vercel adresi belli olunca Render'daki `CORS_ORIGINS` değerini güncelleyip servisi yeniden başlatın.

Notlar:
- Yayında seed ve Olist aktarımı kendiliğinden çalışmaz; veri yalnızca Supabase'deki veritabanından gelir.
- Kayıt sayfası (`/register`) açıktır; isteyen herkes müşteri hesabı açabilir.
- Render'ın ücretsiz servisi 15 dakika istek gelmezse uykuya geçer; ilk istek servisi uyandırırken 30–60 saniye sürebilir.
- Supabase'in ücretsiz projesi bir hafta kullanılmazsa duraklatılır; panelden yeniden başlatılır.
- `frontend/nginx-security-headers.conf` içindeki güvenlik başlıkları (CSP dahil) yalnızca Docker'daki nginx kurulumunda uygulanır; Vercel'de uygulanmaz.

## Dokümantasyon

- [API özeti](docs/api.md): uç noktalar, roller ve hata kodları
- [Kullanıcı kılavuzu](docs/kullanici-kilavuzu.md): rollere göre ekranlar ve adım adım işlemler
- [Mimari](docs/mimari.md): bileşenler, arka uç katmanları, sipariş onayı akışı ve veri modeli
- [Güvenlik kontrolü](docs/guvenlik-kontrolu.md): OWASP Top 10 incelemesi ve sonuçları
- [Üçüncü taraf lisansları](docs/lisanslar.md)
- [Deneyler](experiments/README.md) ve [deney sonuçları](experiments/results/README.md)
- [Uçtan uca testler](e2e/README.md): Playwright senaryoları ve yerelde çalıştırma
- Teslim belgeleri (`docs/teslim/`): final raporu, sunum taslağı ve demo videosu senaryosu

## Proje yapısı

```
backend/          FastAPI uygulaması (controllers, services, repositories, models, schemas)
backend/migrations/  Alembic göçleri
backend/tests/    pytest testleri
frontend/         React + TypeScript önyüzü (Ant Design, TanStack Query)
docker/           Docker Compose yardımcı dosyaları
docs/             Proje dokümantasyonu
docs/teslim/      Final raporu, sunum taslağı ve demo videosu senaryosu
e2e/              Playwright uçtan uca testleri (çalıştırma: e2e/README.md)
experiments/      Ölçüm deneyleri ve sonuçları
scripts/          Demo hazırlama ve sıfırlama betikleri, ekran görüntüsü betiği
```

## Lisans

Projenin kaynak kodu [MIT lisansı](LICENSE) ile lisanslanmıştır.

Demo ve ölçümlerde Olist Brazilian E-Commerce Public Dataset kullanılır (kaynak: Kaggle, Olist). Veri seti CC BY-NC-SA 4.0 lisanslıdır: ticari olmayan kullanım şartı taşır ve türetilmiş verinin aynı lisansla paylaşılmasını ister. Bu nedenle veri seti depoya eklenmez; `backend/data/olist/` klasörü git dışındadır. Müşteri adları ve e-postaları aktarım sırasında anonimleştirilir; gerçek kişisel veri kullanılmaz.

Kullanılan paketlerin ve dış kaynakların lisansları için [docs/lisanslar.md](docs/lisanslar.md) dosyasına bakın.
