# Deney 3: Kullanılabilirlik (SUS)

Bu klasör kullanılabilirlik oturumlarının materyallerini içerir:

- `gorevler.md`: rollere göre görev senaryoları ve gözlem formu
- `sus-formu.md`: 10 maddelik SUS-TR formu (Demirkol ve Şeneler, 2018)
- `google-forms-kurulumu.md`: formun Google Forms'ta kurulumu
- `oturum-plani.md`: davet mesajı, oturum takvimi ve oturum adımları
- `onam.md`: katılımcı bilgilendirme ve onam metni
- `yanitlar-sablon.csv`: yanıtların toplanacağı tablo şablonu; `gorevler.md`'deki her görev (M1–M6, D1–D4, Y1–Y4) için `task_<no>_done` ve `task_<no>_seconds` sütunları vardır, her katılımcı yalnızca kendi rolünün görev sütunlarını doldurur
- `sus_score.py`: SUS puanlarını hesaplar; ortalama için %95 güven aralığı verir ve 68 eşiğine karşı tek örneklem t-testi uygular

## Akış

1. En az 10 katılımcı (öneri: 4 müşteri, 3 depo personeli, 3 yönetici). Gerçek kişisel veri girilmez; katılımcılar demo hesaplarla ya da oturum için açılan hesaplarla çalışır.
2. Onam metni okunur ve onay alınır.
3. Katılımcı rolüne ait görevleri sırayla yapar. Gözlemci her görev için tamamlandı mı (evet/hayır), süre (saniye) ve notları `yanitlar-sablon.csv` biçiminde kaydeder. Katılımcıya ipucu verilmez; 5 dakikayı aşan görev "tamamlanmadı" sayılır.
4. Görevlerden sonra SUS formu doldurulur.
5. Yanıtlar CSV'ye aktarılıp puanlanır:

```bash
python experiments/sus/sus_score.py experiments/results/sus.csv
```

Yanıtlar tek dosyada, `experiments/results/sus.csv` içinde toplanır (başlıklar `yanitlar-sablon.csv` ile aynı).

## Başarı ölçütleri (H3)

H3: Sistemin SUS puanı, ortalama kabul edilen 68 puanın üzerindedir. Değerlendirme ölçütleri:

- Ortalama SUS puanı 68'in üzerinde; ortalama %95 güven aralığıyla birlikte raporlanır (68'e karşı t-testi yalnızca ek bilgidir).
- En az 10 katılımcı (n ≥ 10), SUS formunu eksiksiz dolduran katılımcılar sayılır.
- Görev tamamlama oranı %90'ın üzerinde.

Görev tamamlama oranı = tamamlanan görev sayısı / denenen görev sayısı. Her rol için (yalnızca o rolün görevleri) ve tüm katılımcılar için ayrı hesaplanır. 5 dakikayı aşıp durdurulan görev denenmiş ama tamamlanmamış sayılır; katılımcının hiç başlamadığı görev (ör. oturumdan ayrılırsa) paydaya girmez. `sus_score.py` görev başına oranı verir; rol ve genel oran `task_<no>_done` sütunlarındaki "evet" sayısının dolu hücre sayısına bölünmesiyle bulunur.

## Notlar

- SUS puanı: tek numaralı maddelerde (yanıt − 1), çift numaralı maddelerde (5 − yanıt); toplam × 2,5 (0–100).
- Maddeler yayımlanmış Türkçe uyarlama SUS-TR'den alınır (Demirkol ve Şeneler, 2018; kaynak `sus-formu.md`'de).
- Yaklaşık 10 katılımcıyla 68 eşiğine karşı t-testinin gücü sınırlıdır; sonuç ortalama ve %95 güven aralığıyla raporlanır.
- `onam.md`'deki iletişim e-postası oturumlardan önce doldurulmalıdır.
- Etik kurul gerekliliği danışmana sorulmalıdır. Katılımcı adları sonuç dosyalarına yazılmaz; yalnızca K01, K02 gibi kodlar kullanılır.
