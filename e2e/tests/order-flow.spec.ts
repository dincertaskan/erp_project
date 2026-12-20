import { expect, test, type Page } from '@playwright/test';
import {
  ADMIN,
  Api,
  WAREHOUSE,
  anyActiveCategory,
  createProduct,
  currentStock,
  expectCells,
  headerTag,
  movementRow,
  runId,
  signIn,
  type Account,
} from './support';

/**
 * PBI-20: sipariş akışı gerçek tarayıcıda, üç rolle uçtan uca.
 * Senaryolar aynı müşteri ve sipariş üzerinden ilerler; biri kırılırsa sonrakiler atlanır.
 * Her çalıştırma kendi müşterisini, ürünlerini ve siparişlerini oluşturur; mevcut veriye dayanmaz.
 */
test.describe.configure({ mode: 'serial' });

const customer: Account & { fullName: string } = {
  fullName: `Test Müşteri ${runId}`,
  email: `e2e-${runId.toLowerCase()}@example.com`,
  password: `E2e${runId.toLowerCase()}9X`,
};
const catalogProduct = `E2E Katalog Ürünü ${runId}`;
const shortProduct = { name: `E2E Az Stoklu Ürün ${runId}`, sku: `E2E-${runId}` };

/** Stok yetersizliği senaryosunun siparişi; kargo senaryosu da bunu kullanır. */
let shortOrder: { id: number; code: string };

const statusTag = (page: Page, label: string) => page.locator('.ant-tag', { hasText: label });

test.beforeAll(async () => {
  const admin = await Api.as(ADMIN);
  const category = await anyActiveCategory(admin);
  await admin.post('/products', {
    name: catalogProduct,
    category_id: category.id,
    sale_price: '149.90',
    cost_price: '90.00',
    min_stock: 0,
    initial_stock: 50,
    is_active: true,
  });
  await admin.dispose();
});

test('yeni müşteri kayıt olur, katalogdan ürün alıp sipariş verir', async ({ page }) => {
  await page.goto('/register');
  await page.getByLabel('Ad Soyad').fill(customer.fullName);
  await page.getByLabel('E-posta').fill(customer.email);
  await page.getByLabel('Şifre', { exact: true }).fill(customer.password);
  await page.getByLabel('Şifre Tekrarı').fill(customer.password);
  await page.getByLabel('Demo sistem olduğunu biliyorum').check();
  await page.getByRole('button', { name: 'Hesap Oluştur' }).click();

  // Kayıttan sonra giriş sayfası e-postayı doldurulmuş olarak açar.
  await expect(page).toHaveURL(/\/login/);
  await expect(page.getByText('Hesabınız oluşturuldu')).toBeVisible();
  await expect(page.getByLabel('E-posta')).toHaveValue(customer.email);
  await page.getByLabel('Şifre', { exact: true }).fill(customer.password);
  await page.getByRole('button', { name: 'Giriş Yap' }).click();
  await expect(page).toHaveURL(/\/shop$/);

  await page.getByPlaceholder('Ürün ara').fill(catalogProduct);
  await page.getByPlaceholder('Ürün ara').press('Enter');
  const card = page.locator('.ant-card').filter({ has: page.getByRole('link', { name: catalogProduct }) });
  await expect(card).toHaveCount(1);
  await card.getByRole('button', { name: 'Sepete Ekle' }).click();
  const notice = page.locator('.ant-notification-notice').filter({ hasText: 'Sepete eklendi' });
  await expect(notice).toBeVisible();

  await notice.getByRole('link', { name: /Sepete Git/ }).click();
  await expect(page.getByRole('heading', { name: 'Sepetim' })).toBeVisible();
  await expect(page.getByRole('link', { name: catalogProduct })).toBeVisible();
  await page.getByRole('radio', { name: 'Kapıda Ödeme' }).check();
  await page.getByLabel('Teslimat Adresi').fill('Test Mahallesi, Deneme Sokak No: 1, Kadıköy / İstanbul');
  await page.getByRole('button', { name: 'Siparişi Tamamla' }).click();

  await expect(page.getByText('Siparişiniz alındı!')).toBeVisible();
  await expect(page).toHaveURL(/\/shop\/orders\/\d+/);
  await expect(statusTag(page, 'Onay Bekliyor')).toBeVisible();
  await expect(page.getByRole('link', { name: catalogProduct })).toBeVisible();
});

test('stok yetersizken onay reddedilir; depo girişinden sonra sipariş onaylanır', async ({ browser }) => {
  // Yönetici az stoklu yeni ürünü arayüzden ekler.
  const admin = await signIn(browser, ADMIN);
  await admin.goto('/products');
  await admin.getByRole('button', { name: 'Yeni Ürün' }).click();
  const form = admin.getByRole('dialog', { name: 'Yeni Ürün' });
  await form.getByLabel('Ürün Adı').fill(shortProduct.name);
  // Aranabilir seçim kutusunun erişilebilir adı yok; alan, etiketinden bulunur.
  await form
    .locator('.ant-form-item', { has: admin.locator('label[title="Kategori"]') })
    .getByRole('combobox')
    .click();
  await admin.locator('.ant-select-dropdown:visible .ant-select-item-option').first().click();
  await form.getByLabel('SKU (Ürün Kodu)').fill(shortProduct.sku);
  await form.getByLabel('Satış Fiyatı').fill('250');
  await form.getByLabel('Maliyet').fill('120');
  await form.getByLabel('Başlangıç Stoğu').fill('2');
  const created = admin.waitForResponse(
    (res) => res.request().method() === 'POST' && /\/api\/products$/.test(res.url()),
  );
  await form.getByRole('button', { name: 'Kaydet' }).click();
  const productRes = await created;
  expect(productRes.status()).toBe(201);
  const product: { id: number } = await productRes.json();
  await expect(admin.getByText('Ürün kaydedildi.')).toBeVisible();

  // Hazırlık: müşteri adına stoktan fazla adetli sipariş (panel siparişi stok düşmez, onayda kontrol edilir).
  const customerApi = await Api.as(customer);
  const customerId = customerApi.user.customer?.id;
  await customerApi.dispose();
  expect(customerId, 'kayıtlı müşterinin müşteri kaydı').toBeTruthy();
  const adminApi = await Api.as(ADMIN);
  const order = await adminApi.post<{ id: number; order_code: string }>('/orders', {
    customer_id: customerId,
    items: [{ product_id: product.id, quantity: 5 }],
    payment_method: 'bank_transfer',
    shipping_address: 'Test Mahallesi, Deneme Sokak No: 1, Kadıköy / İstanbul',
  });
  await adminApi.dispose();
  shortOrder = { id: order.id, code: order.order_code };

  await admin.goto(`/orders/${shortOrder.id}`);
  await expect(statusTag(admin, 'Onay Bekliyor')).toBeVisible();
  await admin.getByRole('button', { name: 'Onayla' }).click();
  await admin.getByRole('dialog').getByRole('button', { name: 'Onayla' }).click();
  const shortage = admin.getByRole('dialog', { name: 'Stok yetersiz, sipariş onaylanamadı' });
  await expect(shortage).toBeVisible();
  const row = shortage.getByRole('row', { name: new RegExp(shortProduct.sku) });
  await expectCells(row, [`${shortProduct.sku} ${shortProduct.name}`, '5', '2', '3']);
  await shortage.getByRole('button', { name: 'Kapat' }).click();
  await expect(statusTag(admin, 'Onay Bekliyor')).toBeVisible();

  // Depo personeli ürünü SKU ile bulur; tek sonuç olduğu için stok işlemi penceresi açılır.
  const warehouse = await signIn(browser, WAREHOUSE);
  await warehouse.goto('/stock');
  await warehouse.getByPlaceholder('Ürün adı veya ürün kodu (SKU) ile arayın').fill(shortProduct.sku);
  await warehouse.getByPlaceholder('Ürün adı veya ürün kodu (SKU) ile arayın').press('Enter');
  const movement = warehouse.getByRole('dialog', { name: /^Stok (Girişi|Çıkışı)$/ });
  await expect(movement.getByText(shortProduct.name)).toBeVisible();
  await movement.getByText('Giriş', { exact: true }).click();
  await movement.getByLabel('Gelen adet').fill('10');
  await movement.getByLabel(/Açıklama/).fill('Tedarikçi teslimatı (uçtan uca test)');
  await movement.getByRole('button', { name: 'Kaydet' }).click();
  await expect(warehouse.getByText('Stok 2 adetten 12 adede çıktı.')).toBeVisible();
  await warehouse.context().close();

  await admin.reload();
  await admin.getByRole('button', { name: 'Onayla' }).click();
  await admin.getByRole('dialog').getByRole('button', { name: 'Onayla' }).click();
  await expect(admin.getByText(`${shortOrder.code}: Sipariş onaylandı, stok düşüldü.`)).toBeVisible();
  await expect(statusTag(admin, 'Hazırlanıyor')).toBeVisible();
  await admin.context().close();
});

test('depo siparişi takip numarasıyla kargoya verir; müşteri numarayı ve tahmini teslimi görür', async ({
  browser,
}) => {
  const trackingNumber = `E2E-${Date.now()}`;
  const warehouse = await signIn(browser, WAREHOUSE);
  await warehouse.goto(`/orders/${shortOrder.id}`);
  await expect(statusTag(warehouse, 'Hazırlanıyor')).toBeVisible();
  await warehouse.getByRole('button', { name: 'Kargoya Ver' }).click();
  const shipDialog = warehouse.getByRole('dialog');
  // Firma önce yazılır; numara alanına geçilince öneri listesi kapanır ve düğmeyi örtmez.
  await shipDialog.getByLabel('Kargo Firması').fill('Aras Kargo');
  await shipDialog.getByLabel('Takip Numarası').fill(trackingNumber);
  await shipDialog.getByRole('button', { name: 'Kargoya Ver' }).click();
  await expect(warehouse.getByText(`${shortOrder.code}: Sipariş kargoya verildi.`)).toBeVisible();
  await expect(statusTag(warehouse, 'Kargolandı')).toBeVisible();
  await expect(warehouse.getByText(trackingNumber)).toBeVisible();
  await warehouse.context().close();

  // Müşteri siparişine Siparişlerim listesinden ulaşır.
  const shopper = await signIn(browser, customer);
  await shopper.goto('/shop/orders');
  await shopper.getByRole('link', { name: shortOrder.code }).click();
  await expect(shopper).toHaveURL(new RegExp(`/shop/orders/${shortOrder.id}$`));
  await expect(shopper.getByRole('heading', { name: `Sipariş ${shortOrder.code}` })).toBeVisible();
  await expect(statusTag(shopper, 'Kargolandı')).toBeVisible();
  await expect(shopper.getByText(trackingNumber)).toBeVisible();
  await expect(shopper.getByText('Aras Kargo')).toBeVisible();
  await expect(shopper.getByText('Tahmini Teslim')).toBeVisible();
  await shopper.context().close();
});

test('yönetici kargolanan siparişi teslim edildi olarak işaretler', async ({ browser }) => {
  const admin = await signIn(browser, ADMIN);
  await admin.goto(`/orders/${shortOrder.id}`);
  await expect(headerTag(admin, 'Kargolandı')).toBeVisible();
  await admin.getByRole('button', { name: 'Teslim Edildi' }).click();
  const confirm = admin.getByRole('dialog');
  await expect(confirm).toContainText('Sipariş teslim edildi olarak işaretlenecek.');
  const completed = admin.waitForResponse(
    (res) => res.request().method() === 'POST' && res.url().endsWith(`/api/orders/${shortOrder.id}/complete`),
  );
  await confirm.getByRole('button', { name: 'Teslim Edildi' }).click();
  expect((await completed).status()).toBe(200);
  await expect(admin.getByText(`${shortOrder.code}: Sipariş teslim edildi olarak işaretlendi.`)).toBeVisible();
  await expect(headerTag(admin, 'Tamamlandı')).toBeVisible();
  // Tamamlanan siparişte başka durum geçişi kalmaz.
  await expect(admin.getByRole('button', { name: 'Teslim Edildi' })).toHaveCount(0);
  await expect(admin.getByRole('button', { name: 'İptal Et' })).toHaveCount(0);
  await admin.context().close();
});

test('hazırlanan sipariş iptal edilince düşülen stok iade hareketiyle geri eklenir', async ({ browser }) => {
  const initialStock = 10;
  const orderedQty = 3;
  // Hazırlık: yeni ürün ve onaylanmış (Hazırlanıyor) sipariş; onay arayüzü önceki senaryoda denendi.
  const adminApi = await Api.as(ADMIN);
  const product = await createProduct(adminApi, `E2E İptal Ürünü ${runId}`, `E2E-IP-${runId}`, initialStock);
  const customerApi = await Api.as(customer);
  const customerId = customerApi.user.customer?.id;
  await customerApi.dispose();
  expect(customerId, 'kayıtlı müşterinin müşteri kaydı').toBeTruthy();
  const order = await adminApi.post<{ id: number; order_code: string }>('/orders', {
    customer_id: customerId,
    items: [{ product_id: product.id, quantity: orderedQty }],
    payment_method: 'bank_transfer',
    shipping_address: 'Test Mahallesi, Deneme Sokak No: 1, Kadıköy / İstanbul',
  });
  await adminApi.post(`/orders/${order.id}/approve`, {});
  await adminApi.dispose();

  const admin = await signIn(browser, ADMIN);
  await admin.goto(`/orders/${order.id}`);
  await expect(headerTag(admin, 'Hazırlanıyor')).toBeVisible();
  await admin.getByRole('button', { name: 'İptal Et' }).click();
  const confirm = admin.getByRole('dialog');
  await expect(confirm).toContainText('Sipariş iptal edilecek ve düşülen stok geri eklenecek.');
  const cancelled = admin.waitForResponse(
    (res) => res.request().method() === 'POST' && res.url().endsWith(`/api/orders/${order.id}/cancel`),
  );
  await confirm.getByRole('button', { name: 'İptal Et' }).click();
  expect((await cancelled).status()).toBe(200);
  await expect(admin.getByText(`${order.order_code}: Sipariş iptal edildi.`)).toBeVisible();
  await expect(headerTag(admin, 'İptal')).toBeVisible();

  // Ürünün stoğu onaydan önceki değerine döner; hareket geçmişinde iade satırı siparişe bağlı görünür.
  await admin.goto(`/products/${product.id}`);
  await expect(currentStock(admin)).toHaveText(String(initialStock));
  await expect(movementRow(admin, 'Sipariş Çıkışı')).toHaveCount(1);
  const movement = movementRow(admin, 'İptal İadesi');
  await expect(movement).toHaveCount(1);
  // Sütunlar: Tarih, İşlem Türü, Miktar, Önceki Stok, Yeni Stok, Açıklama, Yapan, Sipariş.
  await expectCells(movement, [
    null,
    'İptal İadesi',
    `+${orderedQty}`,
    String(initialStock - orderedQty),
    String(initialStock),
    null,
    null,
    order.order_code,
  ]);
  await expect(movement).toContainText(`${order.order_code} siparişi iptal edildi`);
  await admin.context().close();
});
