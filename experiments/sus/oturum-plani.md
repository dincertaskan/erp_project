# Oturum planı (Deney 3, SUS)

## Davet mesajı

> Merhaba, YM 491 dersinde geliştirdiğimiz Akıllı ERP web uygulamasının kullanılabilirliğini ölçüyoruz. 15–20 dakikalık bir oturumda uygulamada birkaç görev yapıp kısa bir anket (10 ifade) dolduracaksınız. Değerlendirilen siz değil, uygulama; adınız ya da kişisel bir bilginiz kaydedilmiyor, ses veya görüntü kaydı alınmıyor. 16 Aralık Çarşamba 14:00–16:00, 17 Aralık Perşembe 10:00–12:00 veya 18 Aralık Cuma 14:00–16:00 aralığında 30 dakikalık bir zaman ayırabilir misiniz? Uygun olduğunuz saati yazmanız yeterli.

## Takvim

Her gün 4 oturum, her biri 30 dakika (yaklaşık 20 dakika oturum, 10 dakika hazırlık). Bir görev 5 dakikada durdurulur. En kötü durumda müşteri oturumu (6 görev × 5 dakika, onam ve anketle birlikte) 35 dakikaya uzayabilir; bu durumda sonraki oturum birkaç dakika gecikmeli başlar, sonraki katılımcıya bu olasılığı önceden söyleyin. Rol dağılımı en az 4 müşteri, 3 depo personeli, 3 yönetici olacak şekilde planlandı; boş kalan oturuma gelen katılımcının rolü buna göre seçilir.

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

1. Demo verisini temiz hale getirin (depo kökünden, `docker compose` çalışırken):
   - **Tercih edilen (PR #124 birleştiyse):** `scripts/demo-sifirla.sh --yes erp` (Windows'ta `scripts/demo-sifirla.ps1`). Veritabanı adını açıkça yazın. Komut arka ucu durdurur, veritabanını silip `demo/demo.dump` dökümünden yeniden oluşturur ve arka ucu yeniden başlatır. Döküm yoksa göçleri ve `python -m app.seed --with-orders` komutunu çalıştırır (`SEED_PASSWORD` ortamda tanımlı olmalı). Döküm, oturumlardan önce temiz seed verisiyle `scripts/demo-hazirla.sh erp` ile bir kez alınır.
   - **PR #124 birleşmediyse:** ⚠️ Bu adımlar `erp` veritabanındaki **her şeyi siler**. Saklamak istediğiniz veri varsa (ör. deney verisi), oturumları ayrı bir bilgisayarda ya da önce `docker compose exec -T db pg_dump -U erp -Fc erp > yedek.dump` ile döküm alarak yapın. Seed betiği var olan kayıtları atlar, önceki oturumun değişikliklerini geri almaz; bu yüzden önce veritabanı silinip yeniden oluşturulur, sonra README'deki seed komutu `--with-orders` ile çalıştırılır:

     ```bash
     docker compose stop backend
     docker compose exec -T db dropdb -U erp --force erp
     docker compose exec -T db createdb -U erp erp
     docker compose start backend          # açılırken göçleri uygular (RUN_MIGRATIONS=1)
     # http://localhost:8000/health yanıt verince:
     docker compose exec -e SEED_PASSWORD=<demo şifresi> backend python -m app.seed --with-orders
     ```

     Boş veritabanında `--cleanup-pilot` gerekmez; yalnızca sıfırlanmamış, Deney 1 pilotu çalıştırılmış bir veritabanında seed'e eklenir.
   - Depo görevi D4 için "Hazırlanıyor" durumunda en az bir sipariş gerekir. `--with-orders` iki tane ekler ("[Demo] Depo paketleme aşamasında", "[Demo] Kargoya hazır"); sıfırlamadan sonra "Siparişler" sayfasında kontrol edin.
2. Yönetici oturumlarından önce `gorevler.md`'deki "Oturum öncesi hazırlık" adımlarını uygulayın (görev Y1 ve Y2 için biri stoğu yeten, biri yetmeyen iki "Onay Bekliyor" sipariş).
3. Katılımcıya kodunu verin, `onam.md`'yi okutun ve onayını alın.
4. Rolüne göre görevleri `gorevler.md`'den sırayla okuyun. İpucu vermeyin; 5 dakikayı aşan görev "tamamlanmadı" sayılır. Her görev için tamamlandı mı, süre (saniye) ve kısa not yazın.
5. SUS-TR formunu doldurtun (Google Forms, katılımcı kodu ve rolle).
6. Yanıtları `experiments/results/sus.csv` dosyasına bir satır olarak ekleyin (başlıklar `yanitlar-sablon.csv` ile aynı).
7. Bu tablodaki durumu güncelleyin.

Bütün oturumlar bitince: `python experiments/sus/sus_score.py experiments/results/sus.csv`.
