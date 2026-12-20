<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/src/assets/brand/amberp-yatay-dark.svg">
    <img src="frontend/src/assets/brand/amberp-yatay.svg" alt="Amberp" width="320">
  </picture>
</p>

<p align="center">
  <strong>Küçük ve orta ölçekli e-ticaret işletmeleri için ürün, stok, sipariş ve müşteri yönetimi</strong>
</p>

<p align="center">
  <a href="https://github.com/dincertaskan/erp_project/actions/workflows/ci.yml"><img src="https://github.com/dincertaskan/erp_project/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/dincertaskan/erp_project/actions/workflows/e2e.yml"><img src="https://github.com/dincertaskan/erp_project/actions/workflows/e2e.yml/badge.svg?branch=main" alt="E2E"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/lisans-MIT-blue" alt="Lisans: MIT"></a>
</p>

<p align="center">
  <b>Türkçe</b> · <a href="README.en.md">English</a>
</p>

---

Amberp, web tabanlı bir ERP (kurumsal kaynak planlama) sistemidir. Müşteri mağazadan sipariş verir, depo personeli stoğu ve kargoyu yönetir, yönetici siparişleri onaylar, satın almayı planlar ve raporları izler. Stok azaldığında sistem uyarır, satış geçmişinden haftalık talep tahmini yapar ve sipariş önerir.

Proje, YM 491 Araştırma Projesi kapsamında "Akıllı ERP" adıyla geliştirilmektedir. Demo verisi olarak Olist açık e-ticaret veri seti (yaklaşık 33 bin ürün, 99 bin sipariş) kullanılır.

## Ekran görüntüleri

| Yönetici: Genel Bakış | Müşteri: Mağaza |
|---|---|
| ![Yönetici genel bakış ekranı](docs/images/30-yonetici-dashboard.jpg) | ![Müşteri ürün kataloğu](docs/images/10-musteri-katalog.jpg) |
| **Depo: Kritik Stok** | **Yönetici: Eksik stok çözüldü, onaya hazır** |
| ![Kritik stok listesi](docs/images/23-depo-kritik-stok.jpg) | ![Stok yeterli bildirimi ve Onayla düğmesi](docs/images/53-yonetici-stok-yeterli-bildirimi.jpg) |
| **Yönetici: Satış raporu** | **ERP Asistanı** |
| ![Kategoriye göre satış raporu](docs/images/40-yonetici-raporlar.jpg) | ![ERP asistanı yanıtı](docs/images/43-asistan.jpg) |
| **Depo: Stok girişi** | **Koyu tema** |
| ![Stok giriş penceresi](docs/images/21-depo-stok-giris-cikis.jpg) | ![Koyu temada genel bakış](docs/images/46-koyu-tema.jpg) |

Bütün ekranlar ve adım adım kullanım için [kullanıcı kılavuzuna](docs/kullanici-kilavuzu.md) bakın.

## Neler yapabilir?

**Müşteri**
- Ürünleri arar, kategoriye ve fiyata göre süzer, sepete ekler ve sipariş verir.
- Siparişini izler (kargo firması, takip numarası, tahmini teslim), onaylanmadan önce iptal eder.
- Stokta olmayan ürün için "Stoğa gelince haber ver" talebi bırakır, "Bunu alanlar bunları da aldı" önerilerini görür.

**Depo personeli**
- Stok girişi ve çıkışı yapar; ürünü barkodla ya da kamerayla bulur.
- Kritik ve tükenen ürünleri izler, stok sayımı yapar, satın alma siparişini teslim alır.
- Siparişleri takip numarasıyla kargoya verir; toplama listesi yazdırır.

**Yönetici**
- Ürün, kategori, tedarikçi ve müşteri kayıtlarını yönetir.
- Siparişleri onaylar; stok yetmezse eksik ürüne doğrudan stok girişi yapar.
- Kritik stoktan satın alma taslağı oluşturur, stok önerilerini onaylar.
- Satış, stok ve sipariş raporlarını görür, Excel'e aktarır; kullanıcı rollerini ve işlem geçmişini yönetir.

**Akıllı stok**
- Kategori bazlı haftalık talep tahmini ve stok önerileri
- Satış geçmişinden hesaplanan yeniden sipariş noktası (isteğe bağlı)
- Stok hareketlerinde anomali tespiti
- Uygulama içi bildirimler (kritik stok, geciken satın alma, bekleyen öneri)
- Stok ve rapor sorularını Türkçe yanıtlayan, veri değiştirmeyen ERP asistanı

## Hızlı başlangıç

Gerekenler: [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
git clone https://github.com/dincertaskan/erp_project.git
cd erp_project
cp backend/.env.example backend/.env      # içindeki SECRET_KEY değerini değiştirin
docker compose up -d --build
docker compose exec -e SEED_PASSWORD=Demo1234 backend python -m app.seed --with-orders --with-modules
```

Ardından tarayıcıda http://localhost:5173 adresini açın.

| Adres | Ne var? |
|---|---|
| http://localhost:5173 | Uygulama |
| http://localhost:8000/docs | API belgeleri (Swagger) |
| http://localhost:8000/health | Sağlık kontrolü |

`SECRET_KEY` için en az 32 karakterlik rastgele bir değer üretin: `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Port çakışması, yerel geliştirme, Olist verisinin yüklenmesi ve diğer ayrıntılar [kurulum ve işletim belgesindedir](docs/kurulum-ve-isletim.md).

## Demo hesaplar

| Rol | E-posta | Şifre |
|---|---|---|
| Yönetici | yonetici@example.com | Demo1234 |
| Depo Personeli | depo@example.com | Demo1234 |
| Müşteri | musteri@example.com | Demo1234 |

Şifre, seed komutundaki `SEED_PASSWORD` değeridir. Bu hesaplar yalnızca yerel geliştirme ve demo içindir. `--with-orders` örnek siparişleri, `--with-modules` tedarikçi, satın alma, stok sayımı, öneri, bildirim ve işlem geçmişi verisini ekler; ayrıntılar için [Demo hesaplar](docs/kurulum-ve-isletim.md#demo-hesaplar) bölümüne bakın.

## Teknolojiler

| Katman | Teknoloji |
|---|---|
| Önyüz | React 18, TypeScript, Vite, Ant Design, TanStack Query |
| Arka uç | Python 3.12, FastAPI, SQLAlchemy 2, Alembic |
| Veritabanı | PostgreSQL 16 |
| Test | pytest, Vitest, Playwright |
| Altyapı | Docker Compose, GitHub Actions |

Arka uç katmanlıdır: controller → service → repository → model. Sipariş onayı, stok düşümü ve denetim kaydı tek veritabanı işleminde yapılır. Ayrıntılar [mimari belgesindedir](docs/mimari.md).

## Testler

```bash
docker compose --profile test run --rm backend-test          # arka uç testleri (Docker'da, Python 3.12)
cd frontend && npm ci && npm test                            # önyüz testleri
```

CI her PR'da şunları çalıştırır:

- lint ve tip denetimi
- kod kapsamı eşikleriyle arka uç ve önyüz testleri
- göç denetimi
- bağımlılık güvenlik taraması
- Playwright uçtan uca testleri

Yerel test kurulumu için [Testler ve kod denetimi](docs/kurulum-ve-isletim.md#testler-ve-kod-denetimi) bölümüne bakın.

## Belgeler

| Belge | İçerik |
|---|---|
| [Kullanıcı kılavuzu](docs/kullanici-kilavuzu.md) | Rollere göre ekranlar ve adım adım işlemler |
| [Kurulum ve işletim](docs/kurulum-ve-isletim.md) | Yerel geliştirme, demo verisi, Olist aktarımı, zamanlanmış komutlar, üretim ve yayına alma |
| [API özeti](docs/api.md) | Uç noktalar, roller ve hata kodları |
| [Mimari](docs/mimari.md) | Bileşenler, katmanlar, sipariş onayı akışı, veri modeli |
| [Güvenlik kontrolü](docs/guvenlik-kontrolu.md) | OWASP Top 10 incelemesi |
| [Deneyler](experiments/README.md) | Ölçüm deneyleri ve [sonuçları](experiments/results/README.md) |
| [Uçtan uca testler](e2e/README.md) | Playwright senaryoları |
| [Değişiklik günlüğü](CHANGELOG.md) | Sürüm notları |
| `docs/teslim/` | Final raporu, sunum taslağı, demo videosu senaryosu |

## Proje yapısı

```
backend/        FastAPI uygulaması (controllers, services, repositories, models, schemas)
  migrations/   Alembic göçleri
  tests/        pytest testleri
frontend/       React + TypeScript önyüzü
e2e/            Playwright uçtan uca testleri
docs/           Kullanıcı kılavuzu, mimari, API ve teslim belgeleri
experiments/    Ölçüm deneyleri ve sonuçları
scripts/        Demo hazırlama/sıfırlama ve ekran görüntüsü betikleri
```

## Lisans

Kaynak kod [MIT lisansı](LICENSE) ile lisanslanmıştır.

Demo ve ölçümlerde kullanılan Olist Brazilian E-Commerce Public Dataset (Kaggle) CC BY-NC-SA 4.0 lisanslıdır; bu nedenle veri seti depoya eklenmez. Müşteri adları ve e-postaları aktarım sırasında anonimleştirilir. Kullanılan paketlerin lisansları için [docs/lisanslar.md](docs/lisanslar.md) dosyasına bakın.
