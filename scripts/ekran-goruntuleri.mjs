// Kullanıcı kılavuzu ekran görüntüleri: yüklü Chrome'u başsız modda DevTools protokolüyle sürer (dış paket yok).
// Kullanım (uygulama ve demo hesaplar çalışırken, Node 22+):
//   ERP_PASSWORD=<demo şifresi> node scripts/ekran-goruntuleri.mjs docs/images
// İsteğe bağlı: ERP_APP_URL, ERP_API_URL, CHROME_PATH, ERP_REPORT_FROM/ERP_REPORT_TO; ERP_SHOTS=adlar (virgülle) yalnızca bu görüntüleri yazar.
// Yeni ekranların görüntüleri için veride tedarikçi, satın alma siparişi, stok sayımı ve stok önerisi bulunmalıdır.
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const CHROME = process.env.CHROME_PATH ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const APP = process.env.ERP_APP_URL ?? 'http://localhost:5173';
const API = process.env.ERP_API_URL ?? 'http://localhost:8000';
const OUT = process.argv[2] ?? 'docs/images';
const PASSWORD = process.env.ERP_PASSWORD;
if (!PASSWORD) throw new Error('ERP_PASSWORD ortam değişkeni gerekli.');
const ONLY = process.env.ERP_SHOTS ? new Set(process.env.ERP_SHOTS.split(',').map((n) => n.trim())) : null;
const PORT = 9333;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
mkdirSync(OUT, { recursive: true });

const profile = join(tmpdir(), `erp-shots-${Date.now()}`);
const chrome = spawn(CHROME, [
  '--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  '--window-size=1440,900', '--hide-scrollbars', '--lang=tr-TR',
  // Barkod penceresi için sahte kamera: izin istemi atlanır, gerçek kamera gerekmez.
  '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', 'about:blank',
]);

async function json(url, init) {
  for (let i = 0; i < 50; i++) {
    try { return await (await fetch(url, init)).json(); } catch { await sleep(200); }
  }
  throw new Error(`no response: ${url}`);
}

const targets = await json(`http://127.0.0.1:${PORT}/json/list`);
const page = targets.find((t) => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r));
let nextId = 1;
const pending = new Map();
ws.addEventListener('message', (e) => {
  const msg = JSON.parse(e.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
});
const send = (method, params = {}) =>
  new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, (m) => (m.error ? reject(new Error(`${method}: ${m.error.message}`)) : resolve(m.result)));
    ws.send(JSON.stringify({ id, method, params }));
  });
const evaluate = async (expression) =>
  (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result.value;

await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

async function login(email) {
  const res = await fetch(`${API}/auth/login`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password: PASSWORD }),
  });
  return (await res.json());
}

// Sayfa çizilene kadar bekler: kök öğe dolu, yükleme göstergesi yok. İlk açılışta geliştirme sunucusu
// modülleri derlerken sabit bekleme yetmeyebiliyor (boş beyaz görüntü).
async function waitForRender(timeout = 20000) {
  const started = Date.now();
  while (Date.now() - started < timeout) {
    const ready = await evaluate(
      `document.readyState === 'complete' && (document.querySelector('#root')?.childElementCount ?? 0) > 0 && !document.querySelector('.ant-spin-spinning, .ant-skeleton-active')`,
    ).catch(() => false);
    if (ready) return;
    await sleep(250);
  }
}

async function go(path, wait = 2500) {
  await send('Page.navigate', { url: APP + path });
  await sleep(500);
  await waitForRender();
  await sleep(wait);
}

async function shot(name, { script, wait = 800, fullPage = false } = {}) {
  if (ONLY && !ONLY.has(name)) { if (script) { await evaluate(script); await sleep(wait); } return; }
  if (script) { await evaluate(script); await sleep(wait); }
  let clip;
  if (fullPage) {
    // Yönetim panelinde içerik kendi kabında kayar; en uzun kaydırılabilir öğe esas alınır.
    const h = await evaluate('Math.min(Math.max(...[...document.querySelectorAll("*")].map((e) => e.scrollHeight)), 2200)');
    await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: h, deviceScaleFactor: 1, mobile: false });
    await sleep(600);
  }
  const { data } = await send('Page.captureScreenshot', { format: 'jpeg', quality: 82, clip });
  writeFileSync(join(OUT, `${name}.jpg`), Buffer.from(data, 'base64'));
  if (fullPage) await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  console.log('ok', name);
}

async function as(email) {
  const session = await login(email);
  await go('/login', 1200);
  await evaluate(`localStorage.clear(); localStorage.setItem('erp-theme', 'light'); localStorage.setItem('erp.token', ${JSON.stringify(session.access_token)}); true`);
  return session;
}

const authGet = async (token, path) =>
  (await fetch(`${API}${path}`, { headers: { Authorization: `Bearer ${token}` } })).json();

// Odaktaki alana gerçek klavye girdisi gibi yazar (React denetimli alanları için).
async function typeInto(selector, text) {
  await evaluate(`(() => { const el = document.querySelector(${JSON.stringify(selector)}); if (el) { el.focus(); el.select?.(); } return !!el; })()`);
  await send('Input.insertText', { text });
  await sleep(400);
}

const clickText = (selector, text) =>
  `(() => { const el = [...document.querySelectorAll(${JSON.stringify(selector)})].find(e => e.textContent.trim().includes(${JSON.stringify(text)})); if (el) el.click(); return !!el; })()`;

// --- Herkese açık ekranlar (açık tema)
await go('/login');
await evaluate(`localStorage.clear(); localStorage.setItem('erp-theme', 'light'); true`);
await go('/login');
await shot('01-giris');
await go('/register');
await shot('02-kayit');
// Şifre kuralları yazarken işaretlenir: sağlanan kural yeşil tik, sağlanmayan gri.
await typeInto('input#password, input[type="password"]', 'Demo12');
await shot('03-kayit-sifre-kurallari', { wait: 600 });
// Şifre alanındaki göz simgesi yazılan şifreyi gösterir ya da gizler.
await shot('04-kayit-sifre-goster', { script: `(() => { const b = document.querySelector('.ant-input-password-icon'); if (b) b.click(); return !!b; })()`, wait: 500 });

// --- Müşteri
const customer = await as('musteri@example.com');
await go('/shop', 3000);
await shot('10-musteri-katalog');
const products = await (await fetch(`${API}/catalog/products?page_size=50&in_stock=true&sort=name`, {
  headers: { Authorization: `Bearer ${customer.access_token}` },
})).json();
const pick = products.items.find((p) => p.sku.startsWith('OFS')) ?? products.items[0];
// "Bunu alanlar bunları da aldı": ERP_ALSO_PRODUCT_ID verilmezse ilk 50 üründen birlikte alınma kuralı olan seçilir
// (kurallar `python -m app.associations` ile üretilmiş olmalı).
let withAlso = process.env.ERP_ALSO_PRODUCT_ID ? { id: Number(process.env.ERP_ALSO_PRODUCT_ID) } : null;
for (const p of withAlso ? [] : products.items) {
  const also = await authGet(customer.access_token, `/catalog/products/${p.id}/also-bought`);
  if (Array.isArray(also) && also.some((x) => x.reason === 'birlikte_alinan')) { withAlso = p; break; }
}
withAlso ??= pick;
await go(`/shop/products/${withAlso.id}`, 3000);
await shot('11-musteri-urun-detayi', { fullPage: true });
const cart = [{ productId: pick.id, name: pick.name, sku: pick.sku, imageUrl: pick.image_url, price: pick.sale_price, availableQty: pick.available_qty, quantity: 2 }];
await evaluate(`localStorage.setItem('erp.cart.${customer.user.id}', ${JSON.stringify(JSON.stringify(cart))}); true`);
await go('/shop/cart', 3000);
await shot('12-musteri-sepet');
await evaluate(`localStorage.removeItem('erp.cart.${customer.user.id}'); true`);
// Sepete ekleme bildirimi ve sipariş verme
await go('/shop', 3000);
await shot('16-musteri-sepete-eklendi', { script: clickText('.ant-card button', 'Sepete Ekle'), wait: 700 });
await go('/shop/cart', 3000);
await evaluate(`(() => { const t = document.querySelector('textarea'); return !!t; })()`);
if (await evaluate(`!(document.querySelector('textarea')?.value)`)) await typeInto('textarea', 'Atatürk Cad. No: 10, Kadıköy, İstanbul');
await shot('17-musteri-siparis-alindi', { script: clickText('button', 'Siparişi Tamamla'), wait: 3500 });
await go('/shop/orders', 2500);
await shot('13-musteri-siparislerim');
await shot('18-musteri-iptal-onayi', { script: clickText('button', 'İptal Et'), wait: 1000 });
await go('/shop/orders', 2500);
const mine = await authGet(customer.access_token, '/me/orders?page_size=50');
// Kargo kartı görünsün diye mümkünse kargolanmış sipariş
const myOrder = mine.items.find((o) => o.status === 'shipped') ?? mine.items[0];
if (myOrder) { await go(`/shop/orders/${myOrder.id}`); await shot('14-musteri-siparis-detayi'); }
// Stokta olmayan ürün: "Stoğa gelince haber ver" (ERP_OUT_OF_STOCK_PRODUCT_ID verilmezse ilk 100 üründen biri)
const outOfStock = process.env.ERP_OUT_OF_STOCK_PRODUCT_ID
  ? { id: Number(process.env.ERP_OUT_OF_STOCK_PRODUCT_ID) }
  : (await authGet(customer.access_token, '/catalog/products?page_size=100&sort=price_asc')).items.find((p) => p.available_qty === 0);
if (outOfStock) { await go(`/shop/products/${outOfStock.id}`, 3000); await shot('15-musteri-stoga-gelince-haber-ver'); }

// --- Depo personeli
await as('depo@example.com');
await go('/stock', 3000);
await shot('20-depo-stok-islemleri');
await shot('21-depo-stok-giris-cikis', { script: clickText('.ant-table-tbody button', 'Giriş'), wait: 1200 });
await typeInto('.ant-modal input.ant-input-number-input', '5');
await shot('51-depo-stok-girisi-kaydedildi', { script: clickText('.ant-modal button', 'Kaydet'), wait: 900 });
await go('/stock', 3000);
await go('/stock', 3000);
await shot('24-depo-barkod-tara', { script: clickText('button', 'Barkod Tara'), wait: 2500 });
await go('/stock/movements', 3000);
await shot('22-depo-stok-hareketleri');
await go('/stock/critical', 3000);
await shot('23-depo-kritik-stok');
await shot('54-depo-kritik-stok-tukenenler', { script: clickText('[role="tab"]', 'Tükenenler'), wait: 2500 });
await go('/stock/counts', 3000);
await shot('25-depo-stok-sayimi');
const depoSession = await login('depo@example.com');
const counts = await authGet(depoSession.access_token, '/stock/counts?page_size=20');
const openCount = counts.items.find((c) => c.status === 'draft') ?? counts.items[0];
if (openCount) { await go(`/stock/counts/${openCount.id}`, 3000); await shot('26-depo-stok-sayimi-detayi'); }
await go('/purchase-orders', 3000);
await shot('27-depo-satin-alma-siparisleri');
const pos = await authGet(depoSession.access_token, '/purchase-orders?page_size=20');
const toReceive = pos.items.find((o) => o.status === 'ordered') ?? pos.items.find((o) => o.status === 'partially_received');
if (toReceive) {
  await go(`/purchase-orders/${toReceive.id}`, 3000);
  await shot('28-depo-satin-alma-teslim-al', { script: clickText('button', 'Teslim Al'), wait: 1200 });
}
await go('/stock', 3000);
await go('/orders?status=preparing', 3000);
await shot('49-depo-siparisler');
await shot('50-depo-kargoya-ver', { script: clickText('.ant-table-tbody button', 'Kargoya Ver'), wait: 1200 });
await go('/stock', 3000);
await shot('29-depo-bildirimler', { script: `(() => { const b = document.querySelector('button[aria-label^="Bildirimler"]'); if (b) b.click(); return !!b; })()`, wait: 1500 });
await go('/assistant', 3000);
await shot('43-asistan', { script: clickText('button', 'Genel stok özeti nedir?'), wait: 2500 });
await go('/assistant', 3000);
await shot('48-asistan-onay', { script: clickText('button', 'Kritik ürünler için sipariş taslağı oluştur'), wait: 2500 });

// --- Yönetici
const admin = await as('yonetici@example.com');
await go('/dashboard', 4500);
await shot('30-yonetici-dashboard', { fullPage: true });
await go('/products', 3000);
await shot('31-yonetici-urunler');
await shot('32-yonetici-urun-formu', { script: clickText('button', 'Yeni Ürün'), wait: 1200 });
await go('/products/1', 3000);
await shot('33-yonetici-urun-detayi');
await go('/categories', 2500);
await shot('34-yonetici-kategoriler');
await go('/orders', 3000);
await shot('35-yonetici-siparisler');
const pendingOrders = await (await fetch(`${API}/orders?status=pending&page_size=100`, { headers: { Authorization: `Bearer ${admin.access_token}` } })).json();
const withShortage = [];
const shortageDetails = [];
for (const o of pendingOrders.items) {
  const d = await (await fetch(`${API}/orders/${o.id}`, { headers: { Authorization: `Bearer ${admin.access_token}` } })).json();
  if (d.shortages?.length && !d.shortages.some((s) => s.name.startsWith('Deney ürünü'))) { withShortage.push(d.id); shortageDetails.push(d); }
}
if (withShortage[0]) { await go(`/orders/${withShortage[0]}`, 3000); await shot('36-yonetici-siparis-detayi-eksik-stok'); }
// Tek eksik ürünü olan siparişte "Stok girişi yap" ile eksik kapatılır; "Stok yeterli" bildirimi çıkar.
const single = shortageDetails.find((d) => d.shortages.length === 1);
if (single) {
  const s = single.shortages[0];
  await go(`/orders/${single.id}`, 3000);
  await evaluate(clickText('button', 'Stok girişi yap'));
  await sleep(1500);
  await typeInto('.ant-modal input.ant-input-number-input', String(s.requested - s.available));
  await evaluate(clickText('.ant-modal button', 'Kaydet'));
  await sleep(3000);
  await shot('53-yonetici-stok-yeterli-bildirimi');
  await shot('52-yonetici-onay-penceresi', { script: clickText('.ant-alert button', 'Onayla'), wait: 1000 });
}
// Yöneticinin iptal onay penceresi; pencere yalnızca açılır, sipariş iptal edilmez.
// Kullanılabilirlik deneyinden kalan 10,00 ₺'lik deney siparişleri atlanır.
const toCancel = pendingOrders.items.find((o) => o.id !== single?.id && o.total_amount !== '10.00');
if (toCancel) {
  await go(`/orders/${toCancel.id}`, 3000);
  await shot('55-yonetici-iptal-onayi', { script: clickText('button', 'İptal Et'), wait: 1000 });
}
const partial = pos.items.find((o) => o.status === 'partially_received');
if (partial) { await go(`/purchase-orders/${partial.id}`, 3000); await shot('47-yonetici-satin-alma-detayi', { fullPage: true }); }
await go('/suppliers', 3000);
await shot('44-yonetici-tedarikciler');
await go('/stock/recommendations', 3500);
await shot('45-yonetici-stok-onerileri', { fullPage: true });
await go('/orders/new', 2500);
await shot('37-yonetici-yeni-siparis');
await go('/customers', 3000);
await shot('38-yonetici-musteriler');
await go('/customers/1', 3000);
await shot('39-yonetici-musteri-detayi');
await go('/reports', 4000);
// Satış verisi olan bir dönem (ERP_REPORT_FROM / ERP_REPORT_TO, gg.aa.yyyy) kategoriye göre listelenir.
if (process.env.ERP_REPORT_FROM && process.env.ERP_REPORT_TO) {
  for (const [index, value] of [[0, process.env.ERP_REPORT_FROM], [1, process.env.ERP_REPORT_TO]]) {
    await evaluate(`(() => { const el = document.querySelectorAll('.ant-picker-range input')[${index}]; el.focus(); el.select(); return true; })()`);
    await send('Input.insertText', { text: value });
    await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 });
    await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 });
    await sleep(400);
  }
  await evaluate(clickText('.ant-segmented-item', 'Kategori'));
  await sleep(300);
  await evaluate(clickText('button', 'Listele'));
  await sleep(3000);
}
await shot('40-yonetici-raporlar', { fullPage: true });
await go('/users', 3000);
await shot('41-yonetici-kullanicilar');
await go('/profile', 2500);
await shot('42-profil');
// Koyu tema: kullanıcı menüsündeki "Görünüm" tercihi tarayıcıda saklanır.
await evaluate(`localStorage.setItem('erp-theme', 'dark'); true`);
await go('/dashboard', 4500);
await shot('46-koyu-tema');
await evaluate(`localStorage.setItem('erp-theme', 'light'); true`);

ws.close();
chrome.kill();
