# Mimari

Bu belge sistemin bileşenlerini, arka ucun katmanlarını, sipariş onayının akışını ve ana veri modelini özetler. Diyagramlar Mermaid ile yazılmıştır; GitHub dosyayı açarken çizer.

## Bileşenler

Önyüz tüm API isteklerini `/api` önekiyle gönderir (`frontend/src/api/client.ts`). Bu önek geliştirmede Vite geliştirme sunucusunda, üretimde nginx'te kaldırılır ve istek arka uca iletilir. Kimlik doğrulama `Authorization: Bearer <token>` başlığıyla yapılır; çerez kullanılmaz.

```mermaid
flowchart LR
    B["Tarayıcı<br/>React + Ant Design"]

    subgraph DEV["Geliştirme (docker-compose.yml)"]
        V["Vite geliştirme sunucusu<br/>:5173<br/>/api önekini kaldırıp iletir"]
    end

    subgraph PROD["Üretim (docker-compose.prod.yml)"]
        N["nginx<br/>derlenmiş dist dosyalarını sunar<br/>/api/ isteklerini iletir"]
    end

    API["FastAPI arka uç<br/>uvicorn :8000"]
    DB[("PostgreSQL 16")]

    B -- "sayfa ve /api istekleri" --> V
    B -- "sayfa ve /api istekleri" --> N
    V -- "HTTP" --> API
    N -- "HTTP (backend:8000)" --> API
    API -- "SQLAlchemy + psycopg" --> DB
```

- **Geliştirme:** Vite, `/api` ile başlayan istekleri `VITE_API_PROXY_TARGET` adresine (varsayılan `http://localhost:8000`) iletir (`frontend/vite.config.ts`). Arka uç ve veritabanı portları da bilgisayara açılır.
- **Üretim:** `frontend/Dockerfile.prod` önyüzü derler, nginx `dist` çıktısını sunar ve bilinmeyen yolları `index.html`'e yönlendirir. `/api/` istekleri önek kaldırılarak `http://backend:8000/` adresine iletilir (`frontend/nginx.conf`). Dışarıya yalnızca nginx açılır; veritabanı ve arka uç port açmaz.

## Arka uç katmanları

Arka uç (`backend/app/`) katmanlıdır. Her katman yalnızca altındaki katmanı kullanır.

```mermaid
flowchart TB
    C["controllers/<br/>HTTP uç noktaları, rol denetimi"]
    S["services/<br/>iş kuralları, işlem sınırları"]
    R["repositories/<br/>sorgular"]
    M["models/<br/>SQLAlchemy tabloları"]
    SC["schemas/<br/>Pydantic istek ve yanıt modelleri"]
    DB[("PostgreSQL")]

    subgraph CORE["core/"]
        DEPS["deps.py<br/>get_current_user, require_roles"]
        SEC["security.py<br/>şifre özeti, JWT"]
        ERR["errors.py<br/>AppError ve hata yanıtları"]
        CLK["clock.py<br/>İstanbul saatine göre tarih sınırları"]
        DBM["database.py<br/>oturum, get_db"]
    end

    LED["services/stock_ledger.py<br/>stok değiştiren tek yer"]
    AUD["services/audit.py<br/>işlem geçmişi kaydı"]

    C --> S
    S --> R
    R --> M
    M --> DB
    C -.-> SC
    S -.-> SC
    C -.-> DEPS
    DEPS -.-> SEC
    S --> LED
    S --> AUD
    LED --> M
    S -.-> ERR
    S -.-> CLK
```

| Klasör ya da modül | Görevi |
|---|---|
| `controllers/` | FastAPI yönlendiricileri. İsteği doğrular, `Depends` ile kullanıcıyı ve rolü denetler, ilgili servisi çağırır. |
| `services/` | İş kuralları: sipariş durum makinesi, stok işlemleri, raporlar, kullanıcı ve müşteri işlemleri. Commit servis katmanında yapılır. |
| `repositories/` | Veritabanı sorguları: liste, arama ve filtreler, mağaza, rapor ve panel sorguları; satır kilitleri (ör. `OrderRepository.lock`). Mağaza, rapor ve panel servisleri sorgu yazmaz, repository çağırır. |
| `domain/` | Birden çok katmanın paylaştığı iş kuralları; ör. `revenue.py` ciroya giren sipariş durumları (karar 6). |
| `models/` | SQLAlchemy tabloları ve enum'lar. Şema Alembic göçleriyle (`backend/migrations/`) yönetilir. |
| `schemas/` | Pydantic istek ve yanıt modelleri. |
| `core/deps.py` | Bearer token'ı çözer, kullanıcıyı yükler; token sürümü (`token_version`) eşleşmiyorsa ya da hesap pasifse 401 döner. `require_roles` rol denetimi yapar. |
| `core/security.py` | bcrypt ile şifre özeti, JWT üretme ve çözme. |
| `core/errors.py` | `AppError` sınıfları ve hata gövdesi (`code`, `message`, `details`). |
| `core/clock.py` | İş yerinin saat dilimine (Europe/Istanbul) göre gün, hafta ve ay sınırları. |
| `services/stock_ledger.py` | Stok miktarını değiştiren tüm işlemler (elle giriş ve çıkış, sipariş onayı, iptal iadesi) buradan geçer; kilit stratejisini (`STOCK_STRATEGY`) uygular ve stok hareketini yazar. |
| `services/audit.py` | Yönetim işlemlerini (rol ve durum değişikliği, fiyat değişikliği, sipariş iptali, başarısız giriş) `audit_logs` tablosuna yazar. |

## Sipariş onayı

Yönetici sipariş detayında ya da listede **Onayla** düğmesine basıp onay penceresini kabul ettiğinde aşağıdaki akış çalışır. Onay tek bir veritabanı işlemidir: bir kalemde bile stok yetmezse hiçbir şey değişmez ve tüm eksik kalemler birlikte bildirilir.

```mermaid
sequenceDiagram
    autonumber
    actor Y as Yönetici
    participant UI as Önyüz
    participant C as order_controller
    participant S as OrderService
    participant L as stock_ledger
    participant DB as PostgreSQL

    Y->>UI: Onayla, ardından onay penceresinde Onayla
    UI->>C: POST /orders/{id}/approve
    C->>C: admin_only (token ve rol denetimi)
    C->>S: transition(APPROVE)
    S->>DB: Sipariş satırı SELECT ... FOR UPDATE
    S->>S: Durum Onay Bekliyor mu, rol yetkili mi?
    S->>L: lock_products(ürün kimlikleri)
    alt pessimistic (varsayılan)
        L->>DB: Ürün satırları kimlik sırasıyla SELECT ... FOR UPDATE
    else optimistic
        L->>DB: Ürünlerin güncel hali kilitsiz okunur
    end
    L-->>S: Ürünler
    S->>S: Her kalem için miktar > stok mu?
    alt En az bir kalemde stok yetersiz
        S-->>C: InsufficientStockError (tüm eksikler)
        C-->>UI: 409 INSUFFICIENT_STOCK, details: eksik kalemler
        UI-->>Y: Eksik ürünler penceresi
    else Tüm kalemlerde stok yeterli
        loop Her kalem
            S->>L: apply_movement(ORDER_OUT)
            L->>L: Stoğu düş, stok hareketi ekle
        end
        S->>S: Durum Hazırlanıyor, approved_at, durum geçmişi satırı
        S->>L: commit_stock_changes
        L->>DB: COMMIT
        alt optimistic ve araya başka yazma girdi
            DB-->>L: Sürüm uyuşmazlığı
            L-->>S: StockConflictError (en fazla 3 deneme)
        end
        S-->>C: Sipariş detayı
        C-->>UI: 200 OrderDetail
        UI-->>Y: "Sipariş onaylandı, stok düşüldü."
    end
```

Ayrıntılar:

- **Sipariş kilidi:** `OrderRepository.lock` sipariş satırını `FOR UPDATE` ile kilitler; aynı siparişe gelen eşzamanlı istekler (ör. iki kez onay) sırayla çalışır. İkinci istek siparişi artık Hazırlanıyor durumunda bulur ve 409 `INVALID_TRANSITION` alır.
- **Bildirim merkezi (PBI-51):** `notifications` tablosunda alıcı başına bir satır tutulur (rol hedefli tek satır yerine); okundu işareti kişisel kalır ve "okunmamış" sorguları kullanıcı indeksiyle hızlıdır. Kritik stok bildirimi stok defterinde (`stock_ledger.apply_movement` → `services.notifications.on_stock_change`), stoğa gelince haber ver talepleriyle birlikte, hareketle aynı işlemde yazılır; eşik geçişi yoksa sorgu çalışmaz. Alıcılar tek `INSERT … SELECT … ON CONFLICT DO NOTHING` ifadesiyle eklenir; `(user_id, type, entity_type, entity_id) WHERE read_at IS NULL` kısmi tekil indeksi aynı açık durumun tekrar bildirilmesini önler. Geciken satın alma bildirimleri `python -m app.notifications` komutuyla (cron) üretilir; uygulama içinde zamanlayıcı yoktur. Önyüzdeki zil okunmamış sayısını dakikada bir yoklar.
- **Dinamik yeniden sipariş noktası (PBI-47):** `python -m app.reorder_points` her aktif ürün için tedarik süresi (`REORDER_LEAD_TIME_DAYS`, varsayılan 7 gün) boyunca beklenen talebin üst kantilini (`REORDER_SERVICE_LEVEL`, varsayılan 0,95) son `REORDER_HISTORY_DAYS` günün satışından hesaplar ve `products.reorder_point` sütununa yazar. Satış, ciro kuralıyla aynı siparişlerden ve sipariş gününe göre sayılır; geçmiş ürünün ilk satışından başlar, tedarik süresinin iki katından kısaysa eşik boş kalır. `DYNAMIC_REORDER_POINT=true` iken kritik stok tanımı (`stock_repository.critical_threshold`) `coalesce(reorder_point, min_stock)` kullanır; kapalıyken eski davranış (`min_stock`) sürer. Komut satış verisi değiştikçe (ör. her gece) yeniden çalıştırılmalıdır.
- **Birlikte alınan ürünler (PBI-55):** `python -m app.associations` iptal edilmemiş siparişleri sepet sayıp ürün ve kategori çiftlerini veritabanında sayar (`AssociationRepository.basket_counts`), support / confidence / lift ile kuralları çıkarır (`app/domain/associations.py`) ve `product_associations`, `category_associations` tablolarını tek işlemde baştan yazar. Ürün sayfasının `GET /catalog/products/{id}/also-bought` ucu (`CatalogService.also_bought`) önce ürün kurallarını, sonra birlikte alınan kategorilerin en çok satan ürünlerini, en son aynı kategori listesini kullanır; görünürlük ve stok her istekte yeniden süzülür.
- **Stok kilidi:** `STOCK_STRATEGY=pessimistic` (varsayılan) ürün satırlarını kimlik sırasıyla kilitler; böylece çok ürünlü siparişler birbirini kilitlemez. `optimistic` modda kilit alınmaz, güncelleme `version` sütunuyla yapılır; araya başka bir yazma girerse commit `StockConflictError` verir ve işlem baştan (en fazla 3 kez) denenir. Denemeler tükenirse 409 `STOCK_CONFLICT` döner. `none` yalnızca deney referansıdır, üretimde kullanılmaz.
- **Yazılanlar:** her kalem için ürün stoğu düşülür ve `stock_movements` tablosuna `order_out` hareketi (önceki ve yeni stokla) eklenir; siparişin durumu Hazırlanıyor olur, `approved_at` doldurulur ve `order_status_history` tablosuna bir satır eklenir. Hepsi tek commit'tedir.
- **İşlem geçmişi:** onay `audit_logs` tablosuna yazılmaz; aynı akıştaki sipariş iptali yazılır (iptal Hazırlanıyor durumundaki siparişte stoğu `cancel_return` hareketiyle geri ekler).
- **Olist siparişleri** salt okunurdur; izin verilen işlem listesi boş döner, onaylanamaz.

## Veri modeli

Ana tablolar ve ilişkileri (`backend/app/models/`). `created_at` ve `updated_at` gibi ortak sütunlar gösterilmemiştir.

```mermaid
erDiagram
    users ||--o| customers : "müşteri hesabı"
    categories ||--o{ products : "içerir"
    customers ||--o{ orders : "verir"
    orders ||--|{ order_items : "kalemler"
    products ||--o{ order_items : "satılır"
    orders ||--o{ order_status_history : "durum geçmişi"
    products ||--o{ stock_movements : "hareketler"
    orders |o--o{ stock_movements : "onay ve iptal"
    users ||--o{ stock_movements : "yapan"
    users |o--o{ orders : "oluşturan"
    users |o--o{ order_status_history : "değiştiren"
    users |o--o{ audit_logs : "yapan"
    suppliers |o--o{ products : "varsayılan tedarikçi"
    suppliers ||--o{ purchase_orders : "sipariş verilir"
    purchase_orders ||--|{ purchase_order_lines : "satırlar"
    products ||--o{ purchase_order_lines : "satın alınır"
    purchase_orders ||--o{ purchase_order_status_history : "durum geçmişi"
    purchase_orders |o--o{ stock_movements : "teslim alma"
    users ||--o{ notifications : "alıcı"

    users {
        int id PK
        string email
        string password_hash
        enum role "admin, warehouse, customer"
        bool is_active
        int token_version
    }
    customers {
        int id PK
        int user_id FK
        string full_name
        string email
        string city
        bool is_active
        enum source "app, olist"
        string invite_code_digest
        datetime invite_expires_at
    }
    categories {
        int id PK
        string name
        string color
        bool is_active
    }
    products {
        int id PK
        string sku UK
        int category_id FK
        decimal sale_price
        decimal cost_price
        int stock
        int min_stock
        int reorder_point
        int supplier_id FK
        int lead_time_days
        int version
        enum source "app, olist"
    }
    stock_movements {
        int id PK
        int product_id FK
        int user_id FK
        int order_id FK
        int purchase_order_id FK
        enum movement_type
        int quantity
        int previous_stock
        int new_stock
    }
    orders {
        int id PK
        string order_code UK
        int customer_id FK
        enum status
        decimal total_amount
        enum payment_method
        int created_by_id FK
        datetime approved_at
        enum source "app, olist"
    }
    order_items {
        int id PK
        int order_id FK
        int product_id FK
        int quantity
        decimal unit_price
        decimal line_total
    }
    order_status_history {
        int id PK
        int order_id FK
        enum from_status
        enum to_status
        int changed_by_id FK
        datetime changed_at
    }
    audit_logs {
        bigint id PK
        string event_type
        int actor_id FK
        string entity_type
        int entity_id
        jsonb old_value
        jsonb new_value
        string ip_address
    }
    suppliers {
        int id PK
        string name UK
        string contact_name
        string phone
        string email
        bool is_active
    }
    purchase_orders {
        int id PK
        string code UK
        int supplier_id FK
        enum status
        date order_date
        date expected_date
        int created_by_id FK
        datetime sent_at
        datetime received_at
        datetime cancelled_at
    }
    purchase_order_lines {
        int id PK
        int purchase_order_id FK
        int product_id FK
        int quantity
        decimal unit_cost
        int received_qty
    }
    purchase_order_status_history {
        int id PK
        int purchase_order_id FK
        enum from_status
        enum to_status
        int changed_by_id FK
        datetime changed_at
    }
    notifications {
        bigint id PK
        int user_id FK
        enum type
        string title
        string link
        string entity_type
        int entity_id
        datetime read_at
    }
    login_attempts {
        bigint id PK
        string email
        string ip_address
        datetime created_at
    }
```

- **users / customers:** giriş yapan herkes `users` tablosundadır; rol `admin`, `warehouse` ya da `customer` olur. `customers` iş kaydıdır; müşteri hesabı olan kayıt `user_id` ile kullanıcıya bağlanır, yöneticinin eklediği müşterinin hesabı olmayabilir. Davet kodu özet olarak (`invite_code_digest`) ve son geçerlilik zamanıyla saklanır.
- **token_version:** çıkışta ve şifre değişikliğinde artırılır; eski token'lar geçersiz olur.
- **products.version:** iyimser stok stratejisinde sürüm kontrolü için kullanılır.
- **stock_movements:** her stok değişikliğinin değiştirilemez kaydı; türler `in`, `out`, `order_out`, `cancel_return`, `count_in`, `count_out` (sayım düzeltmesi), `purchase_in` (satın alma teslimi; `purchase_order_id` ile siparişe bağlı).
- **suppliers / products.supplier_id / products.lead_time_days:** tedarikçi kartları ve ürünün varsayılan tedarikçisi ile tedarik süresi (PBI-48). Ürün başına tek tedarikçi tutulur (ayrı ürün–tedarikçi tablosu yok); tedarik süresi bu yüzden üründedir. Tedarikçi silinmez, pasife alınır.
- **purchase_orders / purchase_order_lines / purchase_order_status_history:** satın alma siparişleri (`draft` → `ordered` → `partially_received` → `received`, ya da `cancelled`), satırlar (miktar, birim maliyet, teslim alınan miktar; `received_qty ≤ quantity` kısıtı) ve kimin ne zaman durum değiştirdiği. Kodlar yıllık `purchase_order_code_counters` sayacından gelir (`SAT-YYYY-NNNNNN`). Teslim alma stok defterinden (`stock_ledger.apply_movement`) geçer; sipariş satırı kilitlenerek aynı miktarın iki kez stoğa girmesi engellenir.
- **stock_counts / stock_count_lines:** stok sayımı oturumları ve ürün başına sayılan miktar; tamamlanınca satıra o anki sistem stoğu, Hazırlanıyor durumundaki siparişlerdeki miktar (`reserved_qty`; stoğu düşülmüş ama hâlâ rafta), fark (sayılan − stok − reserved) ve yazılan hareket (`movement_id`) kaydedilir.
- **forecasts:** kategori bazlı haftalık talep tahminleri (`q10`, `q50`, `q90`); kategori, hafta, ufuk ve model başına tek satır. `python -m app.forecasts` komutuyla haftada bir üretilir, yeniden üretim satırın üzerine yazar.
- **orders.status:** `pending` (Onay Bekliyor), `preparing` (Hazırlanıyor), `shipped` (Kargolandı), `completed` (Tamamlandı), `cancelled` (İptal). Fiyat sipariş anında `order_items.unit_price` alanına kopyalanır.
- **audit_logs:** yönetim işlemlerinin ve başarısız girişlerin kaydı (İşlem Geçmişi sayfası). Önceki ve yeni değer JSON olarak saklanır; kullanıcı silinirse `actor_id` boşalır.
- **notifications:** uygulama içi bildirimler (PBI-51); türler `critical_stock`, `recommendation_pending`, `purchase_order_late`. Alıcı başına satır, `read_at` okundu işareti; aynı kayıt için kullanıcı başına tek okunmamış bildirim (kısmi tekil indeks). Kullanıcı silinirse bildirimleri de silinir.
- **login_attempts:** hatalı giriş denemeleri; e-posta ve IP bazlı giriş sınırı bu tablodan hesaplanır.
- **source / external_id:** Olist'ten aktarılan kayıtları uygulamada oluşturulanlardan ayırır.
