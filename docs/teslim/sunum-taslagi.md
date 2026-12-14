# Final sunumu taslağı ve canlı demo yedek planı

Final sunumu ve canlı demo 22–23 Aralık 2026'dadır (Talimat YM491-INST-001, adım 35). Talimat ve öneri formunda sunum süresi belirtilmemiştir. Bu taslak, canlı demo dahil yaklaşık 14 dakikalık bir sunum varsayar; soru-cevap süreye dahil değildir. Süre bölüm tarafından bildirilirse demo ve deney slaytları kısaltılır ya da uzatılır.

Slaytlardaki her sayının yanında kaynak dosyası yazılıdır. Slayta yalnızca sayı ve kısa etiket konur; kaynak dosya adı slaytın altına küçük yazıyla eklenir.

## Slaytlar

### Slayt 1: Akıllı ERP

- **Ana mesaj:** KOBİ ölçeğindeki e-ticaret işletmeleri için tutarlı stok ve sipariş yönetimi sağlayan web tabanlı ERP.
- **Maddeler:**
  - Proje adı, YM 491 Araştırma Projesi, Doğuş Üniversitesi Yazılım Mühendisliği
  - Ekip: Elanur Demir, Dinçer Taşkan, Sevinç Sude Eker, Mert Nuri Taş, Burhan Aybi
  - Danışman: Prof. Dr. Aynur Uysal
- **Kaynaklı sayılar:** yok
- **Konuşmacı:** ____
- **Süre:** 20 sn

### Slayt 2: Problem ve amaç

- **Ana mesaj:** Elektronik tablo ile yürütülen stok takibi fazla satışa yol açar; eşzamanlı onaylarda da aynı sorun veritabanı düzeyinde ortaya çıkar.
- **Maddeler:**
  - Dağınık yapı: elektronik tablolar, satış kanallarının ayrı panelleri, elle hazırlanan raporlar
  - Ticari ERP maliyetli, açık kaynak ERP bu ölçek için karmaşık
  - Amaç: ürün, stok, sipariş ve müşteri süreçlerini tek uygulamada, rol tabanlı yetkiyle ve tutarlı stokla yönetmek; mühendislik kararlarını deneyle doğrulamak
- **Kaynaklı sayılar:** yok
- **Konuşmacı:** ____
- **Süre:** 50 sn

### Slayt 3: Araştırma soruları ve hipotezler

- **Ana mesaj:** Ürünle birlikte üç ölçülebilir soru sorduk.
- **Maddeler (onaylı Proje Öneri Formu'ndaki haliyle):**
  - AS1 / H1: Eşzamanlı onayda hangi strateji fazla satışı önlerken yanıt süresini en az artırır? Kilitli stratejilerde fazla satış sıfır, kilitsizde istek arttıkça fazla satış var.
  - AS2 / H2: ~100 bin siparişte panel ve rapor sorguları kabul edilebilir sürede mi? İndeksle 2 sn altı ve indekssize göre anlamlı biçimde düşük.
  - AS3 / H3: Sistem kullanılabilir mi? SUS > 68.
- **Kaynaklı sayılar:** 2 sn ve SUS 68 eşikleri (Proje Öneri Formu, 1.1)
- **Konuşmacı:** ____
- **Süre:** 50 sn

### Slayt 4: Gereksinimler ve kapsam

- **Ana mesaj:** GAB'daki 17 zorunlu işlevsel gereksinimin tamamı çalışıyor.
- **Maddeler:**
  - FR-01 – FR-19: kimlik, kullanıcı, ürün, stok, müşteri, sipariş, dashboard, rapor, Olist aktarımı
  - Üç rol: müşteri, depo personeli, yönetici
  - Kapsam dışı: muhasebe, ödeme ve kargo entegrasyonu; yapay zekâ özellikleri bitirme projesine
- **Kaynaklı sayılar:** 17 zorunlu gereksinim (GAB 3.2; Proje Öneri Formu, Hedef 1); Olist 98.666 sipariş (`experiments/results/README.md`, Deney 2)
- **Konuşmacı:** ____
- **Süre:** 40 sn

### Slayt 5: Mimari

- **Ana mesaj:** Katmanlı yapı ve stoğu değiştiren tek bir giriş noktası tutarlılığı sağlıyor.
- **Maddeler:**
  - React + TypeScript + Ant Design → FastAPI → PostgreSQL 16; Docker Compose, GitHub Actions
  - Arka uç katmanları: controllers → services → repositories → models
  - Bütün stok değişiklikleri `stock_ledger`'dan geçer; sipariş onayı tek veritabanı işlemi
  - Görsel: `docs/mimari.md` içindeki bileşen diyagramı ve sipariş onayı sıralama diyagramı
- **Kaynaklı sayılar:** yok
- **Konuşmacı:** ____
- **Süre:** 50 sn

### Slayt 6: Uygulama

- **Ana mesaj:** Üç rolün ekranları ve ek stok özellikleri.
- **Maddeler:**
  - Müşteri: katalog, sepet, sipariş, kargo takibi
  - Depo: stok giriş-çıkış, hareketler, kritik stok, sayım, kargo, barkod okuma
  - Yönetici: genel bakış, onay, raporlar ve Excel, satın alma, işlem geçmişi
  - Ek: bildirim merkezi, birlikte alınan ürün önerileri, stok önerileri
- **Kaynaklı sayılar:** yok
- **Konuşmacı:** ____
- **Süre:** 30 sn

### Slayt 7: Deney 1, eşzamanlı onayda stok tutarlılığı

- **Ana mesaj:** Kilitsiz onay stoğun iki katını satıyor; kötümser kilit fazla satışı önlüyor ve en yüksek başarılı onay hızını veriyor. H1 desteklendi.
- **Maddeler:**
  - 3 strateji × 10 / 50 / 100 eşzamanlı onay × 30 tekrar; stok, istek sayısının yarısı
  - Tekrar ölçümü: ısınma koşuları, rastgele sıra, başarılı onay süresi
  - Grafik önerisi: N'ye göre fazla satış (none) ve başarılı onay/sn (üç strateji)
- **Kaynaklı sayılar** (`experiments/results/README.md`, Deney 1 tekrarı; `deney1-v2.csv`):
  - Fazla satış, none: N=10 / 50 / 100'de 5 / 25 / 50; pessimistic ve optimistic: 0
  - N=100, p95 medyan: none 1.813 ms, pessimistic 1.500 ms, optimistic 3.532 ms
  - N=100, başarılı onay/sn (medyan): pessimistic 31,6, optimistic 4,1; optimistic'te başarısız oran 0,85
  - Her N'de Kruskal-Wallis p < 0,001
- **Konuşmacı:** ____
- **Süre:** 80 sn

### Slayt 8: Deney 2, panel ve rapor sorguları

- **Ana mesaj:** ~100 bin siparişte bütün ölçülen uç noktalar 2 sn hedefinin çok altında; indekslerin katkısı uç noktaya göre değişiyor. H2 kısmen desteklendi.
- **Maddeler:**
  - Olist verisi; 11 uç noktanın ORM'in gönderdiği 31 sorgusu, indeksli ve indekssiz, 30 tekrar; ayrıca HTTP süresi
  - Dashboard ve sipariş listelerinde kazanç var; raporda ve müşteri listesinde yok
  - Locust: okuma ağırlıklı yükte 100 kullanıcıda hata yok
- **Kaynaklı sayılar:**
  - 98.666 sipariş, 102.425 kalem (`experiments/results/README.md`, Deney 2)
  - HTTP hızlanması dashboard ve sipariş listelerinde 1,8× – 3,5× (`experiments/results/README.md`, Deney 2 tekrarı)
  - En uzun indeksli süre: ürün bazında satış raporu, sorgu 92,2 ms, HTTP p50 202,5 ms (aynı kaynak)
  - 11 uç noktanın 8'inde anlamlı kazanç, 1'inde fark yok, 2'sinde 1 ms altı yavaşlama (`experiments/results/deney2-v2-ozet.txt`)
  - Locust 100 kullanıcı: 88,4 istek/sn, p95 100 ms, hata %0 (`experiments/results/README.md`, Genel yük testi)
- **Konuşmacı:** ____
- **Süre:** 75 sn

### Slayt 9: Deney 3, kullanılabilirlik (SUS)

- **Ana mesaj:** ____ (oturumlardan sonra yazılacak).
- **Maddeler:**
  - En az 10 katılımcı; önerilen dağılım 4 müşteri, 3 depo personeli, 3 yönetici
  - Rol başına görevler (M1–M6, D1–D4, Y1–Y4), ardından 10 maddelik SUS formu
  - Sonuç: ortalama SUS ve %95 güven aralığı; 68'e karşı t-testi ek bilgi
- **Kaynaklı sayılar:** katılımcı ve görev planı (`experiments/sus/README.md`); SUS ortalaması ____ ve tamamlama oranı ____ (`experiments/results/sus.csv`, henüz yok)
- **Konuşmacı:** ____
- **Süre:** 35 sn

### Slayt 10: Test ve güvenlik

- **Ana mesaj:** Kritik akışlar her PR'da otomatik sınanıyor; OWASP Top 10 kontrolü yapıldı.
- **Maddeler:**
  - CI: lint, tip denetimi, testler, kapsam eşikleri, `alembic check`, `pip-audit`, `npm audit`, gerçek tarayıcıyla uçtan uca test
  - Uç nokta envanteri testi: yeni bir uç rol belirtilmeden eklenirse test kırılır
  - OWASP: davet kodu, giriş ve kayıt sınırları, token iptali, denetim günlüğü
- **Kaynaklı sayılar:**
  - 814 arka uç testi, 555 önyüz testi, 3 uçtan uca senaryo (14.12.2026, `dev` `2fe2959`; `pytest`, `npx vitest run`, `e2e/tests/order-flow.spec.ts`)
  - Arka uç kapsam eşiği %93 (`.github/workflows/ci.yml`); 14.12.2026 ölçümü %96,8, önyüz satır kapsamı %85,6 (teslimden önce yeniden ölçülmeli)
  - OWASP özeti (`docs/guvenlik-kontrolu.md`)
- **Konuşmacı:** ____
- **Süre:** 50 sn

### Slayt 11: Canlı demo

- **Ana mesaj:** Bir sipariş müşteriden kargoya.
- **Maddeler:** demo videosu senaryosunun kısa hali (`docs/teslim/demo-videosu-senaryosu.md`):
  1. Müşteri Kablosuz Mouse'un kalan stoğunu sipariş eder.
  2. Yönetici bekleyen siparişi onaylar, müşterinin siparişinde "Stok yetersiz" penceresi çıkar.
  3. Depo 20 adet giriş yapar; yönetici onaylar.
  4. Depo takip numarasıyla kargoya verir; müşteri takip numarasını ve tahmini teslimi görür.
  5. Yönetici satış raporunu Excel'e aktarır (süre kalırsa).
- **Kaynaklı sayılar:** yok
- **Konuşmacı:** ____ (ekranı kullanan) ve ____ (anlatan)
- **Süre:** 210 sn

### Slayt 12: Sınırlamalar

- **Ana mesaj:** Sonuçların geçerli olduğu koşullar.
- **Maddeler:**
  - Deney 1: istemci ve sunucu aynı makinede; tek parametre seti; Locust yerine `httpx`
  - Deney 2: yalnızca sıcak önbellek; indeksli koşul hep önce ölçüldü; Wilcoxon yerine Mann-Whitney, 10 kat sentetik veri ölçülmedi
  - Olist'te ürün adı, fiyat, maliyet ve stok sentetik
  - Güvenlik: token `localStorage`'da; önyüz sayfasının CSP'si yok; sızma testi yapılmadı
  - Deney 3 henüz yapılmadı
- **Kaynaklı sayılar:** yok (kaynak: `experiments/results/README.md`, Geçerlilik tehditleri; `docs/guvenlik-kontrolu.md`)
- **Konuşmacı:** ____
- **Süre:** 40 sn

### Slayt 13: Bitirme projesine hazırlık: ön deney (ARA-101 kararına bağlı)

- **Ana mesaj:** Olasılıksal tahmine dayalı stok politikası, teslim süresi 1 hafta iken sabit minimum stok kuralından belirgin biçimde ucuz; kazanç modele ve teslim süresine bağlı.
- **Maddeler:**
  - 74 kategori, 102 haftalık seri; 4 model (Chronos-2, LightGBM, hareketli ortalama, geçen hafta)
  - Envanter simülasyonu: tahmine dayalı order-up-to politikası ile uygulamadaki sabit `min_stock` kuralı
  - L = 2'de sabit kuralın yeniden sipariş noktası teslim süresine göre ayarlanmadı; bu yüzden L = 2'deki fark adil bir karşılaştırma değil
  - Sınırlamalar: tek test dönemi, 8 haftalık ortak pencere, güven aralığı yok, maliyet parametreleri varsayım, conformal aralıklar simülasyonda kullanılmadı
  - Önerilen bitirme projesi sorusu: "Olasılıksal talep tahminine dayalı stok politikası, sabit minimum stok kuralına göre maliyeti ve stoksuz kalmayı ne kadar azaltır, ve bu kazanç hangi modele ve teslim süresine bağlıdır?"
- **Kaynaklı sayılar:**
  - 74 kategori, 102 hafta (`experiments/forecast/README.md`)
  - Teslim süresi L = 1 hafta: Chronos-2 toplam maliyet 22.610, sabit kural 39.551, yani %43 düşüş; stoksuz kategori-hafta 69 → 19 (`experiments/results/README.md`, Deney 4; `deney4-politika.csv`)
  - L = 2 hafta: en ucuz politika 4 haftalık hareketli ortalama 31.521, Chronos-2 ikinci 35.638 (aynı kaynak)
  - Ortak pencere 8 hafta × 74 kategori = 592 kategori-hafta (aynı kaynak)
- **Konuşmacı:** ____
- **Süre:** 70 sn

Not: %43 sayısı slaytta yalnızca "L = 1 hafta" etiketiyle birlikte yazılır. ARA-101'de danışman tahmin çalışmasını ana deneyler arasına alırsa bu slayt deney slaytlarının arkasına taşınır ve başlığı değişir; araştırma soruları slaytı (3) o zaman güncellenir.

### Slayt 14: Sonuç ve gelecek çalışmalar

- **Ana mesaj:** Ürün çalışıyor, iki araştırma sorusu deneyle yanıtlandı; tahmin ve öneri özellikleri bitirme projesinde.
- **Maddeler:**
  - H1 desteklendi, H2 kısmen desteklendi, H3 ____
  - Bitirme projesi: talep tahmini (FR-20), stok önerisi (FR-21), tahminin açıklanması (FR-22), fiyat önerisi (FR-23), doğal dille rapor sorgulama (FR-24), e-posta bildirimleri (FR-25)
  - Teşekkür ve sorular
- **Kaynaklı sayılar:** yok (gereksinim numaraları GAB 3.2)
- **Konuşmacı:** ____
- **Süre:** 40 sn

### Süre toplamı

| Slayt | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | Toplam |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Süre (sn) | 20 | 50 | 50 | 40 | 50 | 30 | 80 | 75 | 35 | 50 | 210 | 40 | 70 | 40 | 840 |

Toplam 840 sn (14 dakika). Süre 10 dakika verilirse önce 6. slayt çıkarılır, demo 2 dakikaya (adım 1–4) iner, 4 ve 5. slaytlar birleştirilir.

Ekip kontrol etmeli:
- Bölümün sunum süresini ve biçimini (soru-cevap dahil mi, demo zorunlu mu) bildirip bildirmediği.
- Slayt 9'daki SUS sonuçları ve slayt 14'teki H3 satırı.
- Slayt 10'daki test sayılarının sunumdan önce yeniden alınması.
- Slayt 13'ün yeri ve başlığı (ARA-101 kararı).
- Konuşmacı dağılımı ve prova süresi.

---

## Canlı demo yedek planı

Canlı demo bozulursa sunum durmadan 30 saniye içinde yedeğe geçilir: önce sıfırlama denenir, olmazsa ikinci bilgisayar, o da olmazsa yedek video.

### Önceden kurulmuş ortam

- [ ] Demo bilgisayarında depo klonlandı, teslim sürümü (etiket ya da commit: ____) çekildi.
- [ ] Docker imajları sunumdan önceki gün derlendi; sunum günü derleme yapılmayacak:

  ```bash
  cp backend/.env.example backend/.env    # SECRET_KEY değerini değiştirin
  docker compose up -d --build
  docker compose exec -e SEED_PASSWORD=Demo1234 backend python -m app.seed --with-orders
  ```

- [ ] Demo veritabanı hazır durumdayken döküm alındı:

  ```bash
  docker compose exec -T db pg_dump -U erp -Fc erp > demo-hazir.dump
  ```

- [ ] Döküm dosyası iki yerde: demo bilgisayarı ve USB bellek.

### İnternet olmadan çalışma

- [ ] Uygulama internet olmadan açılıyor (imajlar yerelde; `docker compose up -d` derleme istemiyor). Provada Wi-Fi kapatılarak denendi.
- [ ] Demo akışı dış kaynağa ihtiyaç duymuyor; ürün görselleri dış adresten geliyorsa internet yokken boş görünebilir. Provada kontrol edildi: ____
- [ ] Swagger (`/docs`) CDN'den betik yüklediği için internet yokken açılmayabilir (`docs/guvenlik-kontrolu.md`, A05); demoda Swagger gösterilmeyecek.

### Hesaplar

- [ ] README "Demo hesaplar": yonetici@example.com, depo@example.com, musteri@example.com; şifre `Demo1234` (seed'de `SEED_PASSWORD` ile verilen).
- [ ] Üç rol için üç tarayıcı profili açık ve giriş yapılmış; token süresi 60 dakika (`docs/guvenlik-kontrolu.md`, A07), bu yüzden girişler sunumdan en fazla 30 dakika önce yapılır.
- [ ] Hesap şifreleri kâğıtta, demo yapan kişinin yanında.

### Sıfırlama adımları

1. Veritabanını hazır duruma döndür:

   ```bash
   docker compose stop backend
   docker compose exec -T db pg_restore -U erp -d erp --clean --if-exists < demo-hazir.dump
   docker compose start backend
   ```

   PR #124 birleşince bunun yerine `scripts/demo-sifirla.sh --yes erp` (Windows'ta `scripts/demo-sifirla.ps1`) kullanılır; arka ucu kendisi durdurup yeniden başlatır.

2. Üç tarayıcıda çıkış yapıp yeniden giriş yap; müşteri sepetini boşalt.
3. Uygulama yanıt vermiyorsa: `docker compose restart backend frontend`, ardından `http://localhost:8000/health`.
4. Docker tamamen takıldıysa ikinci bilgisayara geç.

### İkinci bilgisayar

- [ ] Aynı kurulum ve aynı döküm ikinci bir dizüstü bilgisayarda hazır; projektör kablosu ya da adaptörü bu bilgisayara da uyuyor.
- [ ] İkinci bilgisayarda da üç tarayıcı profili açık.

### Yedek video

- [ ] Demo videosu (`docs/teslim/demo-videosu-senaryosu.md`) çekildi; dosya demo bilgisayarında, ikinci bilgisayarda ve USB bellekte; internet gerektirmeyen bir oynatıcıyla açılıyor.
- [ ] Videonun canlı demo slaytındaki adımlara karşılık gelen başlangıç zamanları not edildi (ör. stok yetersizliği sahnesi ____ dk ____ sn).

### Prova

- [ ] Prova tarihi: ____
- [ ] Prova sunum salonunda ya da aynı projektör çözünürlüğünde yapıldı: ____
- [ ] Prova sırasında sıfırlama adımları bir kez uygulandı ve süresi ölçüldü: ____ sn
- [ ] Yedek videoya geçiş bir kez denendi.

Ekip kontrol etmeli:
- Sunum salonunda internet ve projektör bağlantısı (HDMI ya da USB-C) bilgisi.
- Demo bilgisayarında Docker Desktop'ın açılışta otomatik başladığı ve güncelleme istemediği.
- Dökümün geri yüklenmesinden sonra seed'deki bekleyen siparişin yeniden "Onay Bekliyor" olduğu.
