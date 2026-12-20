# Değişiklik Günlüğü

Bu projedeki önemli değişiklikler bu dosyada tutulur.
Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/) yaklaşımını izler.
Her satırın sonunda ilgili PR numarası yer alır.

## [Yayımlanmamış]

### Eklenenler

- Kritik Stok sayfasında "Kritik" ve "Tükenenler" sekmeleri ile stoğu 0 olan aktif ürünleri listeleyen `GET /stock/out-of-stock` (#187)
- Stok giriş penceresinde ürünün bekleyen satın alma siparişi için bilgi kutusu ve bağlantı; satın alma listesine `product_id` filtresi (#186)
- Sipariş detayında eksik stok kapanınca "Stok yeterli, siparişi şimdi onaylayabilirsiniz" bildirimi ve "Onayla" düğmesi (#185)
- Mağazada kategori arama, en çok ürünü olan 8 kategori ve "Tüm kategoriler (N)" bağlantısı (#188)
- Demo verisindeki deney kayıtlarını silmeden gizleyen `--deactivate-pilot` seçeneği (#176)
- Yönetici sipariş listesinde onay bekleyen siparişler için "Stok" sütunu (#173)
- Sipariş detayındaki stok uyarısından doğrudan stok girişi (#178)
- Ürün kodu, kritik eşik, min. stok ve eksik miktar için açıklama simgeleri (#181)
- Proje iskeleti: kök `.gitignore`, sabitlenmiş bağımlılıklar, Docker Compose ve test kurulumu (#10, #11)
- Yeni veri modeli, Alembic migration'ları ve başlangıç verisi (#13)
- JWT kimlik doğrulama, rol denetimi ve kullanıcı yönetimi (#14, #30)
- TypeScript ve Ant Design ön yüz iskeleti; giriş, kayıt, profil ve hata ekranları (#15, #16)
- Kategori ve ürün uçları ile ekranları (#17, #19)
- Stok hareketleri, kritik stok uçları ve ekranları (#20, #21)
- Durum geçişli ve stok kilitli siparişler ile ekranları (#22, #23)
- Müşteri yönetimi uçları ve ekranları (#24, #25)
- Gösterge paneli (#26, #27)
- Müşteri kataloğu, müşteri siparişleri ve mağaza ekranı (#28, #29)
- Satış, stok ve sipariş raporları ile rapor ekranları (#31, #32, #33, #34)
- Olist veri kümesi içe aktarımı; `--shift-to-today` ve satışa dayalı başlangıç stoku (#35, #70)
- Stok kilitleme deneyi ve deney araçları (#36, #39)
- Mavi tasarım sistemi ve gruplanmış gezinme (#54)
- Demo verisinin temizlenmesi ve örnek sipariş üretimi (#58)
- Tükenen ürün için stoğa girince haber verme talebi (#69)
- Toplu toplama listesi ve toplu kargolama (#80)
- Açık, koyu ve sistem teması (#81)
- Kategori bazında haftalık satış serisi (#82)
- Kaçırılan talebin tahmin serisine ayrı sütun olarak eklenmesi (#84)
- Kargo takip numarası ve tahmini teslim tarihi (#85)
- Stok sayımı ve fark kaydı (#86)
- Talep tahmini deneyi, model karşılaştırması ve envanter politikası simülasyonu (#89, #90)
- Dinamik yeniden sipariş noktası (#91)
- Haftalık talep tahmini işi ve tahmin uçları (#92)
- Stok hareketi anomali tespiti ve yapay hata yakalama raporu (#93)
- Birlikte alınan ürünler önerisi (#99)
- Tedarikçiler, satın alma siparişleri ve bildirim merkezi (#100)
- Stok Önerileri ekranı ve servisi (#101)
- Stok İşlemleri ekranında kamera ile barkod/SKU okutma (#104)
- Canlı demo hazırlama ve sıfırlama komutları, ön yüz CSP başlığı (#124)

### Değişenler

- "Min. Stok" ve "Minimum Stok" bütün ekranlarda ve belgelerde "Kritik eşik" oldu; menüdeki kritik stok rozeti gerçek sayıyı gösterir (#187)
- Stok penceresinde "Gelen adet" / "Çıkan adet" etiketi, açıklama notu ve her zaman görünen stok önizlemesi (#186)
- Kargoya Ver penceresinde takip numarası biçim ipucu ve "Kargo Firması (isteğe bağlı)"; kamera kullanılamayınca barkod penceresi doğrudan elle girişi açar (#186)
- Kayıt ve şifre değiştirme formunda kural işaretleri yazmadan önce nötr, kırmızı çarpı yalnızca gönderme denemesinden sonra; onay kutusu uyarısı netleşti (#188)
- Kayıt ve şifre değiştirme formunda şifre alanının kırmızı hata yazısı da yalnızca ilk gönderme denemesinden sonra görünür (#189)
- Tarayıcı kamerayla barkod algılamayı desteklemiyorsa barkod penceresi kamera izni istemeden doğrudan elle girişi açar (#190)
- Mağazada kodlu Olist ürün adları okunur biçimde gösterilir, ör. "Ayakkabı (ürün 002159)" (#188)
- Satış raporunda "Kategori filtresi" etiketi ve ipucu, "Gruplama (satırlar neye göre toplansın)" başlığı, tek satırlık rapor notu; Excel düğmeleri her yerde "Excel'e Aktar" (#185)
- Mağazada "Sepetim" yazısı, büyük sepet rozeti ve "Sepete eklendi" bildirimi; adet kutusunda etiket ile − ve + düğmeleri (#172)
- Kayıt sayfası sıkılaştırıldı; isteğe bağlı alanlar işaretlendi, şifre kuralları yazarken gösteriliyor (#174)
- Depo personeli menüsünde siparişler "Sevkiyat" grubunda; kargo penceresinde son kullanılan firma seçili geliyor (#175)
- Asistan depo personeline yalnızca yetkili olduğu hazır soruları gösteriyor (#177)
- Stok giriş/çıkış penceresinde belirgin sekme, seçime göre başlık ve önceki/yeni değeri yazan bildirim (#178)
- Satış raporunda gruplama düğmeleri, tablonun üstünde gruplama açıklaması ve Excel uyarısı (#179)
- Sepet özetinde "Fiyatlara KDV dahildir" notu; son kullanılan ödeme yöntemi seçili geliyor (#180)
- Bağımlılık güncellemeleri: FastAPI, Uvicorn, bcrypt, Ruff, Vitest, React Query, Ant Design Plots, Playwright (#182)
- Sayfaya özgü liste istatistikleri ve işletim düzeltmeleri (#47)
- Üretim Compose dosyası, Docker sağlamlaştırması ve CI kapıları (#48)
- Kimlik doğrulama, giriş sınırlama ve yapılandırma sağlamlaştırması (#57)
- Başlangıç stoku stok defteri üzerinden işleniyor (#66)
- Kullanılmayan kodlar ve tekrarlanan repository metotları temizlendi (#67)
- Sipariş oluşturma tek modülde toplandı (#71)
- Migration'lar arka uçtan önce tek seferlik bir serviste çalışıyor (#76)
- Müşteri sipariş istatistikleri önceden hesaplanıyor (#77)
- Sayfa parçaları yalnızca yetki denetimi geçtikten sonra yükleniyor (#78)
- Ciro kuralı ortak modüle, sorgular repository katmanına taşındı (#83)
- Sipariş kodu sırası her yıl sıfırlanıyor (#95)
- Mutasyonlar `useApiMutation` ile tek desende (#96)
- Ortak ön yüz bileşenleri ve query key düzeni (#97)
- Bağımlılık güncellemeleri (#108, #120)

### Düzeltilenler

- Python 3.12'de katalog repository içe aktarımı (#18)
- Bağlantı havuzu ayarları, JSON hata yanıtları ve yük altında bağlantı kilitlenmesi (#37, #38)
- Elektronik tablo formül enjeksiyonu önlendi (#44)
- Eşzamanlılık hataları, tekil indeksler ve yapılandırma denetimleri (#46)
- Ön yüzde hata durumları, URL filtreleri ve rota bölme (#51)
- Klavye erişimi, kontrast ve metinler (#53)
- Sayılarda Türkçe binlik ayırıcı ve biçimlendirme tutarlılığı (#55, #59, #131)
- Davet süresi UTC olarak saklanıyor (#60)
- Başlangıç stoku etiketinin yazımı (#64)
- Kullanıcı ve müşteri için ortak 100 karakterlik ad sınırı (#68)
- İnceleme sonrası giriş sınırlama ve proxy güveni sağlamlaştırıldı (#73)
- Olist iptal siparişlerinde iptal tarihi (#75)
- Hatalı stok işleminde satır kilidi hemen bırakılıyor (#87)
- Kantil düzeyi 0 ile 1 arasında doğrulanıyor (#98)
- Stok önerileri ve asistanda bulunan hatalar (#122)
- Asistan uçları yalnızca personele açık (#128)
- Ürün görsel adresi yalnızca https (#129)

### Kaldırılanlar

- Render ve Vercel yayın tanımları (`render.yaml`, `frontend/vercel.json`) ve kurulum belgesindeki "Yayına alma" bölümü kaldırıldı

### Güvenlik

- OWASP Top 10 incelemesi, erişim testleri ve güvenlik başlıkları (#42)
- Güvenlik kontrolü dönem sonu için yenilendi (#126)

### Testler

- Uçtan uca senaryo testleri ve Playwright sipariş akışı (#40, #65)
- Ön yüz kapsam raporu ve ek testler (#43, #52)
- Eşzamanlılık testleri yalıtıldı ve takılmada hızlı başarısız oluyor (#79)
- Satın alma teslim alma ve stok sayımı uçtan uca senaryoları (#127)

### Belgeler

- Kullanıcı kılavuzu: kayıt ekranındaki şifre göster/gizle simgesi ve yöneticinin sipariş iptal onay penceresi eklendi; menü grup adları ve stok penceresi başlıkları ekrandaki yazımla eşitlendi
- README Türkçe ve İngilizce olarak yeniden düzenlendi: logo, ekran görüntüleri, rollere göre özellikler ve hızlı başlangıç; ayrıntılı kurulum ve işletim bölümleri `docs/kurulum-ve-isletim.md` dosyasına taşındı (#193)
- Kullanıcı kılavuzu: role göre menü grupları, "Stok girişi yap" akışı, iki yerden sipariş iptali, kritik eşik ve Tükenenler sözlüğü, satın alma teslim alma önceliği; ekran görüntüleri yenilendi ve 10 yeni ekran eklendi (#191)
- Kullanıcı kılavuzu ekran görüntüleri güncel Amberp temasıyla yeniden çekildi
- API özeti, kullanıcı kılavuzu ve lisans listesi (#41, #45)
- Deney sonuçları: post-hoc testler, etki büyüklükleri, geçerlilik tehditleri ve yeniden çalıştırmalar (#49, #72, #88)
- Kullanıcı kılavuzu ekran görüntüleri ve güncellemeleri (#50, #63, #74, #125)
- MIT lisansı ve mimari özeti (#61, #62)
- PR şablonuna inceleme adımları (#119)
- Final raporu, demo videosu senaryosu ve sunum taslakları (#121)
- Gereksinim analiz belgesi 1.1 değişiklik listesi (#123)
- SUS-TR uyarlaması, oturum planı ve form kurulumu (#130)

### CI

- Pull request'lerde arka uç lint ve testleri (#12)
