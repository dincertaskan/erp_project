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

Seri `erp_deney2` veritabanından, eksik son haftalar atılarak üretilmiştir (102 hafta, 05.09.2016–13.08.2018). Son 12 hafta (28.05–13.08.2018) test, ondan önceki 12 hafta kalibrasyon, öncesi eğitim dönemidir; zaman sırası bozulmaz. Her test başlangıcından 4 hafta ileri tahmin yapılır (kayan pencere, 9 başlangıç x 4 ufuk x 74 kategori = 2.664 gözlem). Dört model aynı test döneminde karşılaştırılmıştır (`seed=42`, Chronos-2 model sürümü sabit):

| Model | MAE | sMAPE (%) | Pinball q10 | Pinball q50 | Pinball q90 | Ortalama Pinball |
|---|---:|---:|---:|---:|---:|---:|
| Chronos-2 (Zero-Shot) | 6,5290 | 83,98 | 1,3352 | 3,2645 | 1,7014 | 2,1004 |
| Hareketli Ortalama (4H) | 6,6809 | 59,04 | 1,6048 | 3,3405 | 1,8080 | 2,2511 |
| LightGBM (Kantil) | 6,6782 | 83,41 | 1,3969 | 3,3391 | 2,0179 | 2,2513 |
| Geçen Haftanın Aynısı | 7,8029 | 61,16 | 1,6814 | 3,9015 | 2,3004 | 2,6278 |

- Chronos-2 bütün ölçütlerde (sMAPE hariç) en iyisidir. LightGBM ile 4 haftalık hareketli ortalama ortalama pinball kaybında başa baştır; LightGBM alt kantilde (q10), hareketli ortalama üst kantilde (q90) daha iyidir.
- **sMAPE neden ters sıralama veriyor:** Gerçek değer 0 iken 0'dan büyük her tahmin, ne kadar küçük olursa olsun, %200 ceza alır. Test döneminde gözlemlerin %22'si sıfırdır (bütün seride %42). Chronos-2 ve LightGBM bu haftalarda küçük pozitif değerler tahmin ettiği için sıfır haftalarda sMAPE'leri %186 ve %192'dir; referanslar çoğunlukla tam 0 tahmin eder (%52 ve %95). Yalnızca satış olan haftalarda sMAPE: hareketli ortalama %49,0, LightGBM %52,8, Chronos-2 %55,2, geçen haftanın aynısı %63,7. Bu yüzden model seçimi MAE ve pinball kaybına göre yapılır; sMAPE yalnızca bilgi olarak verilir.
- Eksik son haftalar atılmadan önceki ilk ölçümde (105 hafta) bütün hatalar daha yüksekti (ör. Chronos-2 MAE 8,59); test döneminin son iki haftası veri bitişinin kalıntısıydı.

Çalıştırma (`series.parquet` hazır olmalıdır):

`python -m nbconvert --to notebook --execute --inplace experiments/forecast/forecast_experiment.ipynb`

Not defteri `experiment.py`'yi çağırır; `predictions.parquet` (Git'e eklenmez) ve `metrics_summary.csv` dosyalarını yazar. Chronos-2 modeli ilk çalıştırmada Hugging Face'ten indirilir.

## PBI-43 / PBI-44: Aralık kapsamı ve envanter politikası

`inventory_sim.py` ve `inventory_policy.ipynb`; kurulum, sonuçlar ve bulgular `experiments/results/README.md` (Deney 4) dosyasındadır.
## macOS üzerinde tahmin deneyini çalıştırma

LightGBM için OpenMP kütüphanesi gerekebilir:

    brew install libomp

Chronos-2 aşamasında işlem takılırsa iş parçacıkları
sınırlandırılarak deney çalıştırılabilir:

    OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python -u experiments/forecast/experiment.py

Bu yöntem Apple M1 üzerinde başarıyla denenmiştir.