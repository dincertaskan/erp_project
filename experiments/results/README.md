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

## Deney 3 (SUS)

Materyaller `experiments/sus/` klasöründedir (görevler, SUS formu, onam metni, yanıt şablonu ve puanlama betiği). Oturumlar henüz yapılmamıştır; sonuçlar `results/sus.csv` olarak eklenecektir. Planlanan katılımcı sayısı yaklaşık 10'dur; bu örneklemle 68 eşiğine karşı tek örneklem t-testinin gücü sınırlıdır. Bu nedenle sonuç, ortalama SUS puanı ve %95 güven aralığıyla raporlanacak; t-testi yalnızca ek bilgi olarak verilecektir.

## Genel yük testi (Locust)

`locustfile.py` genel yük testi senaryosudur. Henüz ölçüm raporlanmamıştır; 50 ve 100 kullanıcıyla 5'er dakikalık koşu ve özet için `yuk_testi.py` ve `analyze_yuk.py` hazırdır (bkz. `experiments/README.md`). Sonuçlar `yuk-50_*.csv`, `yuk-100_*.csv` ve `yuk-ozet.txt` olarak eklenecektir.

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
