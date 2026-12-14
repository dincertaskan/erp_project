# Uçtan uca testler (Playwright)

Gerçek tarayıcıda (Chromium) sipariş, satın alma ve stok sayımı akışlarını sınar.

### Sipariş akışı (`order-flow.spec.ts`, PBI-20)

1. Yeni müşteri kayıt olur, giriş yapar, katalogda ürünü bulup sepete ekler ve siparişi tamamlar ("Siparişiniz alındı", durum "Onay Bekliyor").
2. Yönetici stoktan fazla adetli siparişi onaylamaya çalışır ("Stok yetersiz, sipariş onaylanamadı"); depo personeli stok girişi yapar; yönetici siparişi onaylar ("Hazırlanıyor").
3. Depo personeli siparişi takip numarası ve kargo firmasıyla kargoya verir; müşteri sipariş detayında "Kargolandı" durumunu, takip numarasını ve tahmini teslim aralığını görür.

Senaryolar sırayla çalışır ve aynı sipariş üzerinden ilerler.

### Satın alma (`purchase-order-flow.spec.ts`, PBI-48)

4. Yönetici arayüzden tedarikçi ekler, ürün formunda ürüne varsayılan tedarikçi ve tedarik süresi atar, satın alma taslağı açar ve gönderir (beklenen teslim = bugün + tedarik süresi). Depo personeli siparişi "Teslim Al" ile tamamen teslim alır ("Teslim Alındı"); ürünün stoğu sipariş miktarı kadar artar ve hareket geçmişinde sipariş koduyla "Satın Alma Girişi" görünür. Test sonunda tedarikçi API ile pasife alınır.

### Stok sayımı (`stock-count-flow.spec.ts`, PBI-58)

5. Depo personeli yeni sayım açar, biri fazla biri eksik sayılan iki ürün girer (fark +3 / −3), sayımı onaylayarak tamamlar. Sayım "Tamamlandı" olur ve farkları gösterir; ürünlerin stoğu sayılan miktara eşitlenir (hazırlanan siparişleri yok) ve hareketlerde "Sayım Fazlası" / "Sayım Eksiği" görünür.

Her çalıştırma kendi müşterisini, ürünlerini, tedarikçisini ve siparişlerini benzersiz adlarla oluşturur; mevcut verilere dayanmaz. Senaryonun konusu olmayan ön koşullar (ör. ürün ekleme) API ile hazırlanır. Demo hesapları (`yonetici@example.com`, `depo@example.com`) seed ile oluşturulmuş olmalıdır.

Bu klasörün bağımlılıkları önyüzden ayrıdır.

## Kurulum

```bash
cd e2e
npm ci
npx playwright install chromium
```

## Çalıştırma

Uygulama ayakta ve seed edilmiş olmalıdır. Varsayılan adres `http://localhost:5173`'tür:

```bash
npm test
```

| Değişken            | Varsayılan               | Açıklama                                            |
| ------------------- | ------------------------ | --------------------------------------------------- |
| `E2E_BASE_URL`      | `http://localhost:5173`  | Önyüz adresi                                        |
| `E2E_API_URL`       | `${E2E_BASE_URL}/api`    | Test verisi hazırlayan API çağrılarının adresi      |
| `E2E_DEMO_PASSWORD` | `Demo1234`               | Seed'deki demo hesaplarının şifresi (`SEED_PASSWORD`) |

Örnek: `E2E_BASE_URL=http://localhost:5174 npm test`

Hata durumunda ekran görüntüsü, video ve iz (trace) `test-results/` klasörüne, HTML rapor `playwright-report/` klasörüne yazılır (`npm run report` ile açılır). İz dosyası `npx playwright show-trace <trace.zip>` ile incelenir.

## Ayrı bir yığında çalıştırma (önerilen)

Testler her çalıştırmada yeni kullanıcı ve ürün ekler. Ortak demo veritabanını kirletmemek için ayrı bir compose projesi farklı portlarla açılabilir. Kök dizindeki `.env` içinde portlar değiştirilir (ör. `POSTGRES_PORT=55432`, `BACKEND_PORT=18001`, `FRONTEND_PORT=15173`), ardından:

```bash
docker compose -p erpe2e up -d --build --wait
docker compose -p erpe2e exec -e SEED_PASSWORD=Demo1234 backend python -m app.seed
cd e2e && E2E_BASE_URL=http://localhost:15173 npm test
```

İş bitince `docker compose -p erpe2e down -v` ile yığın ve verisi silinir.

Compose ağının alt ağı sabittir (`172.30.57.0/24`; üretim compose'u `172.30.58.0/24` kullanır); asıl yığın da ayaktaysa ikinci proje "Pool overlaps" hatasıyla açılmaz. Bu durumda takip edilmeyen bir ek dosyayla (ör. `compose.e2e.yml`) alt ağ, önyüz adresi ve `FORWARDED_ALLOW_IPS` birlikte değiştirilir ve her `docker compose` komutuna `-f docker-compose.yml -f compose.e2e.yml` eklenir:

```yaml
services:
  backend:
    environment:
      FORWARDED_ALLOW_IPS: "172.30.59.10"
  frontend:
    networks:
      default:
        ipv4_address: 172.30.59.10
networks:
  default:
    ipam:
      config: !override
        - subnet: 172.30.59.0/24
```

Kayıt ucu aynı IP'den 10 dakikada 5 kayda izin verir; her çalıştırma bir kayıt yaptığı için art arda çok sayıda çalıştırmada `backend/.env` içinde `REGISTER_RATE_LIMIT` artırılmalıdır (CI'da 1000 yapılır).

## CI

`.github/workflows/e2e.yml` dev'e açılan PR'larda ve dev'e push'ta yığını docker compose ile kurar, seed eder ve testleri çalıştırır. Hata olursa HTML rapor (`playwright-report`) ile ekran görüntüleri ve izler (`playwright-test-results`) çalıştırmaya artefakt olarak eklenir.
