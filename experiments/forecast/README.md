# Kategori Bazında Haftalık Satış Serisi

## Amaç

ARA-82 (PBI-41) kapsamında talep tahmini deneylerinde kullanılacak kategori bazında haftalık satış veri setinin hazırlanması amaçlanmıştır.

## Veri Hazırlama Yöntemi

- Olist ve uygulama kaynaklı siparişler aynı veritabanından alınır.
- İptal edilen ve onay bekleyen siparişler kapsam dışında bırakılır.
- Satış miktarları kategori ve hafta bazında gruplanır.
- Haftanın başlangıcı pazartesi, zaman dilimi UTC olarak belirlenmiştir.
- Satış kaydı bulunmayan haftalar sıfır ile doldurulur.
- Hazırlanan veri seti `series.parquet` dosyasına kaydedilir.

## Veri Seti Şeması

| Alan | Açıklama |
|---|---|
| category_id | Kategori kimliği |
| category_name | Kategori adı |
| week | Haftanın başlangıç tarihi |
| quantity | Haftalık satış adedi |
| requested_quantity | O hafta stoksuz ürünlere bırakılan "Stoğa gelince haber ver" talebi adedi |

## Deney Sonuçları

| Ölçüt | Sonuç |
|---|---:|
| Kategori / seri sayısı | 74 |
| Hafta sayısı | 102 |
| Toplam gözlem | 7.548 |
| Toplam satış adedi | 110.733 |
| Sıfır satışlı hafta oranı | %41,80 |
| Başlangıç tarihi | 05.09.2016 |
| Bitiş tarihi | 13.08.2018 |

Değerler `erp_deney2` veritabanından (yalnızca Olist, orijinal tarihler), eksik son haftalar atıldıktan sonra alınmıştır. Atılmadan önce seri 105 hafta, 112.101 adetti ve 03.09.2018'de bitiyordu.

## Çalıştırma

Proje kök dizininde deney bağımlılıkları yüklenir:

`python -m pip install -r experiments/requirements.txt`

Docker servisleri çalışır durumda olmalı ve Olist veri aktarımı tamamlanmış olmalıdır.

Veri setini oluşturmak için:

`python experiments/forecast/build_series.py`

İsteğe bağlı: `--database <ad>` başka bir veritabanını okur (varsayılan `db` servisinin `POSTGRES_DB` değeri), `--output <yol>` çıktı dosyasını değiştirir, `--keep-incomplete` sondaki eksik haftaları atmaz (bkz. Eksik son haftalar).

Olist ve uygulama siparişleri aynı seride ancak tarihleri örtüşüyorsa anlamlıdır. Olist verisi orijinal tarihleriyle (2016-2018) aktarılmışsa ve veritabanında bugünkü uygulama siparişleri de varsa seri 10 yıla yayılır ve neredeyse tamamı sıfır olur. Betik, hiçbir kategoride satış olmayan 26 haftadan uzun bir ara bulursa durur. Bu durumda Olist verisini `--shift-to-today` ile aktarılmış bir veritabanı kullanılmalıdır; bilerek devam etmek için `--allow-gap` verilir.

| Veritabanı | Seri | Hafta | Gözlem | Satış adedi | Sıfır oranı | En uzun boş ara | Atılan son haftalar |
|---|---:|---:|---:|---:|---:|---:|---|
| Yalnızca Olist, orijinal tarihler | 74 | 102 | 7.548 | 110.733 | %41,80 | 9 hafta | 20.08, 27.08, 03.09.2018 |
| Olist `--shift-to-today` + uygulama siparişleri | 76 | 103 | 7.828 | 111.260 | %43,79 | 10 hafta | 16.11, 23.11.2026 |

### Eksik son haftalar

Veri bir haftanın ortasında biter ya da bitişe doğru seyrelir. Olist'te son siparişler Ağustos 2018 sonunda azalır; bütün kategorilerin haftalık toplamı 13.08 haftasında 2.043, 20.08'de 1.218, 27.08'de 149, 03.09'da 1 adettir. Günlük sipariş sayısı 20.08 haftasının başında ~240 iken hafta sonunda ~70'e iner; bu düşüş gerçek talep değil, veri setinin kesildiği yerdir. Bu haftalar test dönemine girerse düşük tahmin eden model haksız avantaj kazanır.

`build_series.py`, seriyi kaydetmeden önce sondaki eksik haftaları atar ve hangilerini attığını yazar (`data_end`, `drop_incomplete_weeks`). Kurallar yalnızca serinin sonuna bakar; seri ortasındaki düşüşlere dokunulmaz:

1. **Verinin bittiği gün:** Günlük sipariş sayıları takvime tamamlanır (siparişsiz gün 0). Sondaki gün, önceki 28 günün medyanının yarısından az siparişe sahipse veri bitişinin kalıntısı sayılır ve atılır; son gün eşiği geçene kadar tekrarlanır.
2. **Tarih kuralı:** Bitişi (pazartesi + 7 gün) verinin bittiği günden sonra olan hafta tam gözlenmemiştir ve atılır. Canlı veride içinde bulunulan hafta da bu kuralla düşer.
3. **Oran kuralı:** Son haftanın bütün kategorilerdeki toplamı önceki 8 haftanın medyanının yarısından azsa hafta atılır; son hafta eşiği geçene kadar tekrarlanır.
4. Kurallar 4 haftadan fazlasını atmak isterse betik durur; veri kontrol edilmelidir.

Olist'te verinin bittiği gün 23.08.2018 çıkar (24.08'de 106 sipariş, önceki 28 günün medyanı ~250). Bu yüzden 20.08, 27.08 ve 03.09 haftaları atılır, seri 13.08 haftasıyla biter. Yalnızca haftalık oran kuralı kullanılsaydı 20.08 haftası kalırdı: toplamı (1.218) önceki 8 haftanın medyanının (1.873) %65'idir. Seri ortasında da bu düzeyde gerçek düşüşler var (25.12.2017 %62, 21.05.2018 %58, 09.07.2018 %67). Haftalık eşiği yükseltmek bu tür düşüşleri de atardı; bu yüzden veri bitişi günlük sayılarla belirlenir, haftalık eşik %50'de kalır. Tarihleri kaydırılmış veritabanında (`--shift-to-today`) aynı kurallar 16.11 ve 23.11.2026 haftalarını atar. Bütün haftaları tutmak için `--keep-incomplete` verilir.

Testleri çalıştırmak için:

`python -m unittest discover -s experiments/forecast -p "test_*.py" -v`

Veri hazırlama ve tahmin deneyinin otomatik testleri bu komutla çalışır.

## Kaçırılan talep (sansürlü talep)

Ürün stoksuzken satış sıfır görünür, ama müşteri almak istediği hâlde alamamış olabilir; bu durumda gözlenen satış gerçek talebin altındadır (sansürlü talep). Mağazada stoksuz ürün sayfasındaki "Stoğa gelince haber ver" talepleri `demand_requests` tablosunda tutulur ve seriye `requested_quantity` sütunu olarak eklenir. Satış sütunu değiştirilmez; böylece tahmin deneyinde iki seçenek karşılaştırılabilir:

- Yalnızca satış (`quantity`): sansürlü haftalar talebi olduğundan düşük gösterir.
- Satış + talep (`quantity + requested_quantity`) ya da talebin ayrı bir girdi olarak kullanılması.

Olist verisinde bu kayıt yoktur; sütun yalnızca uygulama kullanıldıkça dolar. Bu yüzden ilk deneyde etkisi sınırlı kalır ve final raporunda bir sınırlama olarak tartışılır. Satışı hiç olmayan kategorilerin talepleri seride yer almaz; betik bu adedi ayrıca yazar.

## Sınırlamalar

- İlk veri seti yalnızca Olist siparişlerinden oluşmaktadır. Sorgu uygulama kaynaklı siparişleri de desteklemektedir.
- Sıfır satışlı haftalar her zaman sıfır talep anlamına gelmez.
- Bütün kategoriler ortak tarih aralığına tamamlanmıştır. Kategorilerin ilk satışından önceki sıfır değerler seyreklik oranını etkileyebilir.
- Olist verisinin orijinal tarihleri korunmuştur.

## Veri Lisansı

Olist Brazilian E-Commerce Public Dataset, CC BY-NC-SA 4.0 lisansına tabidir. Üretilen Parquet dosyası Git deposuna eklenmez. Veri hazırlama kodu ve yeniden üretim adımları paylaşılır.

Kaynak: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
## Entegrasyon Doğrulaması

- İlk satış toplamı: 112.101 adet.
- 2 adetlik uygulama siparişi onaylandı: 112.103 adet.
- Sipariş iptal edildi: 112.101 adet.
- Her iki sipariş kaynağının desteklendiği ve iptal edilen
  siparişlerin dışarıda bırakıldığı doğrulandı.

Olist ve güncel uygulama siparişleri arasındaki tarih farkı,
ortak haftalık zaman aralığını genişleterek seyreklik oranını
artırabilir.

## PBI-42: Talep Tahmini Deneyi

Aynı test döneminde (son 12 hafta, 4 hafta ileri kayan pencere) dört model karşılaştırılmıştır (`seed=42`):

| Model | MAE | sMAPE (%) | Pinball q10 | Pinball q50 | Pinball q90 | Ortalama Pinball |
|---|---:|---:|---:|---:|---:|---:|
| Chronos-2 (Zero-Shot) | 8,5884 | 92,50 | 2,2568 | 4,2942 | 1,9915 | 2,8475 |
| LightGBM (Kantil) | 9,0931 | 92,95 | 2,1623 | 4,5465 | 2,3940 | 3,0343 |
| Hareketli Ortalama (4H) | 9,0364 | 69,66 | 2,9553 | 4,5182 | 2,2238 | 3,2324 |
| Geçen Haftanın Aynısı | 10,0905 | 68,19 | 3,5762 | 5,0452 | 2,4395 | 3,6870 |

Çalıştırma: `python -m nbconvert --to notebook --execute --inplace experiments/forecast/forecast_experiment.ipynb`
