# Gereksinim Analiz Belgesi 1.1: değişiklik listesi

## Amaç ve kullanım

Talimat'ın (YM491-INST-001) 32. adımı, 12. haftada "GAB'ın son sürüme güncellenmesi"ni ister. GAB 1.0 (20.10.2026) ekibin elinde Word ve PDF olarak durur; kaynak dosya depoda yoktur. Bu dosya, 1.0'dan 1.1'e geçerken Word belgesinde yapılacak değişikliklerin listesidir. Değişiklikler 1. dönem sonunda `dev` dalındaki duruma (commit `2fe2959`, 14.12.2026) göre hazırlanmıştır.

Ekip değişiklikleri şöyle uygular:

1. Word belgesinin bir kopyası "Akilli_ERP_Gereksinim_Analiz_Belgesi_v1.1" adıyla açılır.
2. Aşağıdaki maddeler sırayla uygulanır. "Yeni metin" bölümleri belgeye aynen yapıştırılır; tablo satırları GAB'daki ilgili tabloya eklenir. "Eski metin" yalnızca yeri bulmak için verilmiştir.
3. "Değişti" türündeki maddelerde eski metin silinip yeni metin yazılır. "Yeni" türündeki maddeler belirtilen yere eklenir. "Durum güncellemesi" maddeleri gereksinimin kendisini değiştirmez; gereksinimin altına not olarak eklenir.
4. İçindekiler tablosu ve sayfa numaraları en sonda Word'de güncellenir.
5. Belge PDF'e aktarılır ve teslim klasörüne konur.

Kanıt sütunundaki dosya yolları depo köküne göredir. "#" ile başlayan numaralar GitHub'daki birleştirilmiş PR numaralarıdır. PR'sız birleştirilen işler için commit verilmiştir.

Revizyon Geçmişi tablosuna eklenecek satır:

| Sürüm | Tarih | Yazar | Açıklama |
|---|---|---|---|
| 1.1 | 14.12.2026 | ____ (hazırlayan) | 1. dönem sonu güncellemesi. 1. dönemde eklenen özellikler FR-26 – FR-40 olarak eklendi; değişen kararlar, FR-20 – FR-25'in güncel durumu, ölçülen işlevsel olmayan değerler, yeni senaryolar, kullanım durumları, nesne ve dinamik model ile sözlük güncellendi. Ürün adı Amberp oldu. |

## Değişikliklerin özeti

| No | GAB bölümü / madde | Tür | Konu |
|---|---|---|---|
| D-01 | Kapak | Değişti | Sürüm 1.1 |
| D-02 | Revizyon Geçmişi | Yeni | 1.1 satırı |
| D-03 | 1.2 Sistemin Kapsamı | Değişti | 1. dönemde eklenen işler kapsama alındı |
| D-04 | 1.4 Tanımlar ve Kısaltmalar | Yeni | PBI, PR, CI, SUS, OWASP, KVKK |
| D-05 | 3.1 Genel Bakış (aktör tablosu) | Değişti | Rollerin sorumlulukları |
| D-06 | 3.2 giriş paragrafı | Değişti | "1. dönemde eklendi" önceliği |
| D-07 | FR-01 | Değişti | Davet kodu, kayıt hız sınırı |
| D-08 | FR-02 | Değişti | Giriş denemesi sınırı, tüm oturumların kapanması |
| D-09 | FR-04 | Değişti | Rol atama kuralları |
| D-10 | FR-06 | Değişti | SKU önerisi, başlangıç stoğu, varsayılan tedarikçi |
| D-11 | FR-10 | Değişti | Kritik stok tanımı, dinamik yeniden sipariş noktası |
| D-12 | FR-14 | Değişti | Onayda stok düşme kararının sonuçları |
| D-13 | FR-19 | Değişti | Olist kayıtları salt okunur, tarih kaydırma |
| D-14 | FR-01 – FR-19 | Durum güncellemesi | Tümü karşılandı |
| D-15 | FR-20 | Durum güncellemesi | Ön çalışma yapıldı |
| D-16 | FR-21 | Durum güncellemesi | Ön çalışma yapıldı |
| D-17 | FR-22 | Durum güncellemesi | Yapılmadı |
| D-18 | FR-23 | Durum güncellemesi | Yapılmadı |
| D-19 | FR-24 | Durum güncellemesi | Ön çalışma yapıldı |
| D-20 | FR-25 | Durum güncellemesi | Kısmen (uygulama içi bildirim) |
| D-21 | FR-26 | Yeni | Müşteri kartı için davet kodu |
| D-22 | FR-27 | Yeni | İşlem geçmişi (denetim günlüğü) |
| D-23 | FR-28 | Yeni | Kargo takip numarası ve tahmini teslim |
| D-24 | FR-29 | Yeni | Toplama listesi ve toplu kargolama |
| D-25 | FR-30 | Yeni | Stok sayımı |
| D-26 | FR-31 | Yeni | Tedarikçi yönetimi |
| D-27 | FR-32 | Yeni | Satın alma siparişi |
| D-28 | FR-33 | Yeni | Uygulama içi bildirimler |
| D-29 | FR-34 | Yeni | Birlikte alınan ürünler |
| D-30 | FR-35 | Yeni | Stoğa gelince haber ver |
| D-31 | FR-36 | Yeni | Barkod okutma |
| D-32 | FR-37 | Yeni | Stok hareketi anomali tespiti |
| D-33 | FR-38 | Yeni | Haftalık talep tahmini servisi |
| D-34 | FR-39 | Yeni | Stok önerileri |
| D-35 | FR-40 | Yeni | Türkçe soru alan ERP Asistanı |
| D-36 | 3.3.1 Kullanılabilirlik | Değişti | Açık/koyu/sistem tema, dar ekran menüsü |
| D-37 | 3.3.2 Güvenilirlik | Değişti | Kötümser kilit varsayılan, tek stok defteri; ölçüm |
| D-38 | 3.3.3 Performans | Durum güncellemesi | Ölçülen değerler |
| D-39 | 3.3.4 Desteklenebilirlik | Değişti | CI denetimleri ve kapsam eşiği |
| D-40 | 3.3.5 Uygulama | Değişti | Sürümler, uçtan uca test aracı |
| D-41 | 3.3.6 Arayüz | Durum güncellemesi | Tahmin modülüne açılan API |
| D-42 | 3.3.7 Ambalaj | Değişti | Üretim kurulumu, lisans dosyası |
| D-43 | 3.3.8 Yasal | Değişti | Kayıt formunda demo onayı |
| D-44 | 3.4.1 Senaryo 3 | Değişti | Kargoya verirken takip numarası |
| D-45 | 3.4.1 Senaryo 4 | Yeni | Stok sayımı |
| D-46 | 3.4.1 Senaryo 5 | Yeni | Kritik stoktan satın alma ve teslim alma |
| D-47 | 3.4.2 UC-07 | Değişti | Sepet doğrulama alternatif akışı |
| D-48 | 3.4.2 UC-09 | Değişti | Takip numarası ve toplu kargolama |
| D-49 | 3.4.2 kullanım durumu tablosu | Yeni | UC-13 – UC-24 |
| D-50 | 3.4.2 UC-17 ayrıntısı | Yeni | Satın alma siparişini teslim al |
| D-51 | 3.4.3 Nesne Modeli | Değişti | Mevcut sınıflara eklenen nitelikler |
| D-52 | 3.4.3 Nesne Modeli | Yeni | Yeni sınıflar |
| D-53 | 3.4.4 Dinamik Model | Değişti | Kargoya ver satırı |
| D-54 | 3.4.4 Dinamik Model | Yeni | Satın alma siparişi durum tablosu |
| D-55 | 3.4.5 Gezinme Yolları | Değişti | Yeni menü ve ekranlar |
| D-56 | 4. Sözlük | Değişti | Kritik stok, Stok hareketi, Talep tahmini |
| D-57 | 4. Sözlük | Yeni | Yeni terimler |
| D-58 | Kapak ve belge geneli | Değişti | Ürün adı Amberp |

Türlere göre sayılar: Yeni 24, Değişti 25, Durum güncellemesi 9, Kaldırıldı 0 (toplam 58). Kaldırılan gereksinim yoktur; 1.0'daki bütün FR numaraları korunur.

---

## Kapak ve giriş

### D-01 · Kapak · Değişti

- **Eski metin (özet):** "Sürüm 1.0 · Ekim 2026"
- **Yeni metin:**

  > Sürüm 1.1 · Aralık 2026

- **Gerekçe:** Talimat adım 32.
- **Kanıt:** Talimat (YM491-INST-001), adım 32.

### D-02 · Revizyon Geçmişi · Yeni

- **Eski metin (özet):** Tabloda yalnızca "1.0 20.10.2026 Proje ekibi İlk sürüm." satırı var.
- **Yeni metin:** "Amaç ve kullanım" bölümündeki 1.1 satırı tablonun sonuna eklenir.
- **Gerekçe:** Sürüm geçmişinin izlenebilirliği.
- **Kanıt:** Bu dosya.

### D-03 · 1.2 Sistemin Kapsamı · Değişti

- **Eski metin (özet):** "Kapsam dahilinde (1. dönem):" listesi sekiz maddedir; son madde "Açık bir e-ticaret veri setinin demo ve test amacıyla sisteme aktarılması".
- **Yeni metin:** "Kapsam dahilinde (1. dönem)" listesinin sonuna eklenecek maddeler ve listenin altına eklenecek paragraf:

  > • Tedarikçi yönetimi, satın alma siparişleri ve satın alma siparişinin teslim alınarak stoğa işlenmesi (1. dönemde eklendi)
  > • Stok sayımı ve sayım farklarının stoğa işlenmesi (1. dönemde eklendi)
  > • Kargo takip numarası ve tahmini teslim aralığı; toplama listesi ve toplu kargolama (1. dönemde eklendi)
  > • Uygulama içi bildirimler ve yönetim işlemleri için işlem geçmişi (1. dönemde eklendi)
  > • Bitirme projesine ön çalışma olarak: kategori bazlı haftalık talep tahmini, stok önerileri, dinamik yeniden sipariş noktası, stok hareketi anomali tespiti, birlikte alınan ürün önerileri ve stok ile raporlar için Türkçe soru alan ERP Asistanı (1. dönemde eklendi)
  >
  > 1. dönemde eklenen özellikler 3.2'de FR-26 – FR-40 olarak tanımlanmıştır. Bitirme projesi kapsamındaki özelliklerin (FR-20 – FR-25) bu dönemde yapılan ön çalışmaları bu gereksinimlerin tamamını karşılamaz; durumları 3.2'de her gereksinimin altında belirtilmiştir.

  "Kapsam dışında" listesi değişmez. Kargo takip numarası elle girilir; kargo firması entegrasyonu hâlâ kapsam dışıdır.

- **Gerekçe:** Bu işler 1.0'da kapsamda yoktu, dönem içinde eklendi.
- **Kanıt:** #80, #85, #86, #91, #92, #93, #99, #100, #101, #104; `feat/pbi-49` dalının birleştirmeleri (commit `1a09d37` – `e9baa5b`); `docs/teslim/final-raporu.md`, 5.4.

### D-04 · 1.4 Tanımlar ve Kısaltmalar · Yeni

- **Eski metin (özet):** Tablo ERP, GAB, KOBİ, API, REST, JWT, RBAC, CRUD ve SKU'dan oluşur.
- **Yeni metin:** Tablonun sonuna eklenecek satırlar:

  | Terim | Açıklama |
  |---|---|
  | KVKK | 6698 sayılı Kişisel Verilerin Korunması Kanunu |
  | OWASP | Open Worldwide Application Security Project; web uygulaması güvenlik risklerinin listesini (Top 10) yayımlayan kuruluş |
  | SUS | System Usability Scale – Sistem Kullanılabilirlik Ölçeği |
  | CI | Continuous Integration – Sürekli entegrasyon; her değişiklikte testlerin otomatik çalıştırılması |
  | PR | Pull Request – Kod değişikliğinin incelenip ana dala alınması için açılan istek |
  | PBI | Product Backlog Item – Proje panosundaki iş kalemi |

- **Gerekçe:** KVKK, OWASP ve SUS 1.0'da kullanıldığı halde tanımlanmamıştı; PBI ve PR numaraları 1.1'deki kanıtlarda geçer.
- **Kanıt:** GAB 1.0, 1.5 [13], [14], 1.6 ve 3.3.8.

### D-58 · Kapak ve belge geneli · Değişti

- **Eski metin (özet):** Kapakta ve belge boyunca sistemin adı "Akıllı ERP" olarak geçer.
- **Yeni metin:** Kapakta proje adının altına eklenecek satır:

  > Ürün adı: Amberp (proje önerisindeki adıyla Akıllı ERP)

  Belgenin geri kalanında sistemin adı olarak geçen "Akıllı ERP" ifadeleri "Amberp" olur. Onaylı proje önerisinin başlığı ve kaynakçadaki belge adları değişmez.

- **Gerekçe:** Ürün 1. dönem sonunda Amberp adını ve logosunu aldı; arayüz, kılavuz ve teslim belgeleri bu adı kullanır.
- **Kanıt:** `frontend/src/layouts/Logo.tsx`, `frontend/src/hooks/usePageTitle.ts`, `frontend/src/pages/auth/LoginPage.tsx`; `docs/teslim/final-raporu.md` (kapak bilgisi).

---

## 3.1 ve 3.2 İşlevsel gereksinimler

### D-05 · 3.1 Genel Bakış, aktör tablosu · Değişti

- **Eski metin (özet):** Depo Personeli "Stok giriş ve çıkışlarını yapar, stok hareketlerini görüntüler, onaylanmış siparişleri hazırlar ve kargoya verir."
- **Yeni metin:** Aktör tablosunun üç satırı aşağıdakiyle değiştirilir:

  | Aktör | Sorumluluklar |
  |---|---|
  | Yönetici | Kullanıcıları ve rolleri yönetir; ürün, kategori, müşteri ve siparişlerin tamamına erişir; tedarikçileri ve satın alma siparişlerini yönetir; stok önerilerini onaylar, düzeltir ya da reddeder; müşteri kartı için davet kodu üretir; dashboard, raporlar ve işlem geçmişini görüntüler. Depo personelinin yapabildiği tüm stok işlemlerini de yapabilir. |
  | Depo Personeli | Stok giriş ve çıkışlarını ve stok sayımını yapar, stok hareketlerini ve kritik stoğu görüntüler, satın alma siparişlerini teslim alır, Hazırlanıyor ve Kargolandı durumundaki siparişleri görür, siparişleri takip numarasıyla tek tek ya da toplu olarak kargoya verir. Ürün maliyetini göremez; ürün ve kategori ekleyemez. |
  | Müşteri | Ürünleri görüntüler, sepete ekler, sipariş verir, kendi siparişlerinin durumunu, kargo takip numarasını ve tahmini teslim aralığını izler, onay öncesi iptal edebilir; stokta olmayan ürün için "stoğa gelince haber ver" talebi bırakabilir. |

- **Gerekçe:** Rollerin yetkileri yeni işlevlerle genişledi; depo personelinin maliyeti görmemesi ve yalnızca Hazırlanıyor/Kargolandı siparişlerini görmesi uygulamada verilmiş kararlardır.
- **Kanıt:** `docs/api.md` (Ürünler: "Depo personeli yanıtında `cost_price` yoktur"; Siparişler: "Depo personeli yalnızca Hazırlanıyor ve Kargolandı durumlarını görür"); `docs/kullanici-kilavuzu.md`, "Depo Personeli" ve "Yönetici"; `frontend/src/layouts/navigation.tsx`; `backend/tests/test_security_access.py`.

### D-06 · 3.2 giriş paragrafı · Değişti

- **Eski metin (özet):** "Öncelik sütununda "Zorunlu" ..., "İstenen" ..., "Bitirme Projesi" ise 2. dönemde geliştirilmesi planlanan gereksinimleri belirtir."
- **Yeni metin:** Paragrafın sonuna eklenir:

  > "1. dönemde eklendi" önceliği, GAB 1.0'da bulunmayan ve 1. dönem içinde geliştirilip teslim edilen gereksinimleri (FR-26 – FR-40) belirtir. Bu gereksinimlerden bitirme projesi gereksinimleriyle ilişkili olanlar, ilgili FR numarasıyla birlikte verilmiştir. Bir gereksinimin 1. dönem sonundaki durumu, tablonun altındaki "Durum (1.1)" notlarında belirtilmiştir.

- **Gerekçe:** Yeni gereksinimlerin önceliği 1.0'daki üç kategoriye uymuyor.
- **Kanıt:** Bu dosya, D-21 – D-35.

### D-07 · FR-01 · Değişti

- **Eski metin (özet):** "Kullanıcı e-posta ve şifreyle kayıt olabilmeli; yeni kayıtlar varsayılan olarak müşteri rolü almalıdır."
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-01 | Kimlik | Kullanıcı e-posta ve şifreyle kayıt olabilmeli; kayıt formundan açılan hesaplar her zaman müşteri rolü almalıdır. E-postası, giriş hesabı olmayan bir müşteri kaydıyla eşleşen kişi ancak yöneticinin ürettiği davet koduyla kayıt olabilmelidir (bkz. FR-26). Aynı istemci adresinden kısa sürede yapılan kayıt denemeleri sınırlanmalıdır. | Zorunlu |

- **Gerekçe:** Güvenlik kontrolünde, yöneticinin açtığı müşteri kartının aynı e-postayla ilk kayıt olan kişiye otomatik bağlandığı ve kişinin kartın sipariş geçmişini gördüğü bulundu; davet kodu bunu önlemek için eklendi. Kayıt ucuna IP başına hız sınırı eklendi (varsayılan: 10 dakikada 5 deneme).
- **Kanıt:** #57 (PBI-01, PBI-02); `backend/migrations/versions/0005_customer_invite_codes.py`; `backend/tests/test_auth.py`, `backend/tests/test_customers.py`; `docs/guvenlik-kontrolu.md`, A04 ve A07; `docs/api.md`, `POST /auth/register`.

### D-08 · FR-02 · Değişti

- **Eski metin (özet):** "Kullanıcı e-posta ve şifreyle giriş yapabilmeli, çıkış yapabilmelidir."
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-02 | Kimlik | Kullanıcı e-posta ve şifreyle giriş yapabilmeli, çıkış yapabilmelidir. Arka arkaya yapılan hatalı giriş denemeleri sınırlanmalı ve kullanıcıya ne kadar sonra tekrar deneyebileceği gösterilmelidir. Çıkış ve şifre değişikliği, kullanıcının diğer cihazlardaki oturumlarını da sonlandırmalıdır. | Zorunlu |

- **Gerekçe:** OWASP A07 (kimlik doğrulama hataları) önlemleri. Sınırlar 15 dakika içinde aynı IP'den aynı e-postaya 5, tüm IP'lerden aynı e-postaya 50 ya da aynı IP'den 20 hatalı denemedir; denemeler veritabanında tutulur.
- **Kanıt:** #57 (PBI-03, PBI-04), #73; `backend/migrations/versions/0006_login_attempts.py`, `0007_user_token_version.py`, `0010_login_attempts_created_at_index.py`; `backend/tests/test_auth.py`; `docs/api.md`, `POST /auth/login` ve `POST /auth/logout`; `docs/kullanici-kilavuzu.md`, "Giriş ve çıkış".

### D-09 · FR-04 · Değişti

- **Eski metin (özet):** "Yönetici kullanıcıları listeleyebilmeli, rol atayabilmeli ve hesapları pasife alabilmelidir."
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-04 | Kullanıcı | Yönetici kullanıcıları listeleyebilmeli, rol atayabilmeli ve hesapları pasife alabilmelidir. Yönetici kendi rolünü değiştirememeli ve kendi hesabını pasife alamamalı; sistemdeki son aktif yöneticinin rolü değiştirilememeli ve hesabı pasife alınamamalıdır. Müşteri rolüne alınan kullanıcı için müşteri kaydı oluşturulmalıdır. Yeni personel kayıt formundan hesap açar, yönetici rol atar. | Zorunlu |

- **Gerekçe:** Sistemin yöneticisiz kalmasını önleyen kurallar uygulamada eklendi.
- **Kanıt:** `docs/api.md`, Kullanıcılar (`SELF_CHANGE`, `LAST_ADMIN`); `backend/tests/test_users.py`; `docs/kullanici-kilavuzu.md`, "Kullanıcı rolü atama".

### D-10 · FR-06 · Değişti

- **Eski metin (özet):** "Yönetici ürünü ad, kod (SKU), kategori, satış fiyatı, maliyet, minimum stok, açıklama ve görselle ekleyebilmeli ve düzenleyebilmelidir."
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-06 | Ürün | Yönetici ürünü ad, kod (SKU), kategori, satış fiyatı, maliyet, kritik eşik, açıklama, görsel, varsayılan tedarikçi ve tedarik süresiyle ekleyebilmeli ve düzenleyebilmelidir. Kategori seçilince SKU önerilmeli, boş bırakılırsa otomatik üretilmelidir. Başlangıç stoğu yalnızca ürün eklenirken girilmeli ve stok hareketi olarak kaydedilmeli; sonraki değişiklikler stok işlemleriyle yapılmalıdır. | Zorunlu |

- **Gerekçe:** Başlangıç stoğunun hareket kaydı olmadan yazılması FR-09'u ihlal ediyordu; satın alma için tedarikçi ve tedarik süresi ürüne eklendi.
- **Kanıt:** #66, #100; `backend/tests/test_sku.py`, `backend/tests/test_products.py`; `docs/api.md`, `POST /products`.

### D-11 · FR-10 · Değişti

- **Eski metin (özet):** "Stoğu minimum seviyenin altına düşen ürünler kritik stok olarak işaretlenmeli ve listelenmelidir."
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-10 | Stok | Stoğu sıfırdan büyük ve kritik eşiğin altında olan (0 < stok < eşik) aktif ürünler kritik stok olarak işaretlenmeli ve en kritik olan önce listelenmelidir; stoğu sıfır olan ürünler "Stokta Yok" olarak ayrı gösterilmelidir. Kritik eşik ürünün minimum stoğudur. Dinamik yeniden sipariş noktası açıksa eşik, ürünün satış geçmişinden tedarik süresi boyunca beklenen talebin üst kantili olarak hesaplanmalı; hesaplanamayan ürünlerde ürün kartında girilen kritik eşik kullanılmalıdır. Tüm ekranlar (dashboard, menü rozeti, kritik stok listesi, ürün filtresi) aynı tanımı kullanmalıdır. | Zorunlu |

- **Gerekçe:** Ekranlar arasında farklı kritik stok sayıları görülmesi üzerine tanım tek yerde toplandı (PBI-07). Dinamik yeniden sipariş noktası 1. dönemde eklendi (PBI-47); varsayılan olarak kapalıdır (`DYNAMIC_REORDER_POINT=false`), hizmet düzeyi varsayılanı 0,95, tedarik süresi varsayılanı 7 gündür.
- **Kanıt:** #57 (PBI-07), #91, #98; `backend/migrations/versions/0015_product_reorder_point.py`; `backend/tests/test_reorder_point.py`, `backend/tests/test_stock.py`; README, "Dinamik yeniden sipariş noktası"; `docs/mimari.md`, "Sipariş onayı" ayrıntıları; `docs/kullanici-kilavuzu.md`, "Kritik stok".

### D-12 · FR-14 · Değişti

- **Eski metin (özet):** "Sipariş onaylandığında ürün stokları otomatik düşmeli; yeterli stok yoksa onay reddedilmeli ve eksik ürünler gösterilmelidir."
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-14 | Sipariş | Sipariş onaylandığında tüm kalemlerin stoğu tek bir işlemde otomatik düşmelidir; bir kalemde bile stok yetmezse hiçbir stok değişmemeli, onay reddedilmeli ve bütün eksik ürünler istenen ve mevcut miktarlarıyla birlikte gösterilmelidir. Sipariş oluşturulurken stok düşülmez. Onaylanan siparişin ürünleri kargoya verilene kadar rafta kaldığından stok sayımında bu miktarlar rafta beklenen miktara eklenmelidir (bkz. FR-30). | Zorunlu |

- **Gerekçe:** "Stok onayda düşer" kararı 1.0'daki gibi korunmuştur. 1.1'de kararın sonuçları netleştirildi: tüm eksiklerin birlikte bildirilmesi ve sistem stoğu ile raftaki miktar arasındaki farkın sayımda hesaba katılması.
- **Kanıt:** `docs/mimari.md`, "Sipariş onayı"; `docs/api.md`, `POST /orders/{order_id}/approve` ve "Stok sayımı"; `backend/tests/test_orders.py`, `backend/tests/test_stock_count.py`; `e2e/tests/order-flow.spec.ts`.

### D-13 · FR-19 · Değişti

- **Eski metin (özet):** "Açık bir e-ticaret veri seti (Olist) ürün, müşteri ve sipariş tablolarına tekrar çalıştırılabilir bir betikle aktarılabilmelidir."
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-19 | Veri | Açık bir e-ticaret veri seti (Olist) ürün, müşteri ve sipariş tablolarına tekrar çalıştırılabilir bir betikle aktarılabilmelidir. Aktarılan kayıtlar kaynağıyla işaretlenmeli ve panelde salt okunur olmalıdır. Betik, sipariş tarihlerini sıra ve aralıkları koruyarak bugüne kaydırabilmeli ve ürünlerin başlangıç stoğunu son satışlara göre stok hareketi olarak yazabilmelidir. | Zorunlu |

- **Gerekçe:** Olist siparişleri uygulamanın sipariş ve stok mantığından geçmeden toplu yazıldığından düzenlenmeleri tutarsızlık yaratırdı; 2016–2018 tarihli veriyle dashboard'un güncel dönemlerde boş kalmaması için tarih kaydırma eklendi.
- **Kanıt:** #35, #70; README, "Olist verisi"; `docs/api.md`, Dashboard; `backend/tests/test_olist_import.py`.

### D-14 · FR-01 – FR-19 · Durum güncellemesi

- **Eski metin (özet):** 1.0'da durum bilgisi yoktur.
- **Yeni metin:** 3.2 tablosunun altına eklenir:

  > Durum (1.1): FR-01 – FR-19'un tamamı (17 Zorunlu, 2 İstenen) 1. dönem sonunda karşılanmıştır. Her gereksinim için kanıt Final Raporu 3.1'deki tabloda verilmiştir.

- **Gerekçe:** Teslim durumunun belgede görünmesi.
- **Kanıt:** `docs/teslim/final-raporu.md`, 3.1.

### D-15 · FR-20 · Durum güncellemesi

- **Eski metin (özet):** "Sistem geçmiş satış verisinden ürün ve kategori bazında gelecek 4 haftanın talebini tahmin edebilmeli; farklı modellerin doğruluğu karşılaştırılabilmelidir." (Bitirme Projesi)
- **Yeni metin:** FR-20'nin altına not:

  > Durum (1.1): Ön çalışma yapıldı. Kategori bazında haftalık tahmin servisi sisteme eklendi (FR-38). Model karşılaştırması uygulamanın dışında, Olist verisinden kurulan kategori bazlı haftalık seriler üzerinde bir deney olarak yapıldı. Ürün bazında tahmin ve uygulama içinde model karşılaştırması bitirme projesine kalmıştır.

- **Gerekçe:** Gereksinim bitirme projesine aittir; bu dönemde yalnızca hazırlık yapıldı.
- **Kanıt:** #89 (PBI-42), #90 (PBI-43), #92 (PBI-45); `experiments/forecast/README.md`; Final Raporu 3.1 ve 9.3.

### D-16 · FR-21 · Durum güncellemesi

- **Eski metin (özet):** "Sistem tahmin edilen talebe göre stoksuz kalma riski olan ürünleri işaretlemeli ve önerilen sipariş miktarını göstermelidir." (Bitirme Projesi)
- **Yeni metin:**

  > Durum (1.1): Ön çalışma yapıldı. Tahmine dayalı stok önerileri (FR-39) ve satış geçmişinden hesaplanan dinamik yeniden sipariş noktası (FR-10) eklendi. Tahmine dayalı politikanın sabit minimum stok kuralıyla karşılaştırılması bir simülasyon deneyi olarak yapıldı; bulgular ön deney niteliğindedir.

- **Gerekçe:** Önerilen miktar gösteriliyor, ancak stoksuz kalma riskinin işaretlenmesi ve yöntemin doğrulanması bitirme projesine kalmıştır.
- **Kanıt:** #91, #101; `experiments/results/README.md`, Deney 4; Final Raporu 3.1 ve 9.3.

### D-17 · FR-22 · Durum güncellemesi

- **Eski metin (özet):** "Yönetici bir tahminin hangi etkenlere dayandığını görebilmelidir." (Bitirme Projesi)
- **Yeni metin:**

  > Durum (1.1): Yapılmadı; bitirme projesinde geliştirilecektir.

- **Gerekçe:** Bu dönemde iş yapılmadı.
- **Kanıt:** Final Raporu 3.1; depoda açıklanabilirlik kodu yoktur (`backend/app`).

### D-18 · FR-23 · Durum güncellemesi

- **Eski metin (özet):** "Sistem talep ve stok durumuna göre ürünler için fiyat önerisi üretebilmelidir." (Bitirme Projesi)
- **Yeni metin:**

  > Durum (1.1): Yapılmadı; bitirme projesinde geliştirilecektir.

- **Gerekçe:** Bu dönemde iş yapılmadı.
- **Kanıt:** Final Raporu 3.1.

### D-19 · FR-24 · Durum güncellemesi

- **Eski metin (özet):** "Yönetici raporlarla ilgili sorularını Türkçe yazarak sorabilmeli ve cevabı tablo olarak görebilmelidir." (Bitirme Projesi)
- **Yeni metin:**

  > Durum (1.1): Ön çalışma yapıldı. Stok ve raporlarla ilgili Türkçe soruları anahtar sözcüklerle hazır okuma işlemlerine yönlendiren ERP Asistanı eklendi (FR-40). Asistan serbest soruyu sorguya çevirmez; yalnızca tanımlı soru türlerini yanıtlar.

- **Gerekçe:** Gereksinimin "soruyu sorguya çevirme" kısmı karşılanmadı.
- **Kanıt:** `backend/app/services/assistant_service.py` (`route_intent`); `backend/tests/test_assistant.py`; Final Raporu 3.1.

### D-20 · FR-25 · Durum güncellemesi

- **Eski metin (özet):** "Kritik stok ve tahmin uyarıları ilgili kullanıcılara e-posta ile gönderilebilmelidir." (Bitirme Projesi)
- **Yeni metin:**

  > Durum (1.1): Kısmen karşılandı. Kritik stok, geciken satın alma ve onay bekleyen öneri uyarıları uygulama içi bildirim olarak gösteriliyor (FR-33). E-posta gönderimi yapılmadı.

- **Gerekçe:** E-posta altyapısı kapsam dışında kaldı.
- **Kanıt:** #100 (PBI-51); `docs/api.md`, Bildirimler; Final Raporu 3.1.

### D-21 · FR-26 · Yeni

- **Yer:** 3.2 tablosunun sonuna (FR-25'ten sonra).
- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-26 | Müşteri | Yönetici, giriş hesabı olmayan bir müşteri kaydı için tek kullanımlık ve 7 gün geçerli bir davet kodu üretebilmelidir. Müşteri kayıt olurken bu kodu girdiğinde hesabı müşteri kaydına bağlanmalı ve önceki siparişlerini görebilmelidir. Yeni kod üretilmesi ya da müşterinin e-postasının değişmesi önceki kodu geçersiz kılmalıdır. Kod yalnızca üretildiği anda gösterilmeli ve veritabanında açık metin olarak saklanmamalıdır. | 1. dönemde eklendi |

- **Gerekçe:** FR-01'deki (D-07) güvenlik açığının kapatılması; e-posta gönderimi kapsam dışı olduğundan e-posta doğrulaması yerine kod kullanıldı.
- **Kanıt:** #57 (PBI-01), #60; `backend/migrations/versions/0005_customer_invite_codes.py`; `backend/tests/test_customers.py`, `backend/tests/test_auth.py`; `docs/guvenlik-kontrolu.md`, A04; `docs/kullanici-kilavuzu.md`, "Müşteriler".

### D-22 · FR-27 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-27 | Kullanıcı | Sistem kritik yönetim işlemlerini (rol ve hesap durumu değişikliği, müşteri durumu, ürün fiyatı ya da maliyeti değişikliği, sipariş iptali, kargo bilgisi düzeltmesi, stok sayımının tamamlanması ve iptali, tedarikçi ve satın alma işlemleri, satın alma taslağının düzenlenmesi, stok önerisi üretimi, öneri kararı ve öneri temizliği) ve başarısız ya da engellenen giriş denemelerini işlemi yapan kullanıcı, tarih, eski ve yeni değer ve istemci adresiyle kaydetmelidir. Yönetici bu kayıtları tarih, olay türü ve kullanıcıya göre süzerek görüntüleyebilmelidir. | 1. dönemde eklendi |

- **Gerekçe:** OWASP A09 (günlük ve izleme) önlemi.
- **Kanıt:** #57 (PBI-05); #122 (`recommendations_generated`, `recommendation_decided`, `recommendations_cleaned`); #126 (`purchase_order_updated`, `stock_count_cancelled`); `backend/migrations/versions/0008_audit_logs.py`; `backend/app/controllers/audit_controller.py`; `backend/tests/test_audit.py`, `backend/tests/test_security_review.py`; `docs/api.md`, `GET /audit-logs`; `docs/kullanici-kilavuzu.md`, "İşlem geçmişi".

### D-23 · FR-28 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-28 | Sipariş | Depo personeli ya da yönetici bir siparişi kargoya verirken takip numarası (5–40 karakter; harf, rakam ve tire) ve isteğe bağlı kargo firması girmelidir. Müşteri, kargolanan siparişinde takip numarasını, kargo firmasını ve kargo tarihinden sonraki 1. ile 3. iş günü arasındaki tahmini teslim aralığını görebilmelidir. Kargolandı durumundaki siparişin takip bilgisi düzeltilebilmeli ve düzeltme işlem geçmişine yazılmalıdır. | 1. dönemde eklendi |

- **Gerekçe:** Müşterinin siparişini takip edebilmesi. Kargo firması entegrasyonu kapsam dışı olduğundan numara elle girilir; tahmini aralıkta hafta sonu sayılmaz, resmi tatiller dikkate alınmaz.
- **Kanıt:** #85; `backend/migrations/versions/0012_order_shipment_tracking.py`; `backend/tests/test_shipment_tracking.py`; `e2e/tests/order-flow.spec.ts`; `docs/api.md`, Siparişler ("Kargo bilgisi").

### D-24 · FR-29 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-29 | Sipariş | Depo personeli Hazırlanıyor durumundaki birden fazla siparişi seçip kalemlerin ürün başına toplandığı yazdırılabilir bir toplama listesi alabilmeli ve seçilen siparişleri tek işlemde kargoya verebilmelidir. Seçilen siparişlerden biri bile Hazırlanıyor durumunda değilse hiçbiri değişmemelidir. Toplu kargolamada takip numarası sipariş başına girilebilmeli; boş bırakılan numara sonradan eklenebilmelidir. | 1. dönemde eklendi |

- **Gerekçe:** Çok sayıda siparişin depoda tek tek işlenmesinin yavaşlığı.
- **Kanıt:** #80; `backend/tests/test_pick_list.py`; `docs/api.md`, `POST /orders/pick-list` ve `POST /orders/bulk-ship`; `docs/kullanici-kilavuzu.md`, "Siparişleri kargolama".

### D-25 · FR-30 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-30 | Stok | Depo personeli bir stok sayımı açabilmeli, ürün başına raftaki miktarı girebilmeli ve sayımı tamamlayabilmeli ya da stoğa dokunmadan iptal edebilmelidir. Rafta beklenen miktar sistem stoğu ile Hazırlanıyor durumundaki siparişlerdeki miktarın toplamı olmalıdır. Tamamlanınca her ürünün farkı sayım fazlası ya da sayım eksiği hareketi olarak stoğa işlenmeli; farkı olmayan ürün için hareket yazılmamalıdır. Sayılan miktar hazırlanan siparişlerin ihtiyacından azsa sayım tamamlanmamalıdır. Tamamlanan sayım değiştirilememelidir. | 1. dönemde eklendi |

- **Gerekçe:** GAB 2. bölümde belirtilen "sayım farklarının kaynağı bulunamaz" sorununun çözülmesi.
- **Kanıt:** #86; `backend/migrations/versions/0013_stock_counts.py`; `backend/app/controllers/stock_count_controller.py`; `backend/tests/test_stock_count.py`; `docs/api.md`, "Stok sayımı"; `docs/kullanici-kilavuzu.md`, "Stok sayımı".

### D-26 · FR-31 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-31 | Satın Alma | Yönetici tedarikçileri ad, yetkili, telefon, e-posta, adres ve notla ekleyebilmeli, düzenleyebilmeli ve pasife alabilmelidir. Tedarikçi silinmemeli; pasif tedarikçiye yeni satın alma siparişi verilememelidir. Depo personeli tedarikçileri görüntüleyebilmelidir. | 1. dönemde eklendi |

- **Gerekçe:** Satın alma siparişinin (FR-32) ön koşulu.
- **Kanıt:** #100 (PBI-48); `backend/migrations/versions/0018_suppliers_and_purchase_orders.py`; `backend/app/controllers/supplier_controller.py`; `backend/tests/test_suppliers.py`; `docs/api.md`, "Tedarikçiler ve satın alma".

### D-27 · FR-32 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-32 | Satın Alma | Yönetici bir tedarikçi için ürün, miktar ve birim maliyetle satın alma siparişi taslağı oluşturabilmeli, düzenleyebilmeli, tedarikçiye gönderebilmeli ve iptal edebilmelidir. Kritik stok listesinden seçilen ürünler için, eksik miktarla ve ürünlerin varsayılan tedarikçisine göre ayrılmış taslaklar oluşturulabilmelidir. Depo personeli gönderilen siparişi tamamen ya da kısmen teslim alabilmeli; teslim alınan miktarlar satın alma girişi hareketiyle, siparişe bağlı olarak stoğa işlenmelidir. Aynı miktar iki kez stoğa girmemelidir. Beklenen teslim tarihi geçen siparişler işaretlenmelidir. | 1. dönemde eklendi |

- **Gerekçe:** Stok girişinin hangi tedarikçi siparişiyle geldiğinin izlenmesi.
- **Kanıt:** #100 (PBI-48); `backend/migrations/versions/0018_suppliers_and_purchase_orders.py`; `backend/app/controllers/purchase_order_controller.py`; `backend/tests/test_purchase_orders.py`; `docs/api.md`, "Tedarikçiler ve satın alma"; `docs/kullanici-kilavuzu.md`, "Tedarikçiler ve satın alma" ve "Satın alma siparişini teslim alma".

### D-28 · FR-33 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-33 | Bildirim | Sistem yönetici ve depo personeline uygulama içinde bildirim göstermelidir: bir stok hareketi ürünü kritik eşiğin altına indirdiğinde kritik stok, beklenen teslim tarihi geçen satın alma siparişleri için geciken satın alma ve (yalnızca yöneticiye) onay bekleyen stok önerisi. Okunmamış bildirim sayısı görünmeli; bildirime tıklanınca ilgili sayfa açılmalı ve bildirim okundu sayılmalıdır. Aynı durum için okunmamış bildirim varken yenisi üretilmemelidir. İlişkili: FR-25. | 1. dönemde eklendi |

- **Gerekçe:** FR-25'in e-posta dışındaki kısmının bu dönemde karşılanması.
- **Kanıt:** #100 (PBI-51); `backend/migrations/versions/0019_notifications.py`; `backend/app/controllers/notification_controller.py`; `backend/tests/test_notifications.py`; `docs/api.md`, Bildirimler; `docs/kullanici-kilavuzu.md`, "Ekran düzeni" (bildirim zili).

### D-29 · FR-34 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-34 | Mağaza | Müşteri ürün detayında "Bunu alanlar bunları da aldı" bölümünde, iptal edilmemiş siparişlerden çıkarılan birliktelik kurallarına göre bu ürünle sık birlikte alınan ürünleri görebilmelidir. Yeterli veri olmayan ürünlerde öneriler birlikte alınan kategorilerden ya da aynı kategoriden gelmeli; yalnızca aktif ve stokta ürünler önerilmelidir. | 1. dönemde eklendi |

- **Gerekçe:** Müşteri arayüzünde öneri. Olist sepetlerinin yalnızca %3,29'u birden çok farklı ürün içerdiğinden önerilerin çoğu kategori eşleşmesinden gelir.
- **Kanıt:** #99 (PBI-55); `backend/migrations/versions/0016_associations.py`; `backend/tests/test_associations.py`; README, "Birlikte alınan ürünler"; `experiments/results/README.md`, "Birliktelik analizi".

### D-30 · FR-35 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-35 | Mağaza | Müşteri stokta olmayan bir ürün için "stoğa gelince haber ver" talebi bırakabilmeli ve geri alabilmelidir. Ürün stoğa girdiğinde müşteri bunu mağaza arayüzünde görebilmelidir. Talepler, karşılanamayan talebin göstergesi olarak saklanmalıdır. | 1. dönemde eklendi |

- **Gerekçe:** Stoksuz kalınan dönemde kaybedilen talebin kayda geçmesi. Talepler, tahmin deneyindeki haftalık seride ayrı bir sütun olarak kullanılır (#84).
- **Kanıt:** #69, #84 (PBI-54); `backend/migrations/versions/0009_demand_requests.py`; `backend/app/controllers/demand_controller.py`; `backend/tests/test_demand_requests.py`; `frontend/src/pages/shop/DemandRequestButton.tsx`.

### D-31 · FR-36 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-36 | Stok | Stok İşlemleri ekranında ürün, cihaz kamerasıyla barkod ya da SKU okutularak aranabilmelidir. Tarayıcı kamerayı ya da otomatik barkod algılamayı desteklemiyorsa ya da kamera izni verilmezse kod elle veya barkod okuyucuyla girilebilmelidir. | 1. dönemde eklendi |

- **Gerekçe:** Depoda ürünün daha hızlı bulunması.
- **Kanıt:** #104 (PBI-57); `frontend/src/components/BarcodeScannerModal.tsx`, `frontend/src/components/BarcodeScannerModal.test.tsx`; `frontend/src/pages/stock/StockPage.tsx`.

### D-32 · FR-37 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-37 | Stok | Sistem stok çıkışlarını, miktarın aynı ürünün önceki çıkışlarına göre olağandışılığı ve işlemin mesai saatleri dışında yapılması sinyalleriyle puanlamalı; yönetici şüpheli çıkışları puanı yüksek olan önce, nedenleriyle listeleyebilmelidir. | 1. dönemde eklendi |

- **Gerekçe:** Stok değişikliklerinin izlenebilirliğine (1.3) ek olarak hatalı ya da şüpheli çıkışların bulunması. 1. dönem sonunda bu işlev yalnızca API ucu olarak vardır; arayüz ekranı yoktur.
- **Kanıt:** #93 (PBI-50); `backend/tests/test_stock_anomalies.py`; `docs/api.md`, `GET /stock/anomalies`.

### D-33 · FR-38 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-38 | Yapay zeka | Sistem aktif kategoriler için haftalık satış adedinin gelecek haftalara ait tahminini (medyan ile %10 ve %90 kantilleri) üretip saklamalıdır. Tahminler zamanlanmış bir komutla haftada bir üretilmeli; yönetici tahminleri listeleyebilmeli ve hemen üretilmesini tetikleyebilmelidir. İlişkili: FR-20. | 1. dönemde eklendi |

- **Gerekçe:** FR-20 ve FR-21 için altyapı. 1. dönemdeki model 4 haftalık hareketli ortalamadır; aralıklar yöntemin son 8 haftadaki hatalarından hesaplanır.
- **Kanıt:** #92 (PBI-45); `backend/migrations/versions/0017_forecasts.py`; `backend/app/controllers/forecast_controller.py`; `backend/tests/test_forecasts.py`; README, "Haftalık tahminler"; `docs/api.md`, Tahminler.

### D-34 · FR-39 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-39 | Yapay zeka | Sistem, kategori tahminlerine, ürünün güncel stoğuna ve kritik eşiğine göre ürün başına önerilen sipariş miktarı üretmelidir; tahmin kantili elde tutma ve stoksuz kalma maliyetlerinin oranına göre seçilmelidir. Yönetici öneriyi gerekçesiyle görüp onaylayabilmeli, miktarı düzelterek onaylayabilmeli ya da reddedebilmelidir. Onaylanan öneriden ürünün varsayılan tedarikçisine satın alma taslağı oluşturulmalıdır. İlişkili: FR-21. | 1. dönemde eklendi |

- **Gerekçe:** FR-21'e hazırlık; önerinin otomatik sipariş yerine yönetici onayıyla taslağa dönüşmesi.
- **Kanıt:** #101 (PBI-46); `backend/migrations/versions/0020_stock_recommendations.py`; `backend/app/controllers/recommendation_controller.py`; `backend/tests/test_recommendations.py`; `frontend/src/pages/stock/StockRecommendationsPage.tsx`.

### D-35 · FR-40 · Yeni

- **Eski metin:** Yok.
- **Yeni metin:**

  | No | Alan | Gereksinim | Öncelik |
  |---|---|---|---|
  | FR-40 | Yapay zeka | Yönetici ve depo personeli "ERP Asistanı" ekranında stok ve raporlarla ilgili sorularını Türkçe yazabilmelidir. Asistan soruyu tanımlı okuma işlemlerinden birine yönlendirmeli ve yanıtı göstermelidir: stok özeti, kritik stok ve stok hareketleri (yönetici ve depo personeli), talep tahminleri ve satış raporu (yalnızca yönetici). Kullanıcının rolünün yetmediği sorular reddedilmelidir. Veri değiştiren istekler asistan tarafından çalıştırılmamalı; kullanıcıdan onay istenmelidir. İlişkili: FR-24. | 1. dönemde eklendi |

- **Gerekçe:** FR-24'e hazırlık. Asistan, rol yetkilerini mevcut servislerle aynı kurallara bağlar.
- **Kanıt:** `feat/pbi-49` dalının `dev`'e birleştirmeleri (commit `1a09d37` – `e9baa5b`, PR'sız); `backend/app/controllers/assistant_controller.py`, `backend/app/services/assistant_service.py`; `backend/tests/test_assistant.py`; `frontend/src/pages/assistant/AssistantPage.tsx`; `frontend/src/layouts/navigation.tsx`.

---

## 3.3 İşlevsel olmayan gereksinimler

### D-36 · 3.3.1 Kullanılabilirlik · Değişti

- **Eski metin (özet):** "Arayüz masaüstü ve tablet ekranlarında düzgün görüntülenmelidir."
- **Yeni metin:** Bu madde aşağıdakiyle değiştirilir ve listenin sonuna bir madde eklenir:

  > • Arayüz masaüstü ve tablet ekranlarında düzgün görüntülenmelidir; dar ekranlarda sol menü gizlenmeli ve menü düğmesiyle açılan bir panelde gösterilmelidir.
  > • Kullanıcı açık, koyu ya da işletim sistemine uyan görünümü seçebilmeli; seçim tarayıcıda saklanmalıdır. Durum renkleri koyu görünümde de okunabilir olmalıdır.
  >
  > Durum (1.1): Kullanılabilirlik ölçümü (SUS, en az 10 katılımcı) Deney 3 ile yapılacaktır; materyaller hazırdır, sonuçlar henüz yoktur.

- **Gerekçe:** Tema seçimi ve dar ekran menüsü dönem içinde eklendi.
- **Kanıt:** #81 (ARA-33); `frontend/src/ThemeProvider.tsx`, `frontend/src/ThemeProvider.test.tsx`; `frontend/src/layouts/UserMenu.tsx` ("Görünüm": Açık, Koyu, Sistem); `docs/kullanici-kilavuzu.md`, "Ekran düzeni"; `experiments/results/README.md`, "Deney 3 (SUS)".

### D-37 · 3.3.2 Güvenilirlik · Değişti

- **Eski metin (özet):** "Sipariş onayı ve stok düşme işlemleri tek bir veritabanı işlemi (transaction) içinde yapılmalı; biri başarısız olursa ikisi de geri alınmalıdır."
- **Yeni metin:** Listenin sonuna eklenir:

  > • Stok miktarını değiştiren her işlem (elle giriş ve çıkış, sipariş onayı, iptal iadesi, satın alma teslimi, sayım düzeltmesi) tek bir modülden geçmeli ve stok hareketi bu modülde yazılmalıdır.
  > • Eşzamanlı stok güncellemelerinde varsayılan strateji kötümser kilittir (ürün satırlarının kimlik sırasıyla SELECT ... FOR UPDATE ile kilitlenmesi). İyimser kilit (sürüm alanı, en fazla 3 deneme) yapılandırmayla seçilebilir; kilitsiz mod yalnızca deney referansıdır, üretimde kullanılmaz.
  > • Hata veren bir stok işlemi tuttuğu satır kilitlerini hemen bırakmalıdır.
  >
  > Ölçüm (1.1): 100 eşzamanlı onayda kötümser kilit hiç fazla satış yapmadı ve satılabilecek stoğun tamamını sattı (saniyede medyan 31,6 başarılı onay); kilitsiz stratejide aynı koşulda 50 fazla satış oldu; iyimser kilit isteklerin %85'ini reddetti.

- **Gerekçe:** Deney 1, fazla satış yapmayan iki stratejiden kötümser kilidin stoğun tamamını sattığını ve daha yüksek başarılı onay hızı verdiğini gösterdi; varsayılan buna göre seçildi. Kilidin bırakılmaması sorunu ölçüm sırasında bulunup düzeltildi.
- **Kanıt:** `backend/app/core/config.py` (`STOCK_STRATEGY = "pessimistic"`); `docs/mimari.md`, "Arka uç katmanları" ve "Sipariş onayı"; #87; `backend/tests/test_concurrency_errors.py`, `backend/tests/test_lock_release.py`; `experiments/results/README.md`, "Deney 1 tekrarı".

### D-38 · 3.3.3 Performans · Durum güncellemesi

- **Eski metin (özet):** Listeleme ekranları yaklaşık 100.000 siparişle 2 saniyenin, dashboard 3 saniyenin altında; en az 20 eşzamanlı kullanıcı.
- **Yeni metin:** Maddelerin altına not:

  > Ölçüm (1.1): Olist verisiyle (98.666 sipariş) yapılan Locust yük testinde 100 sanal kullanıcıda bütün isteklerin p95 süresi 100 ms, en yavaş uç noktanın p95 süresi 120 ms, hata oranı %0'dır; 50 kullanıcıda p95 62 ms'dir. Uç nokta düzeyinde HTTP ölçümünde indeksli durumda en uzun medyan süre ürün bazında satış raporunda 202,5 ms, dashboard özetinde 18,4 ms'dir. Hedefler karşılanmıştır. Yük testi yalnızca okuma isteklerinden oluşur; istemci ve sunucu aynı makinededir.

- **Gerekçe:** Hedeflerin ölçülmüş değerleri artık var.
- **Kanıt:** `experiments/results/README.md`, "Genel yük testi (Locust)" ve "Deney 2 tekrarı"; `experiments/results/yuk-ozet.txt`, `experiments/results/deney2-http.csv`.

### D-39 · 3.3.4 Desteklenebilirlik · Değişti

- **Eski metin (özet):** "Kritik akışlar (giriş, yetki, sipariş, stok) otomatik testlerle kapsanmalı ve testler her PR'da GitHub Actions ile çalışmalıdır."
- **Yeni metin:** Bu madde aşağıdakiyle değiştirilir:

  > • Kritik akışlar (giriş, yetki, sipariş, stok) otomatik testlerle kapsanmalıdır. Her PR'da GitHub Actions şu denetimleri çalıştırmalıdır: arka uçta kod denetimi, testler ve en az %93 satır kapsamı, göçlerin modellerle uyumu ve bağımlılık açığı taraması; önyüzde kod denetimi, biçim, tip denetimi, testler ve kapsam eşikleri, derleme ve bağımlılık açığı taraması; ayrıca gerçek tarayıcıyla uçtan uca testler. Denetimlerden geçmeyen değişiklik birleştirilmemelidir.
  > • Yeni bir API ucu rol belirtilmeden eklenirse yetki testleri başarısız olmalıdır.

- **Gerekçe:** CI kapsamı 1.0'da tanımlanandan genişledi.
- **Kanıt:** `.github/workflows/ci.yml` (`--cov-fail-under=93`), `.github/workflows/e2e.yml`; README, "Testler ve kod denetimi"; `backend/tests/test_security_access.py`; #12, #48.

### D-40 · 3.3.5 Uygulama · Değişti

- **Eski metin (özet):** "Arka uç: Python, FastAPI, SQLAlchemy, Alembic ..." ve "Veritabanı: PostgreSQL."
- **Yeni metin:** İlgili maddeler aşağıdakiyle değiştirilir ve bir madde eklenir:

  > • Arka uç: Python 3.12, FastAPI, SQLAlchemy, Alembic; şifreler bcrypt ile saklanır, oturumlar JWT ile yönetilir.
  > • Veritabanı: PostgreSQL 16.
  > • Testler: pytest (arka uç), Vitest (önyüz), Playwright (uçtan uca).

- **Gerekçe:** Sürümlerin sabitlenmesi; uçtan uca test aracı eklendi.
- **Kanıt:** README (teknoloji tablosu); #65; `e2e/tests/order-flow.spec.ts`; `.github/workflows/e2e.yml`.

### D-41 · 3.3.6 Arayüz · Durum güncellemesi

- **Eski metin (özet):** "Sistemin bitirme projesinde eklenecek talep tahmini modülüne, sipariş verisini okuyabileceği bir API ucu üzerinden açılabilmesi sağlanmalıdır."
- **Yeni metin:** Maddenin altına not:

  > Durum (1.1): Tahminler `forecasts` tablosunda tutulur; `GET /forecasts` ve `POST /forecasts/run` uçları ve `python -m app.forecasts` komutu vardır. Kategori bazlı haftalık satış serisi deney klasöründe üretilir.

- **Gerekçe:** Bitirme projesine açılan arayüz bu dönemde kuruldu.
- **Kanıt:** #82, #92; README, "Haftalık tahminler"; `docs/api.md`, Tahminler; `experiments/forecast/README.md`.

### D-42 · 3.3.7 Ambalaj · Değişti

- **Eski metin (özet):** "Repoda Docker Compose dosyası, örnek ortam değişkenleri (.env.example), kurulum adımlarını anlatan README ve demo verisi aktarım betiği bulunur."
- **Yeni metin:** Bu madde aşağıdakiyle değiştirilir:

  > • Repoda geliştirme ve üretim için Docker Compose dosyaları, örnek ortam değişkenleri (.env.example), kurulum adımlarını anlatan README, demo verisi aktarım betiği ve lisans dosyası bulunur. Üretimde veritabanı göçleri arka uçtan önce tek seferlik bir adımda uygulanır.
  >
  > Durum (1.1): Kullanıcı kılavuzu `docs/kullanici-kilavuzu.md` dosyasındadır. Demo videosu henüz kaydedilmemiştir.

- **Gerekçe:** Üretim kurulumu ve lisans eklendi.
- **Kanıt:** `docker-compose.prod.yml`, `LICENSE`; README, "Üretim kurulumu" ve "Lisans"; #48, #61, #76; Final Raporu 3.2 (3.3.7 satırı).

### D-43 · 3.3.8 Yasal · Değişti

- **Eski metin (özet):** "Sistemde gerçek kişisel veri kullanılmaz; demo için anonimleştirilmiş açık veri seti kullanılır."
- **Yeni metin:** Listenin sonuna eklenir:

  > • Kayıt formunda kullanıcı, sistemin demo olduğunu ve gerçek kişisel veri girmeyeceğini onaylamadan hesap oluşturamaz.

- **Gerekçe:** Gerçek kişisel veri girilmesinin önlenmesi.
- **Kanıt:** `frontend/src/pages/auth/RegisterPage.tsx` ("Demo sistem olduğunu biliyorum, gerçek kişisel veri girmeyeceğim."); `docs/kullanici-kilavuzu.md`, "Kayıt olma".

---

## 3.4 Sistem modelleri

### D-44 · 3.4.1 Senaryo 3 · Değişti

- **Eski metin (özet):** "Depo personeli Ayşe ürünleri paketler ve siparişi "Kargolandı" olarak işaretler."
- **Yeni metin:** Bu cümle aşağıdakiyle değiştirilir:

  > Depo personeli Ayşe ürünleri paketler, siparişte "Kargoya Ver"e basar, kargo firmasını seçip takip numarasını girer. Sipariş "Kargolandı" durumuna geçer; Can, Siparişlerim sayfasında takip numarasını ve tahmini teslim aralığını görür.

- **Gerekçe:** FR-28.
- **Kanıt:** #85; `e2e/tests/order-flow.spec.ts`; `docs/kullanici-kilavuzu.md`, "Siparişleri kargolama".

### D-45 · 3.4.1 Senaryo 4 · Yeni

- **Yer:** Senaryo 3'ten sonra.
- **Yeni metin:**

  > Senaryo 4 – Stok sayımı
  > Depo personeli Ayşe, A rafındaki ürünleri saymak ister. Stok Sayımı sayfasında "Yeni Sayım" açar ve not olarak "A rafı" yazar. Her ürünü adı ya da SKU'su ile bulup raftaki miktarı girer. Sistem her ürün için sistem stoğunu, hazırlanan siparişlerdeki miktarı, rafta beklenen miktarı ve farkı gösterir. Bir üründe 4 adet eksik çıkar. Ayşe sayımı tamamlar; sistem farkı "Sayım Eksiği" hareketiyle stoğa işler ve hareket geçmişine Ayşe'nin adıyla kaydeder.

- **Gerekçe:** FR-30 için senaryo.
- **Kanıt:** `docs/kullanici-kilavuzu.md`, "Stok sayımı".

### D-46 · 3.4.1 Senaryo 5 · Yeni

- **Yeni metin:**

  > Senaryo 5 – Kritik stoktan satın alma ve teslim alma
  > Yönetici Elif, Kritik Stok sayfasında stoğu azalan iki ürünü seçer ve "Satın Alma Taslağı Oluştur"a basar. Sistem eksik miktarları önerir ve ürünlerin varsayılan tedarikçisine bir taslak oluşturur. Elif taslağı kontrol edip "Siparişi Gönder"e basar. Ürünler geldiğinde depo personeli Ayşe satın alma siparişini açıp "Teslim Al"a basar; bir ürün eksik geldiği için miktarını düzeltir. Sistem gelen miktarları "Satın Alma Girişi" hareketiyle stoğa ekler ve siparişi "Kısmen Teslim Alındı" durumuna geçirir.

- **Gerekçe:** FR-31 ve FR-32 için senaryo.
- **Kanıt:** `docs/kullanici-kilavuzu.md`, "Kritik stok", "Tedarikçiler ve satın alma", "Satın alma siparişini teslim alma".

### D-47 · 3.4.2 UC-07 · Değişti

- **Eski metin (özet):** Alternatif akış: "4a. Sepetteki bir ürün pasife alınmışsa sistem bu ürünü işaretler ve siparişi oluşturmaz; müşteri ürünü sepetten çıkarır."
- **Yeni metin:** Olay akışının 4. adımı ve alternatif akış aşağıdakiyle değiştirilir:

  > 4. Sistem ürünlerin satışta olduğunu, fiyatları ve stokları doğrular.
  >
  > Alternatif akış: 4a. Sepetteki bir ürünün fiyatı, satış durumu ya da stoğu değiştiyse sistem siparişi oluşturmaz, değişen satırları işaretler ve "Sepetinizdeki bazı ürünler değişti." uyarısını gösterir. Müşteri "Güncelle" ile güncel değerleri kabul eder ya da ürünü sepetten çıkarır ve yeniden "Siparişi Tamamla"ya basar.

- **Gerekçe:** Sepet tarayıcıda tutulur; sunucu sipariş anında sepeti fiyat, satış durumu ve stokla yeniden doğrular.
- **Kanıt:** `docs/api.md`, Mağaza (`POST /me/cart/validate`, `POST /me/orders` `CART_CHANGED`); `backend/tests/test_shop.py`; `docs/kullanici-kilavuzu.md`, "Sipariş verme".

### D-48 · 3.4.2 UC-09 · Değişti

- **Eski metin (özet):** "UC-09 Sipariş durumunu güncelle – Yönetici, Depo Personeli – Hazırlanıyor, Kargolandı, Tamamlandı geçişleri"
- **Yeni metin:**

  | No | Kullanım durumu | Aktör | Kısa açıklama |
  |---|---|---|---|
  | UC-09 | Sipariş durumunu güncelle | Yönetici, Depo Personeli | Takip numarasıyla tek tek ya da toplama listesiyle toplu kargolama, takip bilgisinin düzeltilmesi, Tamamlandı geçişi |

- **Gerekçe:** FR-28, FR-29.
- **Kanıt:** #80, #85.

### D-49 · 3.4.2 Kullanım durumu tablosu · Yeni

- **Yer:** UC-12 satırından sonra.
- **Yeni metin:**

  | No | Kullanım durumu | Aktör | Kısa açıklama |
  |---|---|---|---|
  | UC-13 | Davet kodu oluştur | Yönetici | Hesabı olmayan müşteri kaydı için tek kullanımlık kod üretme (FR-26) |
  | UC-14 | İşlem geçmişini görüntüle | Yönetici | Kritik işlemlerin ve başarısız girişlerin süzülerek incelenmesi (FR-27) |
  | UC-15 | Tedarikçileri yönet | Yönetici | Tedarikçi ekleme, düzenleme, pasife alma (FR-31) |
  | UC-16 | Satın alma siparişi oluştur | Yönetici | Taslak oluşturma (elle ya da kritik stoktan), düzenleme, gönderme, iptal (FR-32) |
  | UC-17 | Satın alma siparişini teslim al | Depo Personeli, Yönetici | Tam ya da kısmi teslim ve stoğa giriş (FR-32) |
  | UC-18 | Stok sayımı yap | Depo Personeli, Yönetici | Sayım açma, sayılan miktar girme, tamamlama ya da iptal (FR-30) |
  | UC-19 | Bildirimleri görüntüle | Yönetici, Depo Personeli | Okunmamış bildirimler, ilgili sayfaya geçiş, okundu işaretleme (FR-33) |
  | UC-20 | Stok önerilerini değerlendir | Yönetici | Öneriyi onaylama, düzeltme ya da reddetme; satın alma taslağı (FR-39) |
  | UC-21 | Talep tahminlerini üret ve görüntüle | Yönetici (komut ya da API) | Haftalık kategori tahminlerinin üretilmesi ve listelenmesi (FR-38) |
  | UC-22 | Asistana soru sor | Yönetici, Depo Personeli | Türkçe soruyla stok ve rapor bilgisi alma (FR-40) |
  | UC-23 | Stoğa gelince haber ver | Müşteri | Stokta olmayan ürün için talep bırakma ve geri alma (FR-35) |
  | UC-24 | Şüpheli stok çıkışlarını incele | Yönetici | Anomali puanına göre sıralı çıkış listesi (FR-37) |

- **Gerekçe:** Yeni gereksinimlerin kullanım durumu modeline yansıtılması.
- **Kanıt:** D-21 – D-35'teki kanıtlar.

### D-50 · 3.4.2 UC-17 ayrıntısı · Yeni

- **Yer:** UC-08 ayrıntı tablosundan sonra.
- **Yeni metin:**

  > UC-17 Satın alma siparişini teslim al
  >
  > | Alan | Açıklama |
  > |---|---|
  > | Aktör | Depo Personeli (Yönetici de yapabilir) |
  > | Giriş koşulu | Satın alma siparişi "Sipariş Verildi" ya da "Kısmen Teslim Alındı" durumundadır. |
  > | Olay akışı | 1. Aktör satın alma siparişini açar ve "Teslim Al"a basar. 2. Sistem her ürün için kalan miktarı gelen miktar olarak önerir. 3. Aktör eksik gelen ürünlerde miktarı düzeltir ve onaylar. 4. Sistem tek bir işlem içinde siparişi kilitler, gelen miktarları "Satın Alma Girişi" hareketiyle ve siparişe bağlı olarak stoğa ekler. 5. Tüm miktarlar geldiyse sipariş "Teslim Alındı", gelmediyse "Kısmen Teslim Alındı" olur ve durum geçmişine işlemi yapan kişiyle yazılır. |
  > | Çıkış koşulu | Stoklar artmış, teslim alınan ve kalan miktarlar siparişte görünür durumdadır. |
  > | Alternatif akış | 4a. Girilen miktar kalandan fazlaysa sistem hiçbir değişiklik yapmaz ve hata gösterir. 4b. Aynı sipariş için eşzamanlı ikinci teslim alma ilkinin bitmesini bekler ve yalnızca kalan miktarı görür. |

- **Gerekçe:** Satın alma, stoğu artıran yeni ana akıştır; UC-08 ile aynı ayrıntıda tanımlandı.
- **Kanıt:** `docs/api.md`, "Tedarikçiler ve satın alma" (`RECEIPT_EXCEEDS_REMAINING`, eşzamanlı teslim alma); `backend/tests/test_purchase_orders.py`; `docs/kullanici-kilavuzu.md`, "Satın alma siparişini teslim alma".

### D-51 · 3.4.3 Nesne Modeli, mevcut sınıflar · Değişti

- **Eski metin (özet):** Ürün: "SKU, ad, açıklama, satış fiyatı, maliyet, stok, minimum stok, görsel, aktif mi"; Stok Hareketi: "işlem türü (giriş/çıkış) ..."
- **Yeni metin:** İlgili satırlar aşağıdakiyle değiştirilir:

  | Sınıf | Temel nitelikler | İlişkiler |
  |---|---|---|
  | Kullanıcı | ad soyad, e-posta, şifre özeti, rol, aktif mi, kayıt tarihi, token sürümü | Bir rolü vardır; müşteri rolündeyse bir Müşteri kaydıyla eşleşir. |
  | Ürün | SKU, ad, açıklama, satış fiyatı, maliyet, stok, minimum stok, yeniden sipariş noktası, tedarik süresi, görsel, aktif mi, kaynak | Bir Kategoriye aittir; bir varsayılan Tedarikçisi olabilir; birçok Stok Hareketi, Sipariş Kalemi ve Satın Alma Kalemi ile ilişkilidir. |
  | Stok Hareketi | işlem türü (giriş, çıkış, sipariş çıkışı, iptal iadesi, sayım fazlası, sayım eksiği, satın alma girişi), miktar, önceki stok, yeni stok, açıklama, tarih | Bir Ürüne ve işlemi yapan bir Kullanıcıya bağlıdır; siparişten doğduysa bir Siparişe, satın almadan doğduysa bir Satın Alma Siparişine bağlıdır. |
  | Müşteri | ad, e-posta, telefon, firma adı, adres, şehir, davet kodu özeti, davet kodu son geçerlilik tarihi, kaynak | Birçok Sipariş verir. |
  | Sipariş | sipariş kodu, durum, toplam tutar, ödeme yöntemi, not, takip numarası, kargo firması, oluşturma ve güncelleme tarihi, kaynak | Bir Müşteriye aittir; bir veya daha fazla Sipariş Kalemi içerir. |

- **Gerekçe:** FR-02, FR-06, FR-10, FR-19, FR-26, FR-28, FR-30, FR-32.
- **Kanıt:** `backend/migrations/versions/0005_customer_invite_codes.py`, `0007_user_token_version.py`, `0012_order_shipment_tracking.py`, `0015_product_reorder_point.py`, `0018_suppliers_and_purchase_orders.py`; `docs/api.md`, Stok (hareket türleri); `docs/mimari.md`, "Veri modeli".

### D-52 · 3.4.3 Nesne Modeli, yeni sınıflar · Yeni

- **Yer:** Sipariş Kalemi satırından sonra.
- **Yeni metin:**

  | Sınıf | Temel nitelikler | İlişkiler |
  |---|---|---|
  | Tedarikçi | ad, yetkili, telefon, e-posta, adres, not, aktif mi | Birçok Ürünün varsayılan tedarikçisidir; birçok Satın Alma Siparişi alır. |
  | Satın Alma Siparişi | kod, durum, sipariş tarihi, beklenen teslim tarihi, not, gönderme, teslim ve iptal tarihi | Bir Tedarikçiye aittir; bir veya daha fazla Satın Alma Kalemi içerir; durum geçmişi işlemi yapan Kullanıcıyla tutulur; teslimlerden Stok Hareketleri doğar. |
  | Satın Alma Kalemi | miktar, birim maliyet, teslim alınan miktar | Bir Satın Alma Siparişine ve bir Ürüne bağlıdır. |
  | Stok Sayımı | durum (açık, tamamlandı, iptal), not, açılış, tamamlanma ve iptal tarihi | Birçok Sayım Satırı içerir; açan ve kapatan Kullanıcıya bağlıdır. |
  | Sayım Satırı | sistem stoğu, hazırlanan siparişlerdeki miktar, sayılan miktar, fark, giriş zamanı | Bir Stok Sayımına ve bir Ürüne bağlıdır; fark varsa bir Stok Hareketine bağlanır. |
  | Bildirim | tür, başlık, metin, bağlantı, oluşturma tarihi, okunma tarihi | Alıcı Kullanıcıya bağlıdır; ilgili kayda (ürün, satın alma siparişi, öneri) bağlantı verir. |
  | İşlem Kaydı | olay türü, kayıt türü ve kimliği, eski değer, yeni değer, istemci adresi, tarih | İşlemi yapan Kullanıcıya bağlıdır (başarısız girişte boş). |
  | Talep Tahmini | tahmin edilen hafta, ufuk, model adı, %10, %50 ve %90 kantilleri | Bir Kategoriye bağlıdır. |
  | Stok Önerisi | önerilen miktar, düzeltilmiş miktar, gerekçe, durum (bekliyor, onaylandı, düzeltildi, reddedildi), karar notu, karar tarihi | Bir Ürüne ve Kategoriye, kararı veren Kullanıcıya bağlıdır. |
  | Stok Talebi | istenen miktar, talep tarihi, stoğa girdiğinin bildirildiği tarih, müşterinin bildirimi gördüğü tarih | Bir Müşteriye ve bir Ürüne bağlıdır. |
  | Birliktelik Kuralı | support, confidence, lift, birlikte sipariş sayısı | İki Ürün ya da iki Kategori arasındadır. |

- **Gerekçe:** FR-27, FR-30 – FR-35, FR-38, FR-39.
- **Kanıt:** `backend/migrations/versions/0008_audit_logs.py`, `0009_demand_requests.py`, `0013_stock_counts.py`, `0016_associations.py`, `0017_forecasts.py`, `0018_suppliers_and_purchase_orders.py`, `0019_notifications.py`, `0020_stock_recommendations.py`; `backend/app/models/`; `docs/mimari.md`, "Veri modeli".

### D-53 · 3.4.4 Dinamik Model, sipariş · Değişti

- **Eski metin (özet):** "Hazırlanıyor – Kargoya ver (Depo Personeli, Yönetici) – Kargolandı – Yok"
- **Yeni metin:** Bu satır aşağıdakiyle değiştirilir ve tablonun altına not eklenir:

  | Mevcut durum | Olay (yapan) | Yeni durum | Stok etkisi |
  |---|---|---|---|
  | Hazırlanıyor | Kargoya ver; takip numarası girilir (Depo Personeli, Yönetici). Toplu kargolamada numara sonradan eklenebilir. | Kargolandı | Yok |

  > Kargolandı durumundaki siparişin takip numarası ve kargo firması düzeltilebilir; bu işlem durumu değiştirmez ve işlem geçmişine yazılır. Olist'ten aktarılan siparişlerde hiçbir geçişe izin verilmez.

- **Gerekçe:** FR-19, FR-28, FR-29.
- **Kanıt:** `docs/api.md`, Siparişler (`POST /orders/{order_id}/ship`, `PUT /orders/{order_id}/shipment`, `POST /orders/bulk-ship`); `docs/mimari.md`, "Sipariş onayı" (Olist siparişleri).

### D-54 · 3.4.4 Dinamik Model, satın alma siparişi · Yeni

- **Yer:** Sipariş durum tablosundan sonra.
- **Yeni metin:**

  > Satın alma siparişinin yaşam döngüsü aşağıdaki geçişlerle tanımlanır. Tabloda olmayan hiçbir geçişe izin verilmez.

  | Mevcut durum | Olay (yapan) | Yeni durum | Stok etkisi |
  |---|---|---|---|
  | – | Taslak oluşturulur (Yönetici) | Taslak | Yok |
  | Taslak | Gönder (Yönetici) | Sipariş Verildi | Yok |
  | Sipariş Verildi, Kısmen Teslim Alındı | Teslim al, kalanın bir kısmı (Depo Personeli, Yönetici) | Kısmen Teslim Alındı | Gelen miktar stoğa eklenir |
  | Sipariş Verildi, Kısmen Teslim Alındı | Teslim al, kalanın tamamı (Depo Personeli, Yönetici) | Teslim Alındı | Gelen miktar stoğa eklenir |
  | Taslak, Sipariş Verildi, Kısmen Teslim Alındı | İptal et (Yönetici) | İptal | Yok; teslim alınmış miktarlar stokta kalır |

- **Gerekçe:** FR-32.
- **Kanıt:** `docs/api.md`, "Tedarikçiler ve satın alma" (durumlar ve uçlar); `backend/tests/test_purchase_orders.py`.

### D-55 · 3.4.5 Gezinme Yolları ve Ekran Modelleri · Değişti

- **Eski metin (özet):** Rol bazlı gezinme tablosu ve "Yönetim ekranları, Ant Design ProLayout ile sol menülü tek bir düzende sunulur ..." paragrafı.
- **Yeni metin:** Tablo ve paragraf aşağıdakiyle değiştirilir:

  | Rol | Gezinme yolu |
  |---|---|
  | Tüm kullanıcılar | Giriş → (rolüne göre) ana sayfa · Kayıt Ol (isteğe bağlı davet kodu) → Giriş · Kullanıcı menüsü → Profilim · Şifre Değiştir · Görünüm (Açık, Koyu, Sistem) · Çıkış Yap |
  | Yönetici | Genel: Genel Bakış · ERP Asistanı · Raporlar → Excel'e aktar · Katalog: Ürünler (liste → ürün ekle/düzenle → ürün detayı ve stok geçmişi) · Kategoriler · Stok: Stok İşlemleri · Stok Hareketleri · Kritik Stok (→ satın alma taslağı) · Stok Önerileri · Stok Sayımı (liste → sayım detayı) · Satın Alma: Satın Alma Siparişleri (liste → detay → gönder / teslim al / iptal) · Tedarikçiler · Satış: Siparişler (liste → sipariş detayı → onayla / kargoya ver / teslim edildi / iptal; yeni sipariş; toplama listesi) · Müşteriler (liste → müşteri detayı, sipariş geçmişi, davet kodu) · Yönetim: Kullanıcılar (liste → rol ata / pasife al) · İşlem Geçmişi · Bildirim zili |
  | Depo Personeli | ERP Asistanı · Katalog: Ürünler · Stok: Stok İşlemleri (ürün ara ya da barkod tara → stok girişi/çıkışı) · Stok Hareketleri · Kritik Stok · Stok Sayımı · Satın Alma: Satın Alma Siparişleri (→ teslim al) · Tedarikçiler · Satış: Siparişler (Hazırlanıyor listesi → kargoya ver ya da toplama listesi → toplu kargo) · Bildirim zili |
  | Müşteri | Ürünler (arama, kategori ve fiyat filtresi → ürün detayı, birlikte alınan ürünler → sepete ekle ya da stoğa gelince haber ver) · Sepet → Siparişi tamamla · Siparişlerim → sipariş detayı (kargo takip numarası, tahmini teslim) → iptal (yalnızca Onay Bekliyor) |

  > Yönetim ekranları sol menülü tek bir düzende sunulur: üst çubukta bildirim zili ve kullanıcı menüsü, sol menüde Genel, Katalog, Stok, Satın Alma, Satış ve Yönetim gruplarına ayrılmış ve role göre görünen sayfalar, içerik alanında filtrelenebilir ve sayfalı tablolar (ProTable) yer alır. Dar ekranda sol menü gizlenir ve menü düğmesiyle açılan bir panelde gösterilir. Ekleme ve düzenleme işlemleri çoğunlukla sayfadan ayrılmadan açılan form pencerelerinde yapılır. Müşteri arayüzü, ürün kartlarından oluşan bir katalog sayfası, ürün detayı, sepet ve sipariş takip sayfalarından oluşur.

- **Gerekçe:** Yeni ekranlar ve gruplu menü; sol menü artık ProLayout ile değil uygulamanın kendi düzen bileşeniyle çizilir.
- **Kanıt:** #54; `frontend/src/layouts/navigation.tsx`, `frontend/src/layouts/AdminLayout.tsx`, `frontend/src/layouts/SideNav.tsx`; `frontend/src/routes/router.tsx`; `docs/kullanici-kilavuzu.md`, "Ekran düzeni", "Depo Personeli", "Yönetici".

### D-56 · 4. Sözlük, mevcut terimler · Değişti

- **Eski metin (özet):** Kritik stok: "Mevcut stoğu, ürün için tanımlanan minimum stok seviyesinin altına düşmüş ürün durumu." Stok hareketi: "(giriş, çıkış, sipariş, iptal)". Talep tahmini: "(bitirme projesi kapsamında planlanmıştır)".
- **Yeni metin:** Üç satır aşağıdakiyle değiştirilir:

  | Terim | Tanım |
  |---|---|
  | Kritik stok | Stoğu sıfırdan büyük ama kritik eşiğin altında olan aktif ürün durumu. Stoğu sıfır olan ürün kritik değil "Stokta Yok" sayılır. |
  | Stok hareketi | Bir ürünün stok miktarını değiştiren her işlemin (giriş, çıkış, sipariş çıkışı, iptal iadesi, sayım fazlası, sayım eksiği, satın alma girişi) kaydı. |
  | Talep tahmini | Geçmiş satış verisinden gelecek dönemlerde bir ürüne ya da kategoriye olacak talebin tahmin edilmesi. 1. dönemde kategori bazında haftalık tahmin servisi eklenmiştir; kapsamlı tahmin bitirme projesinde geliştirilecektir. |

- **Gerekçe:** FR-10, FR-30, FR-32, FR-38.
- **Kanıt:** `docs/api.md`, Stok ve Tahminler; `docs/kullanici-kilavuzu.md`, "Kritik stok".

### D-57 · 4. Sözlük, yeni terimler · Yeni

- **Yer:** Sözlük tablosunun sonuna.
- **Yeni metin:**

  | Terim | Tanım |
  |---|---|
  | Kritik eşik | Kritik stok kararında kullanılan miktar: dinamik yeniden sipariş noktası açık ve hesaplanmışsa yeniden sipariş noktası, değilse ürün kartında girilen kritik eşik. |
  | Yeniden sipariş noktası | Ürünün satış geçmişinden, tedarik süresi boyunca beklenen talebin üst kantili olarak hesaplanan kritik eşik. |
  | Tedarik süresi | Bir ürünün tedarikçiye sipariş verildikten sonra gelmesi için beklenen gün sayısı. |
  | Tedarikçi | Ürünlerin satın alındığı firma. |
  | Satın alma siparişi | Tedarikçiye verilen ürün siparişi; teslim alındığında stoğu artırır. |
  | Stok sayımı | Raftaki miktarın sayılıp sistemdeki beklenen miktarla karşılaştırılması ve farkın stoğa işlenmesi. |
  | Sayım farkı | Sayılan miktar ile rafta beklenen miktar (sistem stoğu + hazırlanan siparişlerdeki miktar) arasındaki fark. |
  | Toplama listesi | Seçilen siparişlerin kalemlerinin ürün başına toplandığı, depoda ürünleri raftan almak için kullanılan liste. |
  | Takip numarası | Kargo firmasının gönderiye verdiği, müşterinin kargoyu izlemesini sağlayan numara. |
  | Tahmini teslim aralığı | Kargo tarihinden sonraki 1. ile 3. iş günü arasındaki tarih aralığı. |
  | Davet kodu | Yöneticinin, hesabı olmayan bir müşteri kaydı için ürettiği tek kullanımlık, süreli kod; müşterinin kayıt olurken hesabını bu kayda bağlamasını sağlar. |
  | İşlem geçmişi | Kritik yönetim işlemlerinin ve başarısız giriş denemelerinin kim tarafından, ne zaman, hangi değerden hangi değere yapıldığının kaydı (denetim günlüğü). |
  | Bildirim | Yönetici ve depo personeline uygulama içinde gösterilen uyarı (kritik stok, geciken satın alma, onay bekleyen öneri). |
  | Stok önerisi | Tahmine ve stok durumuna göre bir ürün için önerilen sipariş miktarı; yönetici onayıyla satın alma taslağına dönüşür. |
  | Kantil | Bir dağılımda belirli bir oranın altında kalan değer; örneğin %90 kantili, talebin %90 olasılıkla aşılmayacağı miktardır. |
  | Birliktelik kuralı | Siparişlerde iki ürünün ya da kategorinin birlikte alınma sıklığını support, confidence ve lift ölçüleriyle ifade eden kural. |
  | Anomali puanı | Bir stok çıkışının olağandışılığını 0 ile 1 arasında gösteren puan; 0,5 ve üzeri şüpheli sayılır. |
  | ERP Asistanı | Yönetici ve depo personelinin stok ve raporlarla ilgili Türkçe sorularını tanımlı okuma işlemlerine yönlendiren ekran. |
  | Ciro | Hazırlanıyor, Kargolandı ya da Tamamlandı durumundaki siparişlerin tutarı; Onay Bekliyor ve İptal siparişleri ciroya girmez. |

- **Gerekçe:** Yeni gereksinimlerde ve ekranlarda kullanılan terimler.
- **Kanıt:** D-11, D-21 – D-35'teki kanıtlar; `backend/app/domain/revenue.py` ve `backend/tests/test_revenue_rule.py` (ciro); `docs/api.md`, Stok (anomali puanı eşiği).

---

## Ekip kontrol etmeli

- 1.1 satırındaki "Yazar" alanı ve belgeyi hazırlayan kişinin adı.
- "Stok onayda düşer" kararı GAB 1.0'da (FR-14, 1.3 Stok tutarlılığı, 3.4.4) zaten bu şekilde yazılıdır; 1.1'de yalnızca sonuçları netleştirildi (D-12). Ekipte daha önce farklı bir karar (ör. sipariş anında düşme) konuşulduysa ve bunun belgeye girmesi isteniyorsa kaynağı belirtilmeli; depoda böyle bir metin bulunamadı.
- Yeni gereksinimlerin önceliği için "1. dönemde eklendi" ifadesinin danışmana uygun olup olmadığı (D-06). Talimat ve öneri formu bu işleri 2. döneme bırakıyor; Final Raporu 5.4'teki açıklamayla tutarlı anlatılmalı.
- FR-38, FR-39 ve FR-40'ın "Yapay zeka" alanında mı, yoksa "Stok" ve "Rapor" alanlarında mı yer alacağı. 1.0'da "Yapay zeka" alanı yalnızca bitirme projesi gereksinimleri için kullanılmıştı.
- Stok önerileri (FR-39) ve ERP Asistanı (FR-40) metinleri `dev` dalındaki koda göre yazıldı. Bu iki özellikle ilgili açık düzeltme dalı (`fix/recommendations-and-assistant`) birleşirse metinler yeniden karşılaştırılmalı.
- ERP Asistanı `dev`'e PR açılmadan doğrudan birleştirildi (commit `1a09d37` – `e9baa5b`); kanıt olarak PR numarası yok. İstenirse sonradan bir inceleme PR'ı açılıp numarası eklenmeli.
- Anomali tespiti (FR-37) ve tahmin üretimi (FR-38) yalnızca API ucu ve komut olarak vardır, arayüz ekranı yoktur. Gezinme yollarında (D-55) bu yüzden yer almadılar; UC-21 ve UC-24'ün aktörü buna göre okunmalı.
- `docs/kullanici-kilavuzu.md` ERP Asistanı, Stok Önerileri, barkod okutma, tema seçimi ve "stoğa gelince haber ver" için henüz bölüm içermiyor; kılavuz güncellenince D-36, D-55 ve yeni FR'lerin kanıtına kılavuz bölümleri eklenmeli.
- D-38'deki performans değerleri okuma ağırlıklı bir yük testinden ve tek makineden alındı; Final Raporu 3.2 ve 7.3 ile aynı değerler kullanıldı. Teslimden önce yeni ölçüm yapılırsa iki belge birlikte güncellenmeli.
- 3.3.1'deki SUS ölçümü (Deney 3) yapıldığında sonuç D-36'daki "Durum (1.1)" notuna yazılmalı; Final Raporu 9.1 Hedef 5 ile aynı değer kullanılmalı.
- D-42'deki demo videosu durumu teslim gününe göre güncellenmeli.
- Senaryo 4 ve Senaryo 5 (D-45, D-46) GAB 1.0'daki senaryolar gibi örnek kişilerle yazıldı (Ayşe, Elif, Can); kullanılabilirlik testindeki görevlerle çelişmediği kontrol edilmeli.
- Word belgesinde içindekiler, sayfa numaraları ve tablo biçimleri güncellendikten sonra PDF yeniden alınmalı; Final Raporu 3. bölümdeki "GAB'ın son sürüme güncellenmesi yapıldı mı" maddesi "1.1" olarak kapatılmalı.
