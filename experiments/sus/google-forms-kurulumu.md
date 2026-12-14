# Google Forms kurulumu (SUS-TR)

Form başlığı: "Akıllı ERP – Kullanılabilirlik Anketi (SUS-TR)". Ayarlar: e-posta toplama kapalı, oturum açma zorunlu değil, yanıt düzenleme kapalı, "Yanıtları 1 ile sınırla" kapalı (aynı cihazda birden çok katılımcı doldurur).

Form açıklaması: "Bu ankette adınız ya da e-posta adresiniz sorulmaz. Her ifade için 1 (Hiç katılmıyorum) ile 5 (Tamamen katılıyorum) arasında bir değer seçin; üzerinde çok düşünmeden ilk izleniminizi işaretleyin."

| Sıra | Alan | Soru türü | Ayarlar |
|---|---|---|---|
| 1 | Katılımcı kodu | Kısa yanıt | Zorunlu. Yanıt doğrulama: Normal ifade, "Eşleşir", `^K\d{2}$`; hata metni: "Kodu K01 biçiminde yazın." |
| 2 | Rol | Çoktan seçmeli | Zorunlu. Seçenekler: Müşteri, Depo personeli, Yönetici |
| 3–12 | SUS-TR madde 1–10 (her madde ayrı soru) | Doğrusal ölçek | Zorunlu. Aralık 1–5; 1 etiketi "Hiç katılmıyorum", 5 etiketi "Tamamen katılıyorum". Soru metni `sus-formu.md`'deki tablodan aynen. |

Sıralama: maddeler 1'den 10'a sabit sırada; "Soru sırasını karıştır" kapalı.

Yanıtların aktarılması: Yanıtlar → E-Tablolar'a bağla → CSV olarak indir. Sütunları `yanitlar-sablon.csv` başlıklarına göre eşleyin: katılımcı kodu → `participant`, rol → `role` (müşteri → `musteri`, depo personeli → `depo`, yönetici → `yonetici`), madde 1–10 → `q1`…`q10`. Görev sütunları (`task_*`) gözlem formundan doldurulur. Zaman damgası sütunu aktarılmaz.
