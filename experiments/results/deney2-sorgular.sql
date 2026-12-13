-- Deney 2: uç noktaların servis katmanı üzerinden ORM'in ürettiği sorgular.
-- before_cursor_execute ile yakalandı; ölçülen SQL budur (parametreler burada okunabilirlik için yerinde).
-- Parametreler: now=2018-09-03 12:06:57+00:00, month_start=2018-09-01 00:00:00+00:00, days_30=2018-08-04 12:06:57+00:00, months_3=2018-06-05 12:06:57+00:00, report_from=2018-06-06, report_to=2018-09-03, customer_id=52599, product_id=19751

-- ===== dashboard_ozet: GET /dashboard/summary
-- [dashboard_ozet #1]
SELECT coalesce(sum(orders.total_amount), 0::INTEGER) AS coalesce_1, count(*) AS count_1 
FROM orders 
WHERE orders.status IN ('preparing', 'shipped', 'completed') AND orders.created_at >= '2018-09-03 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE AND orders.created_at < '2018-09-04 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE;
-- [dashboard_ozet #2]
SELECT coalesce(sum(orders.total_amount), 0::INTEGER) AS coalesce_1, count(*) AS count_1 
FROM orders 
WHERE orders.status IN ('preparing', 'shipped', 'completed') AND orders.created_at >= '2018-09-02 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE AND orders.created_at < '2018-09-03 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE;
-- [dashboard_ozet #3]
SELECT coalesce(sum(orders.total_amount), 0::INTEGER) AS coalesce_1, count(*) AS count_1 
FROM orders 
WHERE orders.status IN ('preparing', 'shipped', 'completed') AND orders.created_at >= '2018-09-01 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE AND orders.created_at < '2018-09-03 15:06:57+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE;
-- [dashboard_ozet #4]
SELECT coalesce(sum(orders.total_amount), 0::INTEGER) AS coalesce_1, count(*) AS count_1 
FROM orders 
WHERE orders.status IN ('preparing', 'shipped', 'completed') AND orders.created_at >= '2018-08-01 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE AND orders.created_at < '2018-08-03 15:06:57+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE;
-- [dashboard_ozet #5]
SELECT count(*) AS count_1 
FROM orders 
WHERE orders.status = 'pending' AND orders.source = 'app';
-- [dashboard_ozet #6]
SELECT count(*) AS count_1 
FROM products 
WHERE products.is_active IS true AND products.stock > 0::INTEGER AND products.stock < products.min_stock;

-- ===== dashboard_gunluk_trend: GET /dashboard/sales-trend?granularity=day
-- [dashboard_gunluk_trend #1]
SELECT date_trunc('day'::VARCHAR, timezone('Europe/Istanbul'::VARCHAR, orders.created_at)) AS bucket, sum(orders.total_amount) AS sum_1, count(*) AS count_1 
FROM orders 
WHERE orders.status IN ('preparing', 'shipped', 'completed') AND orders.created_at >= '2018-08-05 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE GROUP BY date_trunc('day'::VARCHAR, timezone('Europe/Istanbul'::VARCHAR, orders.created_at));

-- ===== dashboard_en_cok_satan: GET /dashboard/top-products?period=month&limit=5
-- [dashboard_en_cok_satan #1]
SELECT products.id, products.sku, products.name, sum(order_items.quantity) AS quantity, sum(order_items.line_total) AS revenue 
FROM products JOIN order_items ON order_items.product_id = products.id JOIN orders ON orders.id = order_items.order_id 
WHERE orders.status IN ('preparing', 'shipped', 'completed') AND orders.created_at >= '2018-09-01 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE GROUP BY products.id ORDER BY quantity DESC, revenue DESC, products.id 
 LIMIT 5::INTEGER;

-- ===== siparis_listesi: GET /orders?page_size=20
-- [siparis_listesi #1]
SELECT count(*) AS count_1 
FROM (SELECT orders.id AS id, orders.order_code AS order_code, orders.customer_id AS customer_id, orders.status AS status, orders.total_amount AS total_amount, orders.payment_method AS payment_method, orders.shipping_address AS shipping_address, orders.note AS note, orders.created_by_id AS created_by_id, orders.approved_at AS approved_at, orders.shipped_at AS shipped_at, orders.completed_at AS completed_at, orders.cancelled_at AS cancelled_at, orders.tracking_number AS tracking_number, orders.carrier AS carrier, orders.source AS source, orders.external_id AS external_id, orders.created_at AS created_at, orders.updated_at AS updated_at 
FROM orders) AS anon_1;
-- [siparis_listesi #2]
SELECT orders.id, orders.order_code, orders.customer_id, orders.status, orders.total_amount, orders.payment_method, orders.shipping_address, orders.note, orders.created_by_id, orders.approved_at, orders.shipped_at, orders.completed_at, orders.cancelled_at, orders.tracking_number, orders.carrier, orders.source, orders.external_id, orders.created_at, orders.updated_at, (SELECT count(*) AS count_1 
FROM order_items 
WHERE order_items.order_id = orders.id) AS item_count, customers_1.id AS id_1, customers_1.user_id, customers_1.full_name, customers_1.email, customers_1.phone, customers_1.company_name, customers_1.address, customers_1.city, customers_1.is_active, customers_1.source AS source_1, customers_1.external_id AS external_id_1, customers_1.invite_code_digest, customers_1.invite_expires_at, customers_1.order_count, customers_1.revenue_order_count, customers_1.total_spent, customers_1.last_order_at, customers_1.created_at AS created_at_1, customers_1.updated_at AS updated_at_1 
FROM orders LEFT OUTER JOIN customers AS customers_1 ON customers_1.id = orders.customer_id ORDER BY orders.created_at DESC, orders.id DESC 
 LIMIT 20::INTEGER OFFSET 0::INTEGER;
-- [siparis_listesi #3]
SELECT orders.status, count(*) AS count_1 
FROM orders GROUP BY orders.status;

-- ===== siparis_listesi_durum: GET /orders?status=pending&page_size=20
-- [siparis_listesi_durum #1]
SELECT count(*) AS count_1 
FROM (SELECT orders.id AS id, orders.order_code AS order_code, orders.customer_id AS customer_id, orders.status AS status, orders.total_amount AS total_amount, orders.payment_method AS payment_method, orders.shipping_address AS shipping_address, orders.note AS note, orders.created_by_id AS created_by_id, orders.approved_at AS approved_at, orders.shipped_at AS shipped_at, orders.completed_at AS completed_at, orders.cancelled_at AS cancelled_at, orders.tracking_number AS tracking_number, orders.carrier AS carrier, orders.source AS source, orders.external_id AS external_id, orders.created_at AS created_at, orders.updated_at AS updated_at 
FROM orders 
WHERE orders.status IN ('pending')) AS anon_1;
-- [siparis_listesi_durum #2]
SELECT orders.id, orders.order_code, orders.customer_id, orders.status, orders.total_amount, orders.payment_method, orders.shipping_address, orders.note, orders.created_by_id, orders.approved_at, orders.shipped_at, orders.completed_at, orders.cancelled_at, orders.tracking_number, orders.carrier, orders.source, orders.external_id, orders.created_at, orders.updated_at, (SELECT count(*) AS count_1 
FROM order_items 
WHERE order_items.order_id = orders.id) AS item_count, customers_1.id AS id_1, customers_1.user_id, customers_1.full_name, customers_1.email, customers_1.phone, customers_1.company_name, customers_1.address, customers_1.city, customers_1.is_active, customers_1.source AS source_1, customers_1.external_id AS external_id_1, customers_1.invite_code_digest, customers_1.invite_expires_at, customers_1.order_count, customers_1.revenue_order_count, customers_1.total_spent, customers_1.last_order_at, customers_1.created_at AS created_at_1, customers_1.updated_at AS updated_at_1 
FROM orders LEFT OUTER JOIN customers AS customers_1 ON customers_1.id = orders.customer_id 
WHERE orders.status IN ('pending') ORDER BY orders.created_at DESC, orders.id DESC 
 LIMIT 20::INTEGER OFFSET 0::INTEGER;
-- [siparis_listesi_durum #3]
SELECT orders.status, count(*) AS count_1 
FROM orders GROUP BY orders.status;

-- ===== siparis_listesi_tarih: GET /orders?from=2018-08-04T12%3A06%3A57%2B00%3A00&to=2018-09-03T12%3A06%3A57%2B00%3A00&page_size=20
-- [siparis_listesi_tarih #1]
SELECT count(*) AS count_1 
FROM (SELECT orders.id AS id, orders.order_code AS order_code, orders.customer_id AS customer_id, orders.status AS status, orders.total_amount AS total_amount, orders.payment_method AS payment_method, orders.shipping_address AS shipping_address, orders.note AS note, orders.created_by_id AS created_by_id, orders.approved_at AS approved_at, orders.shipped_at AS shipped_at, orders.completed_at AS completed_at, orders.cancelled_at AS cancelled_at, orders.tracking_number AS tracking_number, orders.carrier AS carrier, orders.source AS source, orders.external_id AS external_id, orders.created_at AS created_at, orders.updated_at AS updated_at 
FROM orders 
WHERE orders.created_at >= '2018-08-04 12:06:57+00:00'::timestamptz::TIMESTAMP WITH TIME ZONE AND orders.created_at <= '2018-09-03 12:06:57+00:00'::timestamptz::TIMESTAMP WITH TIME ZONE) AS anon_1;
-- [siparis_listesi_tarih #2]
SELECT orders.id, orders.order_code, orders.customer_id, orders.status, orders.total_amount, orders.payment_method, orders.shipping_address, orders.note, orders.created_by_id, orders.approved_at, orders.shipped_at, orders.completed_at, orders.cancelled_at, orders.tracking_number, orders.carrier, orders.source, orders.external_id, orders.created_at, orders.updated_at, (SELECT count(*) AS count_1 
FROM order_items 
WHERE order_items.order_id = orders.id) AS item_count, customers_1.id AS id_1, customers_1.user_id, customers_1.full_name, customers_1.email, customers_1.phone, customers_1.company_name, customers_1.address, customers_1.city, customers_1.is_active, customers_1.source AS source_1, customers_1.external_id AS external_id_1, customers_1.invite_code_digest, customers_1.invite_expires_at, customers_1.order_count, customers_1.revenue_order_count, customers_1.total_spent, customers_1.last_order_at, customers_1.created_at AS created_at_1, customers_1.updated_at AS updated_at_1 
FROM orders LEFT OUTER JOIN customers AS customers_1 ON customers_1.id = orders.customer_id 
WHERE orders.created_at >= '2018-08-04 12:06:57+00:00'::timestamptz::TIMESTAMP WITH TIME ZONE AND orders.created_at <= '2018-09-03 12:06:57+00:00'::timestamptz::TIMESTAMP WITH TIME ZONE ORDER BY orders.created_at DESC, orders.id DESC 
 LIMIT 20::INTEGER OFFSET 0::INTEGER;
-- [siparis_listesi_tarih #3]
SELECT orders.status, count(*) AS count_1 
FROM orders 
WHERE orders.created_at >= '2018-08-04 12:06:57+00:00'::timestamptz::TIMESTAMP WITH TIME ZONE AND orders.created_at <= '2018-09-03 12:06:57+00:00'::timestamptz::TIMESTAMP WITH TIME ZONE GROUP BY orders.status;

-- ===== musteri_siparisleri: GET /customers/52599/orders?page_size=20
-- [musteri_siparisleri #1]
SELECT customers.id, customers.user_id, customers.full_name, customers.email, customers.phone, customers.company_name, customers.address, customers.city, customers.is_active, customers.source, customers.external_id, customers.invite_code_digest, customers.invite_expires_at, customers.order_count, customers.revenue_order_count, customers.total_spent, customers.last_order_at, customers.created_at, customers.updated_at 
FROM customers 
WHERE customers.id = 52599::INTEGER;
-- [musteri_siparisleri #2]
SELECT count(*) AS count_1 
FROM (SELECT orders.id AS id, orders.order_code AS order_code, orders.customer_id AS customer_id, orders.status AS status, orders.total_amount AS total_amount, orders.payment_method AS payment_method, orders.shipping_address AS shipping_address, orders.note AS note, orders.created_by_id AS created_by_id, orders.approved_at AS approved_at, orders.shipped_at AS shipped_at, orders.completed_at AS completed_at, orders.cancelled_at AS cancelled_at, orders.tracking_number AS tracking_number, orders.carrier AS carrier, orders.source AS source, orders.external_id AS external_id, orders.created_at AS created_at, orders.updated_at AS updated_at 
FROM orders 
WHERE orders.customer_id = 52599::INTEGER) AS anon_1;
-- [musteri_siparisleri #3]
SELECT orders.id, orders.order_code, orders.customer_id, orders.status, orders.total_amount, orders.payment_method, orders.shipping_address, orders.note, orders.created_by_id, orders.approved_at, orders.shipped_at, orders.completed_at, orders.cancelled_at, orders.tracking_number, orders.carrier, orders.source, orders.external_id, orders.created_at, orders.updated_at, (SELECT count(*) AS count_1 
FROM order_items 
WHERE order_items.order_id = orders.id) AS item_count, customers_1.id AS id_1, customers_1.user_id, customers_1.full_name, customers_1.email, customers_1.phone, customers_1.company_name, customers_1.address, customers_1.city, customers_1.is_active, customers_1.source AS source_1, customers_1.external_id AS external_id_1, customers_1.invite_code_digest, customers_1.invite_expires_at, customers_1.order_count, customers_1.revenue_order_count, customers_1.total_spent, customers_1.last_order_at, customers_1.created_at AS created_at_1, customers_1.updated_at AS updated_at_1 
FROM orders LEFT OUTER JOIN customers AS customers_1 ON customers_1.id = orders.customer_id 
WHERE orders.customer_id = 52599::INTEGER ORDER BY orders.created_at DESC, orders.id DESC 
 LIMIT 20::INTEGER OFFSET 0::INTEGER;

-- ===== musteri_listesi_harcama: GET /customers?sort=-total_spent&page_size=20
-- [musteri_listesi_harcama #1]
SELECT count(*) AS count_1 
FROM (SELECT customers.id AS id, customers.user_id AS user_id, customers.full_name AS full_name, customers.email AS email, customers.phone AS phone, customers.company_name AS company_name, customers.address AS address, customers.city AS city, customers.is_active AS is_active, customers.source AS source, customers.external_id AS external_id, customers.invite_code_digest AS invite_code_digest, customers.invite_expires_at AS invite_expires_at, customers.order_count AS order_count, customers.revenue_order_count AS revenue_order_count, customers.total_spent AS total_spent, customers.last_order_at AS last_order_at, customers.created_at AS created_at, customers.updated_at AS updated_at 
FROM customers) AS anon_1;
-- [musteri_listesi_harcama #2]
SELECT customers.id, customers.user_id, customers.full_name, customers.email, customers.phone, customers.company_name, customers.address, customers.city, customers.is_active, customers.source, customers.external_id, customers.invite_code_digest, customers.invite_expires_at, customers.order_count, customers.revenue_order_count, customers.total_spent, customers.last_order_at, customers.created_at, customers.updated_at 
FROM customers ORDER BY customers.total_spent DESC NULLS LAST, customers.id DESC 
 LIMIT 20::INTEGER OFFSET 0::INTEGER;

-- ===== rapor_urun_bazinda: GET /reports/sales?from=2018-06-06&to=2018-09-03&group_by=product
-- [rapor_urun_bazinda #1]
SELECT products.id, products.sku, products.name, count(distinct(orders.id)) AS count_1, sum(order_items.quantity) AS sum_1, sum(order_items.line_total) AS sum_2, sum(order_items.quantity * products.cost_price) AS sum_3 
FROM order_items JOIN orders ON orders.id = order_items.order_id JOIN products ON products.id = order_items.product_id JOIN categories ON categories.id = products.category_id 
WHERE orders.status IN ('preparing', 'shipped', 'completed') AND orders.created_at >= '2018-06-06 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE AND orders.created_at < '2018-09-04 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE GROUP BY products.id, products.sku, products.name;
-- [rapor_urun_bazinda #2]
SELECT count(distinct(orders.id)) AS count_1 
FROM order_items JOIN orders ON orders.id = order_items.order_id JOIN products ON products.id = order_items.product_id 
WHERE orders.status IN ('preparing', 'shipped', 'completed') AND orders.created_at >= '2018-06-06 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE AND orders.created_at < '2018-09-04 00:00:00+03:00'::timestamptz::TIMESTAMP WITH TIME ZONE;

-- ===== urun_detayi: GET /products/19751
-- [urun_detayi #1]
SELECT products.id, products.sku, products.name, products.description, products.category_id, products.sale_price, products.cost_price, products.stock, products.min_stock, products.image_url, products.is_active, products.version, products.source, products.external_id, products.created_at, products.updated_at, categories_1.id AS id_1, categories_1.name AS name_1, categories_1.color, categories_1.is_active AS is_active_1, categories_1.created_at AS created_at_1, categories_1.updated_at AS updated_at_1 
FROM products LEFT OUTER JOIN categories AS categories_1 ON categories_1.id = products.category_id 
WHERE products.id = 19751::INTEGER;
-- [urun_detayi #2]
SELECT count(demand_requests.id) AS count_1, coalesce(sum(demand_requests.quantity), 0::INTEGER) AS coalesce_1 
FROM demand_requests 
WHERE demand_requests.product_id = 19751::INTEGER AND demand_requests.notified_at IS NULL;
-- [urun_detayi #3]
SELECT stock_movements.product_id, sum(stock_movements.quantity) AS sum_1 
FROM stock_movements 
WHERE stock_movements.product_id IN (19751::INTEGER) AND stock_movements.movement_type = 'order_out' AND stock_movements.created_at >= '2026-10-29 19:20:29.129239+00:00'::timestamptz::TIMESTAMP WITH TIME ZONE GROUP BY stock_movements.product_id;
-- [urun_detayi #4]
SELECT stock_movements.product_id, max(stock_movements.created_at) AS max_1 
FROM stock_movements 
WHERE stock_movements.product_id IN (19751::INTEGER) GROUP BY stock_movements.product_id;

-- ===== urun_stok_hareketleri: GET /products/19751/movements?page_size=20
-- [urun_stok_hareketleri #1]
SELECT products.id, products.sku, products.name, products.description, products.category_id, products.sale_price, products.cost_price, products.stock, products.min_stock, products.image_url, products.is_active, products.version, products.source, products.external_id, products.created_at, products.updated_at, categories_1.id AS id_1, categories_1.name AS name_1, categories_1.color, categories_1.is_active AS is_active_1, categories_1.created_at AS created_at_1, categories_1.updated_at AS updated_at_1 
FROM products LEFT OUTER JOIN categories AS categories_1 ON categories_1.id = products.category_id 
WHERE products.id = 19751::INTEGER;
-- [urun_stok_hareketleri #2]
SELECT count(*) AS count_1 
FROM (SELECT stock_movements.id AS id, stock_movements.product_id AS product_id, stock_movements.user_id AS user_id, stock_movements.order_id AS order_id, stock_movements.movement_type AS movement_type, stock_movements.quantity AS quantity, stock_movements.previous_stock AS previous_stock, stock_movements.new_stock AS new_stock, stock_movements.description AS description, stock_movements.created_at AS created_at 
FROM stock_movements 
WHERE stock_movements.product_id = 19751::INTEGER) AS anon_1;
-- [urun_stok_hareketleri #3]
SELECT stock_movements.id, stock_movements.product_id, stock_movements.user_id, stock_movements.order_id, stock_movements.movement_type, stock_movements.quantity, stock_movements.previous_stock, stock_movements.new_stock, stock_movements.description, stock_movements.created_at, customers_1.id AS id_1, customers_1.user_id AS user_id_1, customers_1.full_name, customers_1.email, customers_1.phone, customers_1.company_name, customers_1.address, customers_1.city, customers_1.is_active, customers_1.source, customers_1.external_id, customers_1.invite_code_digest, customers_1.invite_expires_at, customers_1.order_count, customers_1.revenue_order_count, customers_1.total_spent, customers_1.last_order_at, customers_1.created_at AS created_at_1, customers_1.updated_at, users_1.id AS id_2, users_1.full_name AS full_name_1, users_1.email AS email_1, users_1.password_hash, users_1.role, users_1.is_active AS is_active_1, users_1.last_login_at, users_1.token_version, users_1.created_at AS created_at_2, users_1.updated_at AS updated_at_1, orders_1.id AS id_3, orders_1.order_code, orders_1.customer_id, orders_1.status, orders_1.total_amount, orders_1.payment_method, orders_1.shipping_address, orders_1.note, orders_1.created_by_id, orders_1.approved_at, orders_1.shipped_at, orders_1.completed_at, orders_1.cancelled_at, orders_1.tracking_number, orders_1.carrier, orders_1.source AS source_1, orders_1.external_id AS external_id_1, orders_1.created_at AS created_at_3, orders_1.updated_at AS updated_at_2 
FROM stock_movements LEFT OUTER JOIN users AS users_1 ON users_1.id = stock_movements.user_id LEFT OUTER JOIN customers AS customers_1 ON users_1.id = customers_1.user_id LEFT OUTER JOIN orders AS orders_1 ON orders_1.id = stock_movements.order_id 
WHERE stock_movements.product_id = 19751::INTEGER ORDER BY stock_movements.created_at DESC, stock_movements.id DESC 
 LIMIT 20::INTEGER OFFSET 0::INTEGER;
