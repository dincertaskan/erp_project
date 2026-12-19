# Deney sonuçları

Ortam: `ortam-deney1.txt`, `ortam-deney2.txt`. Özet çıktılar: `deney1-ozet.txt`, `deney2-ozet.txt` (`python analyze_deney1.py > results/deney1-ozet.txt`, `python analyze_deney2.py > results/deney2-ozet.txt`). Aşağıdaki tablolar bu çıktılardan alınmıştır.

## Deney 1: Eşzamanlı onayda stok kilidi (`deney1.csv`)

3 strateji × 3 eşzamanlılık düzeyi (10 / 50 / 100 eşzamanlı onay) × 30 tekrar = 270 koşu. Her koşuda başlangıç stoğu eşzamanlı istek sayısının yarısıdır (talep stoktan fazladır). 4 uvicorn worker, worker başına bağlantı havuzu 10 + 12, ayrı veritabanı.

CSV'de her satır bir koşunun özetidir; istek düzeyinde süreler saklanmamıştır. Tablodaki süre değerleri 30 koşunun p95 değerlerinin ortalaması ve medyanıdır (IQR: 1.–3. çeyrek).

| Strateji | N | Onaylanan | Başarı oranı | Fazla satış | Kayıp güncelleme | Başarısız oran | p95 ort. (ms) | p95 medyan [IQR] (ms) |
|---|---|---|---|---|---|---|---|---|
| none | 10 | 10,0 | 1,00 | 5,0 | 8,4 | 0 | 246 | 180 [166–234] |
| none | 50 | 50,0 | 1,00 | 25,0 | 47,0 | 0 | 1105 | 973 [847–1103] |
| none | 100 | 100,0 | 1,00 | 50,0 | 95,9 | 0 | 1406 | 1123 [1071–1335] |
| pessimistic | 10 | 5,0 | 0,50 | 0 | 0 | 0 | 92 | 83 [70–110] |
| pessimistic | 50 | 25,0 | 0,50 | 0 | 0 | 0 | 380 | 366 [353–402] |
| pessimistic | 100 | 50,0 | 0,50 | 0 | 0 | 0 | 807 | 785 [765–847] |
| optimistic | 10 | 4,9 | 0,49 | 0 | 0 | 0,26 | 173 | 173 [149–198] |
| optimistic | 50 | 10,0 | 0,20 | 0 | 0 | 0,80 | 734 | 732 [653–791] |
| optimistic | 100 | 12,5 | 0,125 | 0 | 0 | 0,88 | 1597 | 1548 [1489–1667] |

Başarı oranı = onaylanan / N. Başarısız oran, stok yetersizliği dışındaki ret oranıdır (optimistic'te 409 çakışma).

**p95 tanımı.** Bu CSV, sıralı süre listesinde round(0,95·N)'inci değeri alan formülle üretilmiştir. N=10'da bu değer koşunun en yavaş isteğine (maksimuma) eşittir; N=50'de 48./50, N=100'de 95./100 değerdir. Dolayısıyla N=10 sütunundaki "p95" fiilen koşu başına en uzun süredir. `deney1.py` bundan sonraki koşular için doğrusal enterpolasyonlu yüzdeliğe (`numpy.percentile`, linear) geçirilmiştir; mevcut değerler yeniden hesaplanamaz. Bu nedenle analizde koşu ortalama süresi (`mean_ms`) de ayrıca test edilmiş ve aynı örüntü bulunmuştur (`deney1-ozet.txt`).

**Stratejilerin iş yükü farklıdır.** none isteklerin tamamını onaylar; pessimistic yarısını stok yetersizliği nedeniyle hızlıca reddeder; optimistic ise N=50 ve N=100'de isteklerin çoğunu 409 ile reddeder. Süreler başarılı ve reddedilen isteklerin karışımıdır. Yalnızca başarılı onayların süresi ve saniyede başarılı onay sayısı bu veriden hesaplanamaz (istek düzeyinde süre ve koşu süresi saklanmadı). Bu yüzden süre karşılaştırmaları "aynı işi daha hızlı yapma" biçiminde yorumlanmamalıdır. `deney1.py` artık bu ölçüleri de kaydeder (`ok_mean_ms`, `ok_p95_ms`, `duration_ms`, `ok_per_s`); yeni koşularda `analyze_deney1.py` bunları ayrıca raporlar.

### İstatistik testleri (p95, her N ayrı)

Kruskal-Wallis (etki büyüklüğü ε²), ardından Holm düzeltmeli Dunn ikili karşılaştırmaları ve Cliff's δ. δ > 0, soldaki stratejinin sürelerinin genelde daha uzun olduğunu gösterir.

| N | Kruskal-Wallis | none – pessimistic | none – optimistic | pessimistic – optimistic |
|---|---|---|---|---|
| 10 | H = 53,8; p < 0,001; ε² = 0,60 | p < 0,001; δ = +0,96 | p = 0,17; δ = +0,28 | p < 0,001; δ = −0,91 |
| 50 | H = 72,8; p < 0,001; ε² = 0,81 | p < 0,001; δ = +1,00 | p < 0,001; δ = +0,82 | p < 0,001; δ = −1,00 |
| 100 | H = 66,9; p < 0,001; ε² = 0,75 | p < 0,001; δ = +1,00 | p = 0,006; δ = −0,62 | p < 0,001; δ = −1,00 |

Tek yönlü ANOVA da her düzeyde p < 0,001 vermektedir; ancak dağılımlar çarpık olduğundan (ör. none'da ortalama medyanın belirgin üstünde) parametrik olmayan sonuçlar esas alınmıştır.

### Isınma etkisi ve duyarlılık analizi

Isınma koşusu yapılmamıştır ve ilk ölçülen koşul none N=10'dur. none'ın ilk koşusu her üç düzeyde de kalan koşuların Tukey üst sınırının (Q3 + 1,5·IQR) üzerindedir; none N=10'da ilk dört koşu 437–728 ms iken kalan koşuların medyanı 179 ms'dir, none N=100'de ilk üç koşu 1880–3987 ms'dir. pessimistic ve optimistic'te ilk koşu aykırı değildir. none N=50'nin son dört koşusunda da (1626–2648 ms) yükselme vardır; bu, veritabanının koşular boyunca büyümesiyle ya da ortamdaki başka bir yükle ilişkili olabilir.

Her koşulun ilk koşusu çıkarıldığında none N=10 p95 ortalaması 246'dan 234 ms'ye, ilk 5 koşu çıkarıldığında 197 ms'ye iner (medyan 180 → 179 → 178 ms); none N=100 ortalaması 1406 → 1389 → 1160 ms olur. Her iki duyarlılık analizinde de ikili karşılaştırmaların anlamlılık örüntüsü değişmez (none – optimistic N=10'da p = 0,27 ve 0,55; diğer tüm çiftlerde p < 0,01). Isınma, none'ın ortalamalarını şişirmektedir; bu strateji için medyan daha temsilîdir.

### Bulgular

- **none** (kilitsiz) her koşuda stoğun iki katını sattı; stok düşüşlerinin çoğu kayboldu (kayıp güncelleme).
- **pessimistic** (`SELECT … FOR UPDATE`) hiç fazla satış yapmadı, stoğun tamamını sattı ve tüm düzeylerde en düşük p95 süresini verdi (diğer iki stratejiyle farkı her düzeyde anlamlı, |δ| ≥ 0,91). Ancak isteklerinin yarısı hızlı bir stok yetersizliği yanıtıyla sonuçlandığından bu fark kısmen yapılan işin azlığından kaynaklanır; başarılı onay başına süre bu veriyle karşılaştırılamaz.
- **optimistic** (sürüm numarası, 3 deneme) fazla satış yapmadı; ancak yoğun çakışmada istekler yeniden denemeleri tüketip reddedildi: satılabilecek stoğun N=100'de yalnızca dörtte biri satıldı. N=100'de reddettiği isteklere rağmen p95 süresi none'dan bile uzundur.
- Stratejiler arasındaki p95 farkı her düzeyde anlamlıdır (Kruskal-Wallis, p < 0,001); ancak ikili karşılaştırmada N=10'da none ile optimistic arasında anlamlı fark yoktur (p = 0,17). Önceki "her düzeyde tüm stratejiler farklı" yorumu bu çift için geçerli değildir.

Ek dosyalar (yöntem notu olarak):
- `deney1-havuz15-yarim.csv`: worker başına 5 + 10 bağlantı havuzuyla ilk koşu; N=100'de havuz yetersiz kaldı ve koşu yarıda kaldı. Havuz ayarlanabilir yapıldı (#37).
- `deney1-kilitlenme-oncesi.csv`: havuz büyütüldükten sonraki koşu; N=100'de koşuların ~%20'sinde istekler 30 sn kilitlendi. Neden: istek adımları arasında bağlantının tutulması. Düzeltildi (#38); `deney1.csv` düzeltme sonrasıdır.

## Deney 1 tekrarı (`deney1-v2.csv`, 28.11.2026)

Aynı parametreler (stok oranı 0,5, 4 worker, worker başına havuz 10 + 12, koşul başına 30 koşu), şu farklarla:
- Her koşulun başında 2 ısınma koşusu yapıldı ve analizden çıkarıldı (18 koşu).
- 9 koşul tohumlu rastgele sırayla çalıştırıldı (tohum 20261128; sıra `deney1-v2-ozet.txt` dosyasında).
- İstek düzeyinde süre tutuldu: başarılı onayların süresi (`ok_p95_ms`) ve saniyede başarılı onay (`ok_per_s`) raporlanıyor. p95 doğrusal enterpolasyonlu yüzdeliktir.
- Her sipariş ayrı bir müşteriye aittir. İlk ölçümden sonra (#77) onay, müşteri kartındaki istatistikleri güncellerken müşteri satırını da kilitliyor. Siparişlerin hepsi tek müşteriye ait olsaydı onaylar ürün kilidinden önce bu kilitte sıraya girer, deney stok stratejisini değil müşteri kilidini ölçerdi.
- Veritabanı ayrı ve sıfırdan kuruldu (`erp_deney1_v2`, bkz. `ortam-deney1-v2.txt`).

**Ölçüm sırasında bulunan hata:** İlk tekrar denemesinde kötümser modda N=50 ve N=100'de bazı istekler 30-60 sn takıldı. `pg_stat_activity`'de kilidi tutan bağlantının 60 sn "idle in transaction" kaldığı, 42 isteğin arkasında beklediği görüldü. Neden: stok yetmeyince onay 409 dönüyor ama işlem geri alınmıyordu. Kilit, oturumu kapatan bağımlılığa kalıyordu; bu bağımlılık da aynı ürünü bekleyen isteklerle dolmuş iş parçacığı havuzunda sıra bekliyordu. Düzeltildi (#87): hata olan stok işlemi kilidi hemen bırakıyor. Bu tablodaki bütün koşular düzeltmeden sonradır; hiçbir istek takılmadı.

| Strateji | N | Başarılı onay (ort.) | Fazla satış | Kayıp güncelleme | Başarısız oran | p95 medyan (ms) | Başarılı onay p95 medyan (ms) | Başarılı onay/sn (medyan) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| none | 10 | 10,0 | 5 | 8,2 | 0 | 169 | 169 | 56,5 |
| none | 50 | 50,0 | 25 | 46,4 | 0 | 783 | 783 | 59,7 |
| none | 100 | 100,0 | 50 | 94,1 | 0 | 1.813 | 1.813 | 51,3 |
| pessimistic | 10 | 5,0 | 0 | 0 | 0 | 111 | 108 | 42,9 |
| pessimistic | 50 | 25,0 | 0 | 0 | 0 | 777 | 722 | 30,9 |
| pessimistic | 100 | 50,0 | 0 | 0 | 0 | 1.500 | 1.514 | 31,6 |
| optimistic | 10 | 4,6 | 0 | 0 | 0,50 | 239 | 238 | 17,4 |
| optimistic | 50 | 11,0 | 0 | 0 | 0,78 | 1.154 | 1.127 | 9,1 |
| optimistic | 100 | 15,3 | 0 | 0 | 0,85 | 3.532 | 3.525 | 4,1 |

İstatistik testleri ve duyarlılık analizi `deney1-v2-ozet.txt` dosyasındadır. Her N düzeyinde stratejiler arası fark anlamlıdır (Kruskal-Wallis p < 0,001, ε² 0,58-0,88).

### Bulgular (tekrar)

- **Doğruluk sonuçları ilk ölçümle aynı:** none her koşuda stoğun iki katını sattı ve stok düşüşlerinin çoğu kayboldu. pessimistic ve optimistic hiç fazla satış yapmadı.
- **pessimistic** satılabilecek stoğun tamamını sattı ve saniyede 31-43 başarılı onay verdi. N=10 ve N=100'de p95 süresi en düşük strateji; N=50'de none ile farkı anlamlı değil (p = 0,93).
- **optimistic** yoğun çakışmada yeniden denemeleri tüketti: N=100'de isteklerin %85'i reddedildi ve saniyede yalnızca 4 başarılı onay oldu. p95 süresi her düzeyde en uzun (pessimistic'e karşı |δ| ≥ 0,90).
- **Başarılı onay süresi:** İlk ölçümde hesaplanamayan bu süre, pessimistic'in hızının yalnızca hızlı reddedilen isteklerden kaynaklanmadığını gösteriyor. Başarılı onayların p95'i N=100'de pessimistic 1.514 ms, optimistic 3.525 ms.
- **Isınma:** Isınma koşuları ölçülen koşulardan belirgin farklı değil. İlk 1 ya da 5 koşu çıkarıldığında anlamlılık örüntüsü değişmiyor; ilk ölçümde none'da görülen ısınma etkisi bu tasarımda yok.
- **Mutlak süreler ilk ölçümden uzun:** pessimistic N=100'de p95 785 ms'den 1.500 ms'ye çıktı. Onay artık müşteri istatistiklerini de aynı işlemde güncelliyor (#77) ve işlem geçmişi kaydı yazıyor; işlem ve kilit süresi uzadı. Bu yüzden iki ölçüm mutlak süre olarak karşılaştırılmamalı; stratejilerin sıralaması ve doğruluk sonuçları karşılaştırılabilir.

## Deney 2: Sorgu indekslerinin etkisi (`deney2.csv`)

Veri: Olist (98.666 sipariş, 102.425 kalem). Ölçülen: 9 sorgu, indeksli ve indekssiz koşulda. Yöntem: `EXPLAIN (ANALYZE, BUFFERS)`, sorgu başına 1 ısınma ve 30 tekrar. Süre = planlama + yürütme.

Ölçüm 28.11.2026'da yapıldı (`ortam-deney2.txt`). Veritabanı ayrı ve sıfırdan kuruldu: göçler, seed ve Olist aktarımı. Ölçüm sırasında başka hiçbir yük çalışmıyordu. İlk ölçüm (21.11.2026) `deney2-ilk.csv` ve `deney2-ilk-ozet.txt` dosyalarında saklanıyor; neden geçersiz sayıldığı aşağıda anlatılıyor.

İki koşulun ölçümleri ayrı zamanlarda alındı, yani eşleştirilmiş değiller. Bu yüzden karşılaştırma iki yönlü Mann-Whitney U testiyle yapıldı:
- Etki büyüklüğü Cliff's δ ile verildi. δ > 0, indekssiz sürelerin daha uzun olduğu anlamına gelir.
- Hızlanma = indekssiz medyan / indeksli medyan. %95 güven aralığı bootstrap ile hesaplandı (10.000 yeniden örnekleme).
- 9 sorgunun p değerlerine Holm düzeltmesi uygulandı.

| Sorgu | İndeksli medyan (ms) | İndekssiz medyan (ms) | Hızlanma [%95 GA] | Holm p | Cliff's δ |
|---|---|---|---|---|---|
| Dashboard aylık satış | 0,07 | 9,44 | 127× [123–133] | < 0,001 | +1,00 |
| Sipariş listesi (tarih) | 0,08 | 8,48 | 109× [105–113] | < 0,001 | +1,00 |
| Sipariş listesi (durum) | 0,06 | 5,97 | 105× [95–115] | < 0,001 | +1,00 |
| Müşteri siparişleri | 0,08 | 5,03 | 66× [65–69] | < 0,001 | +1,00 |
| Dashboard en çok satanlar | 0,22 | 8,02 | 37× [34–38] | < 0,001 | +1,00 |
| Dashboard günlük trend | 2,56 | 9,88 | 3,9× [3,6–4,0] | < 0,001 | +1,00 |
| Ürün bazında satış raporu | 21,10 | 27,86 | 1,3× [1,26–1,35] | < 0,001 | +1,00 |
| Müşteri istatistiği raporu | 71,32 | 66,98 | 0,94× [0,85–1,01] | 0,077 (anlamlı değil) | −0,27 |
| Ürün satış geçmişi | 8,62 | 3,48 | 0,40× [0,39–0,42] (yavaşlama) | < 0,001 | −1,00 |

### Parametreler ve aralık büyüklükleri
Ölçüm aracı parametreleri verinin kendisinden seçer. "Şimdi", verideki son sipariş zamanıdır: 03.09.2018 15:06 (İstanbul). Toplam 98.666 sipariş içinde her sorgunun kapsadığı aralık:

| Sorgu | Parametre | Aralık / filtre | Kapsanan kayıt |
|---|---|---|---|
| Dashboard aylık satış | `month_start` – şimdi | 01.09.2018 – 03.09.2018 | 1 sipariş |
| Dashboard en çok satanlar | `month_start` – | 01.09.2018 – 03.09.2018 | 1 sipariş |
| Dashboard günlük trend | son 30 gün | 04.08.2018 – 03.09.2018 | 5.511 sipariş |
| Sipariş listesi (tarih) | son 30 gün, ilk 20 kayıt | 04.08.2018 – 03.09.2018 | 5.511 sipariş içinden 20 |
| Ürün bazında satış raporu | son 90 gün | 05.06.2018 – 03.09.2018 | 18.127 sipariş |
| Sipariş listesi (durum) | `status = pending`, ilk 20 kayıt | tarih yok | ilk 20 kayıt |
| Müşteri siparişleri | en çok siparişi olan müşteri, ilk 20 kayıt | tarih yok | 16 sipariş |
| Ürün satış geçmişi | en çok satan ürün | tarih yok | 467 sipariş kalemi |
| Müşteri istatistiği raporu | yok | bütün siparişler | 98.666 sipariş |

Olist verisi Eylül 2018 başında seyrekleşip bittiği için "bu ay" penceresinde yalnızca 1 sipariş vardır. Bu yüzden aylık satış ve en çok satanlar sorguları, çok dar bir aralığı ölçer. İlk ölçümde (demo veritabanı) "şimdi" 21.11.2026'ydı ve son ay, son 30 gün ve son 90 gün pencerelerinin üçü de yalnızca pilot verisinden gelen aynı 124 siparişi kapsıyordu.

### Bulgular
- **Dar aralık ya da az satır döndüren sorgular:** Sipariş listeleri (ilk 20 kayıt), müşteri siparişleri ve 1 siparişlik aylık pencere indeksle 66–127 kat hızlandı; güven aralıklarının hiçbiri 1'e yaklaşmıyor. Aylık satış ve en çok satanlar sonuçları, Olist'in son ayının neredeyse boş olmasından dolayı dolu bir ay için geçerli değildir.
- **Geniş tarih aralığını tarayan sorgular:** 5.511 siparişlik 30 günlük trend (3,9×) ve 18.127 siparişlik ürün bazında rapor (1,3×) yalnızca sınırlı ölçüde hızlandı. Hızlanma, aralık genişledikçe belirgin biçimde azalıyor. Bu sorgular aralıktaki satırların çoğunu okumak zorunda; indeks yalnızca satırları bulma maliyetini azaltıyor.
- **Müşteri istatistiği raporu:** Bütün siparişleri topladığı için fark anlamlı değil (Holm p = 0,077; güven aralığı 1'i içeriyor).
- **Ürün satış geçmişi:** Planlayıcı indeksli bir plan seçiyor, ama bu plan indekssiz plandan 2,5 kat yavaş. İlk ölçümde de aynı sonuç çıkmıştı. Sorgunun ya da indeksin yeniden ele alınması gerekiyor; örneğin `order_items (product_id)` yerine sipariş tarihini de kapsayan bir yaklaşım.

### İlk ölçüm neden geçersiz sayıldı
Ölçüm aracı tarih aralıklarını verideki son sipariş tarihine (`max(created_at)`) göre seçiyor.

İlk ölçüm demo veritabanında yapıldı. O veritabanında Deney 1 pilotundan kalan, 21.11.2026 tarihli 124 sipariş vardı. Bu yüzden son ay, son 30 gün ve rapor aralığı Olist verisini değil, yalnızca bu birkaç siparişi kapsadı. Dört tarih aralıklı sorguda indeksli koşul neredeyse boş bir aralığı ölçtü:

| Sorgu | İlk ölçümde hızlanma | Bu ölçümde hızlanma |
|---|---|---|
| Dashboard günlük trend | 63× | 3,9× |
| Ürün bazında satış raporu | 27× | 1,3× |
| Dashboard en çok satanlar | 17× | 37× |
| Dashboard aylık satış | 81× | 127× |

Tarih aralığı olmayan sorgularda iki ölçüm birbirine yakın:
- Sipariş listesi (tarih): 108× → 109×
- Müşteri siparişleri: 63× → 66×
- Ürün satış geçmişi: 0,39× → 0,40×
- Müşteri istatistiği raporunda iki ölçümde de anlamlı fark yok.

Ayrıca ilk ölçüm, yarıda kalan bir Deney 1 denemesiyle aynı anda çalışmış olabilir (bkz. `ortam-deney2-ilk.txt`). Bu yüzden ilk ölçümün tablosu sonuç olarak kullanılmamalı.

## Deney 2 tekrarı: gerçek uç nokta sorguları (`deney2-v2.csv`)

İlk ölçüm, ORM sorgularının elle sadeleştirilmiş karşılıklarını ölçüyordu. Bu ölçümde araç 11 uç noktanın servis katmanını çağırıyor ve ORM'in veritabanına gönderdiği 31 sorguyu parametreleriyle birlikte yakalıyor. Ardından aynı metni `EXPLAIN (ANALYZE, BUFFERS)` ile ölçüyor. Sorgu metinleri `deney2-sorgular.sql` dosyasındadır.

Veritabanı ilk ölçümdeki temiz `erp_deney2`'dir (seed ve Olist, tarih kaydırma yok). Göçler 0013'e yükseltildi; yeni sütun ve tablolar boş. Koşul başına 30 tekrar yapıldı. Ayrıca aynı uç noktaların HTTP yanıt süreleri ölçüldü (`deney2-http.csv`, ısınmadan sonra sıralı 30 istek; bkz. `ortam-deney2-v2.txt`).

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

### Bulgular (tekrar)

- **Tek sorgudaki büyük hızlanmalar uç nokta düzeyinde küçülüyor.** Duruma göre sipariş listesinde elle yazılmış tek sorgu 105× hızlanmıştı; uç noktanın üç sorgusunun toplamında hızlanma 3,3×, HTTP yanıt süresinde 2,5×. Uç nokta, indeksten yararlanan filtre sorgusunun yanında indeksten etkilenmeyen sayfa ve kalem sorguları da çalıştırıyor. HTTP süresine ayrıca uygulama ve serileştirme ekleniyor.
- **İndeksler, kullanıcının gördüğü yanıt süresinde 1,8× ile 3,5× arasında kazanç sağlıyor.** Bu kazanç dashboard ve sipariş listelerinde görülüyor. Müşterinin siparişleri sorgu düzeyinde 31× hızlanıyor, HTTP'de 1,9×.
- **Raporda ve müşteri listesinde kazanç yok.** Ürün bazında satış raporu 90 günlük aralıkta binlerce kalemi topluyor: indeksle 1,15×, HTTP'de fark yok. Harcamaya göre müşteri listesi önceden hesaplanmış sütunu sıralıyor (#77) ve bu deneydeki indekslere bağlı değil.
- **Ürün detayı ve stok hareketleri indeksliyken biraz yavaş (0,8×).** Fark 1 ms'nin altında ve HTTP'de kayboluyor; kullanıcıya etkisi yok.
- **Kısıt:** HTTP ölçümünde dashboard uç noktaları gerçek saati kullanıyor. Olist verisi 2016-2018 tarihli olduğundan bu veritabanında "bugün" ve "bu ay" pencereleri boş. Sorgu ölçümünde ise "şimdi" verideki son sipariş tarihine sabitlendi. Bu yüzden dashboard için sorgu ve HTTP hızlanmaları aynı pencereyi ölçmüyor.

## Deney 3 (SUS)

Materyaller `experiments/sus/` klasöründedir (görevler, SUS formu, onam metni, yanıt şablonu ve puanlama betiği). Oturumlar henüz yapılmamıştır; sonuçlar `results/sus.csv` olarak eklenecektir. Planlanan katılımcı sayısı yaklaşık 10'dur; bu örneklemle 68 eşiğine karşı tek örneklem t-testinin gücü sınırlıdır. Bu nedenle sonuç, ortalama SUS puanı ve %95 güven aralığıyla raporlanacak; t-testi yalnızca ek bilgi olarak verilecektir. H3 başarı ölçütleri: ortalama SUS > 68 (%95 güven aralığıyla raporlanır), n ≥ 10 ve görev tamamlama oranı > %90 (tamamlanan görev / denenen görev, rol bazında ve genel; ayrıntı `experiments/sus/README.md`).

## Deney 4: Tahmin aralıkları ve envanter politikası (`deney4-*.csv`)

PBI-43 ve PBI-44. Kod `experiments/forecast/inventory_sim.py`, giriş noktası `inventory_policy.ipynb`. Girdiler PBI-42 deneyinin seri ve tahminleridir (`erp_deney2`, eksik son haftalar atılmış, 102 hafta; test dönemi 28.05–13.08.2018, kalibrasyon dönemi ondan önceki 12 hafta). Kategori maliyetleri aynı veritabanındaki `products` tablosundan kategori başına medyan satış ve alış fiyatıdır (`--build-costs`); fiyatı eksik ya da marjı pozitif olmayan kategori varsa betik durur, varsayılan fiyat kullanılmaz.

Yeniden üretim (`series.parquet` ve `predictions.parquet` hazır olmalıdır):

```
python experiments/forecast/inventory_sim.py --build-costs --database erp_deney2
python -m nbconvert --to notebook --execute --inplace experiments/forecast/inventory_policy.ipynb
```

### Aralık kapsamı (`deney4-kapsam.csv`)

Modellerin q10-q90 aralığı nominal olarak %80'lik merkezi aralıktır (%90 değil). Test döneminde (2.664 gözlem, 4 ufuk) gerçek değerin bu aralığa düşme oranı ham kapsamdır. Conformal kalibrasyon (CQR): kalibrasyon dönemindeki tahminlerde uyumsuzluk skoru max(q10 - y, y - q90) hesaplanır, skorların ⌈(n + 1)(1 - α)⌉ / n kantili kadar aralık iki yönde genişletilir (negatifse daraltılır). Düzeltme her model ve ufuk için ayrı hesaplanır, test verisi kullanılmaz; alt sınır 0'ın altına inmez.

| Model | Ham kapsam, nominal %80 | Ham genişlik (adet) | Conformal %80 | Conformal %90 | Conformal %90 genişlik (adet) |
|---|---:|---:|---:|---:|---:|
| Chronos-2 (Zero-Shot) | %79,4 | 19,8 | %79,7 | %89,9 | 22,4 |
| Geçen Haftanın Aynısı | %67,4 | 15,5 | %82,3 | %90,6 | 23,6 |
| Hareketli Ortalama (4H) | %65,2 | 14,8 | %81,8 | %91,0 | 22,8 |
| LightGBM (Kantil) | %74,9 | 18,5 | %81,5 | %93,5 | 26,8 |

- Chronos-2'nin ham aralığı nominal değere çok yakın (%79,4); kalibrasyon neredeyse bir şey değiştirmiyor. Referans modellerin aralıkları dar ve kapsamı %65-67; LightGBM'inki de %75 ile hedefin altında.
- Kalibrasyondan sonra bütün modeller %90 hedefinin çevresinde (%89,9-%93,5). Aynı kapsamda en dar aralık Chronos-2'nin (22,4 adet); LightGBM fazla genişliyor (%93,5, 26,8 adet).
- Ufuk bazında kapsam CSV'dedir. Ham kapsam ufukla belirgin değişmiyor (LightGBM'de 4. ufukta %72'ye iniyor); conformal düzeltme genelde uzak ufuklarda daha büyük (Chronos-2'de 1,1 adetten 2,4 adete).
- Düzeltme bütün kategoriler için tek bir adet değeridir; büyük kategoriler skoru belirler, küçük kategorilerde aralık gereğinden geniş olabilir. Kapsam kategori ortalamasıdır, her kategori için ayrı garanti vermez.

### Kritik kantil

`critical_quantile(holding_cost, shortage_cost)` = c_u / (c_u + c_o). Birim elde tutma maliyeti (c_o) haftalık olarak alış fiyatının %2'si, birim stoksuz kalma maliyeti (c_u) kaybedilen marjdır (satış - alış). Olist içe aktarımında alış fiyatı satış fiyatının %60'ı olduğu için kritik kantil bütün kategorilerde 0,4 / (0,4 + 0,012) = 0,971'dir. Duyarlılık analizinde stoksuz kalma maliyeti 0,5 / 2 / 4 ile çarpıldığında kantil 0,943 / 0,985 / 0,993 olur.

### Politika simülasyonu (`deney4-politika.csv`, `deney4-duyarlilik.csv`)

Kurulum:

- Her kategori ayrı simüle edilir. Haftalık gözden geçirme (R = 1), teslim süresi L = 1 ve 2 hafta: hafta t sonunda verilen sipariş, hafta t + 1 + L başında gelir. Talep eldeki stoktan karşılanır, karşılanamayan kısım kaybedilir (kayıp satış; geri sipariş yok). Elde tutma maliyeti hafta sonu stoğuna, stoksuz kalma maliyeti kaybedilen her birime uygulanır.
- **Tahmin politikası (her model):** Hafta t sonunda o haftaki tahmin başlangıcından koruma dönemi (R + L hafta, yani ufuk 1..R+L) talebinin kritik kantili hesaplanır ve envanter pozisyonu (eldeki + yoldaki) bu seviyeye tamamlanır (order-up-to). Ufukların q10, q50, q90 tahminleri ayrı ayrı toplanır; bu, haftalar arası hataların tam bağımlı olduğunu varsayar ve aralığı geniş tutar. Kritik kantil, toplam kantillerden normal dağılımın z ölçeğinde parça parça doğrusal yaklaşımla bulunur; 0,971 > 0,9 olduğundan q50-q90 eğimiyle dışa uzatılır (q50 + (q90 - q50) x z(0,971) / z(0,9) = q50 + 1,48 x (q90 - q50)). Seviye yukarı yuvarlanır.
- **Sabit `min_stock` kuralı:** Uygulamanın kritik stok uyarısının karşılığı. Test öncesi son 26 haftanın (27.11.2017–21.05.2018) kategori ortalaması m sabit tutulur. Envanter pozisyonu 2m'nin altına düşerse 4m'ye tamamlanır (seviyeler yukarı yuvarlanır). Eldeki stok yerine envanter pozisyonu kullanılır; böylece yoldaki sipariş varken tekrar sipariş verilmez.
- Bütün politikalar aynı talebi, aynı maliyetleri ve aynı başlangıç stoğunu ((R + L) x m, yolda sipariş yok) kullanır. Tahminler yalnızca 9 test başlangıcında (4 hafta ileri) olduğundan, iki L için de politikanın tamamen kontrol ettiği ortak pencere raporlanır: 11.06–30.07.2018, 8 hafta x 74 kategori = 592 kategori-hafta, toplam talep 13.420 adet. Öncesindeki haftalar ısınma dönemidir.

| L (hafta) | Politika | Toplam maliyet | Elde tutma | Stoksuz kalma | Stoksuz kategori-hafta (/592) | Ort. hafta sonu stoğu (adet) | Fill rate |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Chronos-2 (Zero-Shot) | 22.610 | 19.533 | 3.077 | 19 | 27,9 | %99,1 |
| 1 | Hareketli Ortalama (4H) | 25.311 | 14.312 | 10.999 | 36 | 22,3 | %97,5 |
| 1 | LightGBM (Kantil) | 28.613 | 18.051 | 10.563 | 26 | 26,6 | %97,5 |
| 1 | Geçen Haftanın Aynısı | 30.955 | 15.460 | 15.495 | 36 | 23,1 | %96,8 |
| 1 | Sabit min_stock kuralı | 39.551 | 23.575 | 15.977 | 69 | 38,6 | %96,7 |
| 2 | Hareketli Ortalama (4H) | 31.521 | 24.384 | 7.136 | 26 | 38,1 | %98,3 |
| 2 | Chronos-2 (Zero-Shot) | 35.638 | 31.775 | 3.863 | 13 | 45,8 | %98,8 |
| 2 | Geçen Haftanın Aynısı | 41.925 | 23.757 | 18.168 | 35 | 36,2 | %95,7 |
| 2 | LightGBM (Kantil) | 42.122 | 29.043 | 13.079 | 19 | 43,1 | %97,0 |
| 2 | Sabit min_stock kuralı | 121.430 | 13.741 | 107.689 | 146 | 22,8 | %78,8 |

Maliyetler ürün fiyatlarıyla aynı para birimindedir (Olist fiyatları).

### Bulgular

- **Tahmine dayalı politikaların hepsi sabit `min_stock` kuralından ucuz.** L = 1'de en iyi politika (Chronos-2) toplam maliyeti %43 düşürüyor (39.551 → 22.610), stoksuz kalınan kategori-hafta sayısı 69'dan 19'a iniyor ve bunu daha az stokla yapıyor (ortalama 38,6 → 27,9 adet). Sabit kural, talebi yüksek kategorilerde stoksuz kalırken talebi düşen kategorilerde fazla stok tutuyor.
- **Sabit kural teslim süresine uyum sağlamıyor.** L = 2'de
  yeniden sipariş noktası (2 haftalık talep) koruma döneminden
  (3 hafta) kısa kalıyor; fill rate %78,8'e düşüyor.
  Tahmin politikasında hedef stok R + L'ye göre kuruluyor.
  ARA-85 kapsamında teslim süresine uyarlanmış sabit politika
  da değerlendirilmiştir. Sonuçları aşağıda raporlanmıştır.
- **Kritik kantil yüksek (0,971), bu yüzden maliyetin çoğu elde tutma.** Chronos-2'de toplam maliyetin %86'sı (L = 1) ve %89'u (L = 2) elde tutma maliyeti. Ufuk kantillerinin toplanması (tam bağımlılık) koruma dönemi aralığını genişletiyor; L = 2'de bu etki büyüyor ve hareketli ortalama, daha dar aralığıyla Chronos-2'yi geçiyor (31.521'e 35.638). Sıralama, aralık genişliği ile stoksuz kalma maliyeti arasındaki dengeye bağlı.
- **Aralık kalibrasyonu ile politika sonucu tutarlı.** Ham aralığı en iyi kalibre olan Chronos-2 en az stoksuz kalan politika; aralıkları dar olan referans modeller daha sık stoksuz kalıyor. LightGBM'in L = 1'de hareketli ortalamadan pahalı olması, q90 pinball kaybındaki zayıflığıyla (PBI-42) uyumlu.
- **Duyarlılık:** Stoksuz kalma maliyeti 0,5-4 kat değiştirildiğinde tahmin politikaları her durumda sabit kuraldan ucuz. L = 1'de Chronos-2 bütün çarpanlarda en ucuz; L = 2'de hareketli ortalama bütün çarpanlarda en ucuz, Chronos-2 ikinci.
### Tedarik süresine uyarlanmış sabit politika (ARA-85)

Mevcut sabit stok politikasına ek olarak yeniden sipariş eşiği,
koruma dönemine göre (R + L) x m olarak belirlenen bir sabit
politika değerlendirilmiştir. Hedef stok 4 x m olarak korunmuştur.

| Teslim süresi | Toplam maliyet | Stoksuz kategori-hafta | Ortalama stok | Fill rate |
|---|---:|---:|---:|---:|
| 1 hafta | 39.551 | 69 | 38,63 | %96,71 |
| 2 hafta | 59.475 | 102 | 28,25 | %91,03 |

- Bir haftalık teslim süresinde mevcut sabit politikayla aynı
  sonuçlar elde edilmiştir.
- İki haftalık teslim süresinde toplam maliyet yaklaşık %51
  azalmış, stoksuz kategori-hafta sayısı 146'dan 102'ye düşmüştür.
- Hareketli ortalama politikası, uyarlanmış sabit politikaya
  göre yaklaşık %47 daha düşük toplam maliyet sağlamıştır.
- Farklı stoksuz kalma maliyeti çarpanlarında da tahmine dayalı
  politikaların maliyet avantajı korunmuştur.

Sonuçlar, tahmin politikalarının avantajının yalnızca sabit
politikanın teslim süresine uyum sağlayamamasından
kaynaklanmadığını göstermektedir. Ancak uyarlanmış sabit
politika optimize edilmemiştir ve bulgular incelenen test
dönemiyle sınırlıdır.
### Sınırlamalar

- Tek test dönemi ve 8 haftalık ortak pencere; sonuçlar için güven aralığı verilmedi.
- Talep olarak gözlenen satış kullanıldı (Olist'te stoksuz kalma kaydı yok); gerçek talep satıştan yüksek olabilir.
- Maliyet parametreleri varsayımdır (haftalık %2 elde tutma, stoksuz kalmada yalnızca kaybedilen marj); sipariş başına sabit maliyet ve kapasite kısıtı yoktur.
- Conformal kalibre aralıklar simülasyonda kullanılmadı; politika modellerin ham kantillerini kullanıyor.

## Birliktelik analizi: Birlikte alınan ürünler (`birliktelik-ozet.txt`, 05.12.2026)

Veri: `erp_deney2`'nin kopyası (seed + Olist, özgün tarihler). Sepet = iptal edilmemiş sipariş; uygulama siparişi yoktu, tüm sepetler Olist'ten. Kurallar `python -m app.associations` ile varsayılan eşiklerle yazıldı (1,4 sn).

| Ölçü | Değer |
|---|---|
| Sepet (iptal edilmemiş sipariş) | 98.199 |
| Birden çok farklı ürün içeren sepet | 3.231 (%3,29) |
| Ürün / satılmış ürün / görünür ve stokta ürün | 32.959 / 32.729 / 29.330 |
| Kategori / satılmış kategori | 76 / 74 |

Ürün düzeyi kurallar (lift > 1; her çift iki yönlü kural verir; kapsama = en az bir kuralı olan ürün / tüm ürünler):

| En az birlikte sipariş | Çift | Kural | Kuralı olan ürün | Kapsama |
|---|---|---|---|---|
| 1 | 4.054 | 8.106 | 4.881 | %14,81 |
| **2 (varsayılan)** | **206** | **412** | **312** | **%0,95** |
| 3 | 66 | 132 | 99 | %0,30 |
| 4 | 30 | 60 | 49 | %0,15 |
| 5 | 22 | 44 | 35 | %0,11 |
| 10 | 5 | 10 | 9 | %0,03 |

Kategori düzeyi kurallar (farklı kategoriler):

| En az birlikte sipariş | Çift | Kural (lift > 1) | Kuralı olan kategori |
|---|---|---|---|
| 1 | 262 | 42 | 29 |
| 2 | 117 | 10 | 10 |
| **3 (varsayılan)** | **67** | **4** | **4** |
| 5 | 41 | 2 | 2 |
| 10 | 18 | 2 | 2 |

Öneri kaynakları (1.000 rastgele görünür ve stokta ürün, tohum 20261205, ürün başına 4 öneri): önerilerin %0,23'ü (9 / 4.000) `birlikte_alinan`, kalanı `kategori`; en az bir `birlikte_alinan` önerisi olan ürün %0,7; kategorisinin birliktelik kuralı olan ürün %10,2. Her ürüne 4 öneri çıktı. Servis süresi (`CatalogService.also_bought`, istek başına 3–5 sorgu; AMD Ryzen AI 9 365, Windows 11, PostgreSQL 16 Docker, başka yük yokken): medyan 10,7 ms, p95 16,2 ms.

### Bulgular ve eşik kararları

- Olist siparişlerinin %96,7'si tek ürünlüdür; ürün düzeyi birliktelik verisi çok seyrektir. Tek ortak siparişi olan çiftler (eşik 1) kapsamayı %14,8'e çıkarır ama bu "kurallar" tek bir müşterinin sepetidir; lift'leri yalnızca ürünler nadir olduğu için çok yüksektir. Bu yüzden eşik 2 seçildi: 206 çift tekrar etmiş bir birlikteliktir, kapsama %0,95'tir.
- Kategori düzeyinde farklı kategorilerin birlikte geçtiği çiftlerin çoğunun lift'i 1'in altındadır: çok ürünlü siparişler büyük ölçüde aynı kategori içindedir, büyük kategoriler (ör. Mobilya ve Dekorasyon, 6.425 sepet) ise birlikte alındıkları kategorilerle bile tesadüf düzeyinin altında kalır. Lift > 1 ve en az 3 ortak sipariş koşuluyla 2 kategori çifti kalır (Ev Konforu ↔ Ev Tekstili, 43 sipariş, lift 1,13; Bahçe Aletleri ↔ Diğer, 4 sipariş, lift 1,42). Eşik 2'de çıkan ek çiftler 2'şer siparişe dayanır.
- Sonuç olarak öneri listesinin büyük kısmı geri dönüş adımlarından (birlikte alınan kategori, aynı kategori) gelir; kabul ölçütündeki "yeterli veri yoksa kategori eşleşmesine düş" davranışı Olist verisinde istisna değil olağan durumdur. Uygulama içi siparişler arttıkça komut yeniden çalıştırıldığında ürün kuralları kendiliğinden artar.
- Ürün kuralları confidence'a göre sıralanır (sonra lift): lift, 2 kez satılmış iki ürünün tek ortak siparişinde on binlere çıkar ve nadir ürünleri öne çıkarırdı.

Geçerlilik: ürün adları ve stoklar Olist aktarımında sentetiktir (görünürlük ve stok süzgeci bu sentetik stoğa göre çalışır); kurallar sipariş tarihine bakmaz (tüm geçmiş tek sepet kümesi); örneklem tek tohumla seçildi.

## Genel yük testi (Locust)

`locustfile.py` senaryosunda yönetici dashboard, sipariş, ürün ve müşteri listelerinde, depo personeli stok listesi ve kritik stok sayfalarında gezinir (bekleme 1-3 sn). Kullanıcıların yarısı yönetici, yarısı depo personelidir. 50 ve 100 sanal kullanıcıyla 5'er dakika koşuldu. Sunucu aynı makinede, 4 worker ile `erp_deney2` (Olist) veritabanında çalıştı (bkz. `ortam-yuk.txt`). Ayrıntılar `yuk-ozet.txt`, ham veriler `yuk-50_*.csv` ve `yuk-100_*.csv` dosyalarındadır.

| Kullanıcı | İstek | İstek/sn | Hata oranı | p50 (ms) | p95 (ms) | p99 (ms) | En yavaş uç nokta, p95 (ms) |
|---:|---:|---:|---:|---:|---:|---:|---|
| 50 | 13.572 | 45,4 | %0 | 26 | 62 | 78 | Stok özeti ve bekleyen siparişler, 68 |
| 100 | 26.398 | 88,4 | %0 | 50 | 100 | 190 | Bekleyen siparişler, 120 |

- Gereksinim belgesindeki hedefler (madde 3.3.3) karşılanıyor: liste ekranlarında p95 < 2 sn, dashboard'da p95 < 3 sn, en az 20 eşzamanlı kullanıcı. 100 kullanıcıda bile her uç noktanın p95'i hedefin yaklaşık 1/15'i; hiç hata yok.
- Kullanıcı sayısı iki katına çıkınca istek hızı da iki katına çıktı (45 → 88 istek/sn), p95 ise 62 ms'den 100 ms'ye yükseldi; sistem bu yükte doymadı.
- Sınırlar: Senaryo yalnızca okuma isteklerinden oluşuyor; sipariş onayı gibi yazma yükü Deney 1'de ölçüldü. İstemci ve sunucu aynı makinede ve veritabanı sıcak önbellekte.

## Geçerlilik tehditleri

Deney 1:
- Yük üreten istemci ile sunucu (backend, PostgreSQL) aynı makinede çalıştı (Windows + Docker Desktop). İstemci ve sunucu aynı işlemciyi paylaştığından mutlak süreler üretim ortamına genellenemez; stratejiler arasındaki göreli karşılaştırma daha güvenilirdir.
- Isınma koşusu yapılmadı. İlk ölçülen koşulun (none) ilk koşuları belirgin biçimde yavaştır; etkisi yukarıdaki duyarlılık analiziyle sınanmıştır. İkinci ölçüm (`deney1-v2.csv`) için `deney1.py` her koşulun başına 2 ısınma koşusu ekler.
- Stratejiler ve N düzeyleri sabit sırada (none → pessimistic → optimistic; her birinde 10 → 50 → 100) ve rastgeleleştirilmeden çalıştırıldı. Zamana bağlı etkiler (ısınma, arka plan yükü) strateji etkisiyle karışabilir. İkinci ölçümde koşul sırası tohumlu olarak rastgeledir (tohum CSV'de).
- Her koşu yeni ürün ve siparişler oluşturur; veritabanı koşular boyunca büyür ve sonraki koşullar daha büyük tablolar üzerinde ölçülür.
- Tek parametre seti kullanıldı: stok oranı 0,5, 4 worker, worker başına havuz 10 + 12. Havuz boyutu, ilk denemede (`deney1-havuz15-yarim.csv`, 5 + 10) N=100'de görülen bağlantı havuzu tükenmesini önlemek için seçildi. Sonuçların farklı stok oranı, worker sayısı ya da havuz boyutunda aynı kalacağı sınanmadı.
- İstek düzeyinde süre saklanmadığından yalnızca koşu özetleri vardır; p95 formülü N=10'da maksimuma eşittir ve başarılı onaylara özgü süre ya da verim hesaplanamaz.

Deney 2:
- Yalnızca sıcak önbellek ölçüldü (tüm ölçümlerde `shared_read` = 0); soğuk önbellekte, diskten okuma gerektiğinde fark farklı olabilir.
- Ölçülen SQL, uygulamanın ORM'inin ürettiği sorgunun sadeleştirilmiş bir karşılığıdır; ORM sorgusunun kendisi değildir. Ölçüm aracı artık varsayılan olarak uç noktaların servis katmanından yakalanan ORM sorgularını ölçer (`--queries uc-nokta`; sonuçlar `deney2-v2.csv`, sorgu metinleri `deney2-sorgular.sql`); bu tablo `--queries elle` ile yeniden üretilebilir.
- Süre `EXPLAIN ANALYZE` planlama + yürütme süresidir; ağ, uygulama ve serileştirme dahil uçtan uca HTTP yanıt süresi değildir.
- Tek parametre seti kullanıldı (verideki son tarihe göre seçilen tarih aralıkları, tek müşteri, tek ürün). Aralıkların kapsadığı kayıt sayıları yukarıdaki tabloda; özellikle "bu ay" penceresi yalnızca 1 sipariş içeriyor. Farklı genişlikte aralıklarla (ör. dolu bir ay) tekrar, hızlanmanın aralık genişliğine bağlılığını daha iyi gösterir.
- İndeksli koşul her zaman önce ölçüldü; sıra etkisi dışlanamaz.
- Ölçüm aracı tarih aralıklarını verideki son sipariş tarihine göre seçiyor. Veritabanında Olist dışında yakın tarihli birkaç kayıt bile varsa, aralıklar neredeyse boşalır ve hızlanma yanlış ölçülür; ilk ölçümde bu oldu. Bu ölçüm, yalnızca seed ve Olist verisi içeren ayrı bir veritabanında, başka yük yokken yapıldı.
