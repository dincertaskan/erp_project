# Oturum planı (Deney 3, SUS)

## Davet mesajı

> Merhaba, YM 491 dersinde geliştirdiğimiz Akıllı ERP web uygulamasının kullanılabilirliğini ölçüyoruz. 15–20 dakikalık bir oturumda uygulamada birkaç görev yapıp 10 soruluk kısa bir anket dolduracaksınız. Değerlendirilen siz değil, uygulama; adınız ya da kişisel bir bilginiz kaydedilmiyor, ses veya görüntü kaydı alınmıyor. 16 Aralık Çarşamba 14:00–16:00, 17 Aralık Perşembe 10:00–12:00 veya 18 Aralık Cuma 14:00–16:00 aralığında 30 dakikalık bir zaman ayırabilir misiniz? Uygun olduğunuz saati yazmanız yeterli.

## Takvim

Her gün 4 oturum, her biri 30 dakika (yaklaşık 20 dakika oturum, 10 dakika hazırlık). Rol dağılımı en az 4 müşteri, 3 depo personeli, 3 yönetici olacak şekilde planlandı; boş kalan oturuma gelen katılımcının rolü buna göre seçilir.

| Tarih | Saat | Katılımcı kodu | Rol | Oturumu yöneten | Durum |
|---|---|---|---|---|---|
| 16.12.2026 Çarşamba | 14:00–14:30 | K01 | Müşteri | ____ | Planlandı |
| 16.12.2026 Çarşamba | 14:30–15:00 | K02 | Depo personeli | ____ | Planlandı |
| 16.12.2026 Çarşamba | 15:00–15:30 | K03 | Yönetici | ____ | Planlandı |
| 16.12.2026 Çarşamba | 15:30–16:00 | K04 | Müşteri | ____ | Planlandı |
| 17.12.2026 Perşembe | 10:00–10:30 | K05 | Müşteri | ____ | Planlandı |
| 17.12.2026 Perşembe | 10:30–11:00 | K06 | Depo personeli | ____ | Planlandı |
| 17.12.2026 Perşembe | 11:00–11:30 | K07 | Yönetici | ____ | Planlandı |
| 17.12.2026 Perşembe | 11:30–12:00 | K08 | Müşteri | ____ | Planlandı |
| 18.12.2026 Cuma | 14:00–14:30 | K09 | Müşteri | ____ | Planlandı |
| 18.12.2026 Cuma | 14:30–15:00 | K10 | Depo personeli | ____ | Planlandı |
| 18.12.2026 Cuma | 15:00–15:30 | K11 | Yönetici | ____ | Planlandı |
| 18.12.2026 Cuma | 15:30–16:00 | K12 | Müşteri | ____ | Planlandı |

Durum değerleri: Planlandı / Tamamlandı / Gelmedi / Yarıda kaldı.

## Her oturumda

1. Demo verisini temiz hale getirin (`scripts/demo-sifirla.sh --yes`, demo sıfırlama komutu birleştiyse; değilse README'deki seed adımları).
2. Yönetici oturumlarından önce biri stoğu yeten, biri yetmeyen iki "Onay Bekliyor" sipariş hazırlayın (görev Y1 ve Y2).
3. Katılımcıya kodunu verin, `onam.md`'yi okutun ve onayını alın.
4. Rolüne göre görevleri `gorevler.md`'den sırayla okuyun. İpucu vermeyin; 5 dakikayı aşan görev "tamamlanmadı" sayılır. Her görev için tamamlandı mı, süre (saniye) ve kısa not yazın.
5. SUS-TR formunu doldurtun (Google Forms, katılımcı kodu ve rolle).
6. Yanıtları `experiments/results/sus.csv` dosyasına bir satır olarak ekleyin (başlıklar `yanitlar-sablon.csv` ile aynı).
7. Bu tablodaki durumu güncelleyin.

Bütün oturumlar bitince: `python experiments/sus/sus_score.py experiments/results/sus.csv`.
