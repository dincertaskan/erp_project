import { expect, test } from '@playwright/test';
import {
  ADMIN,
  Api,
  WAREHOUSE,
  createProduct,
  currentStock,
  expectCells,
  headerTag,
  movementRow,
  runId,
  selectOption,
  signIn,
  type TestProduct,
} from './support';

/**
 * PBI-48: tedarikçi ve satın alma siparişi gerçek tarayıcıda, yönetici ve depo rolleriyle.
 * Yönetici tedarikçi ekler, ürüne varsayılan tedarikçi ve tedarik süresi atar, taslak açıp gönderir;
 * depo personeli siparişi teslim alır; ürünün stoğu ve hareket geçmişi güncellenir.
 */
const supplierName = `E2E Tedarikçi ${runId}`;
const leadTimeDays = 3;
const initialStock = 4;
const orderedQty = 12;

let product: TestProduct;
let supplierId: number | undefined;

/** Sipariş günü (İstanbul) + gün, arayüzdeki biçimde (GG.AA.YYYY). */
function istanbulDatePlus(days: number): string {
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Istanbul' }).format(new Date());
  const date = new Date(`${today}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  const [year, month, day] = date.toISOString().slice(0, 10).split('-');
  return `${day}.${month}.${year}`;
}

test.beforeAll(async () => {
  const admin = await Api.as(ADMIN);
  product = await createProduct(admin, `E2E Satın Alma Ürünü ${runId}`, `E2E-SA-${runId}`, initialStock);
  await admin.dispose();
});

test.afterAll(async () => {
  // Tedarikçi pasife alınır; tekrarlanan çalıştırmalar aktif tedarikçi listesini doldurmaz.
  if (supplierId === undefined) return;
  const admin = await Api.as(ADMIN);
  await admin.patch(`/suppliers/${supplierId}/status`, { is_active: false });
  await admin.dispose();
});

test('yönetici tedarikçiden satın alma siparişi verir; depo teslim alınca stok artar', async ({ browser }) => {
  const admin = await signIn(browser, ADMIN);

  // Tedarikçi arayüzden eklenir.
  await admin.goto('/suppliers');
  await admin.getByRole('button', { name: 'Yeni Tedarikçi' }).click();
  const supplierForm = admin.getByRole('dialog', { name: 'Yeni Tedarikçi' });
  await supplierForm.getByLabel('Tedarikçi Adı').fill(supplierName);
  await supplierForm.getByLabel('Yetkili Kişi').fill('Deneme Yetkili');
  await supplierForm.getByLabel('E-posta').fill(`tedarik-${runId.toLowerCase()}@example.com`);
  const supplierCreated = admin.waitForResponse(
    (res) => res.request().method() === 'POST' && /\/api\/suppliers$/.test(res.url()),
  );
  await supplierForm.getByRole('button', { name: 'Kaydet' }).click();
  const supplierRes = await supplierCreated;
  expect(supplierRes.status()).toBe(201);
  supplierId = ((await supplierRes.json()) as { id: number }).id;
  await expect(admin.getByText('Tedarikçi kaydedildi.')).toBeVisible();
  await admin.getByPlaceholder('Tedarikçi ara').fill(supplierName);
  await admin.getByPlaceholder('Tedarikçi ara').press('Enter');
  await expect(admin.getByRole('row', { name: new RegExp(supplierName) })).toBeVisible();

  // Ürün formunda varsayılan tedarikçi ve tedarik süresi atanır.
  await admin.goto(`/products/${product.id}`);
  await admin.getByRole('button', { name: 'Düzenle' }).click();
  const productForm = admin.getByRole('dialog', { name: 'Ürünü Düzenle' });
  const supplierSelect = productForm
    .locator('.ant-form-item', { has: admin.locator('label[title="Varsayılan Tedarikçi"]') })
    .getByRole('combobox');
  await supplierSelect.click();
  await supplierSelect.fill(supplierName);
  await selectOption(admin, supplierName).click();
  await productForm.getByLabel('Tedarik Süresi (gün)').fill(String(leadTimeDays));
  const productSaved = admin.waitForResponse(
    (res) => res.request().method() === 'PUT' && res.url().endsWith(`/api/products/${product.id}`),
  );
  await productForm.getByRole('button', { name: 'Kaydet' }).click();
  expect((await productSaved).status()).toBe(200);
  await expect(admin.getByText('Ürün kaydedildi.')).toBeVisible();
  await expect(admin.getByText(`${supplierName} · ${leadTimeDays} gün tedarik`)).toBeVisible();

  // Satın alma taslağı arayüzden açılır.
  await admin.goto('/purchase-orders');
  await admin.getByRole('button', { name: 'Yeni Satın Alma' }).click();
  const orderForm = admin.getByRole('dialog', { name: 'Yeni Satın Alma Taslağı' });
  const orderSupplier = orderForm.getByRole('combobox', { name: 'Tedarikçi' });
  await orderSupplier.click();
  await orderSupplier.fill(supplierName);
  await selectOption(admin, supplierName).click();
  const productSelect = orderForm.getByRole('combobox', { name: 'Ürün 1' });
  await productSelect.click();
  await productSelect.fill(product.sku);
  await selectOption(admin, `${product.sku} · ${product.name}`).click();
  await orderForm.getByRole('spinbutton', { name: 'Miktar 1' }).fill(String(orderedQty));
  const draftCreated = admin.waitForResponse(
    (res) => res.request().method() === 'POST' && /\/api\/purchase-orders$/.test(res.url()),
  );
  await orderForm.getByRole('button', { name: 'Kaydet' }).click();
  const draftRes = await draftCreated;
  expect(draftRes.status()).toBe(201);
  const order: { id: number; code: string } = await draftRes.json();
  await expect(admin.getByText('Satın alma taslağı kaydedildi.')).toBeVisible();
  await expect(admin).toHaveURL(new RegExp(`/purchase-orders/${order.id}$`));
  await expect(headerTag(admin, 'Taslak')).toBeVisible();

  // Gönderilince beklenen teslim, sipariş günü + ürünün tedarik süresi olur.
  await admin.getByRole('button', { name: 'Siparişi Gönder' }).click();
  const sendConfirm = admin.getByRole('dialog', { name: `${order.code} tedarikçiye gönderilsin mi?` });
  await sendConfirm.getByRole('button', { name: 'Siparişi Gönder' }).click();
  await expect(admin.getByText('Sipariş verildi.')).toBeVisible();
  await expect(headerTag(admin, 'Sipariş Verildi')).toBeVisible();
  await expect(admin.locator('.ant-descriptions-item', { hasText: 'Beklenen Teslim' })).toContainText(
    istanbulDatePlus(leadTimeDays),
  );
  await admin.context().close();

  // Depo personeli siparişi listeden bulup tamamını teslim alır.
  const warehouse = await signIn(browser, WAREHOUSE);
  await warehouse.goto('/purchase-orders');
  await warehouse.getByRole('link', { name: order.code }).click();
  await expect(warehouse).toHaveURL(new RegExp(`/purchase-orders/${order.id}$`));
  await warehouse.getByRole('button', { name: 'Teslim Al' }).click();
  const receive = warehouse.getByRole('dialog', { name: `${order.code} Teslim Al` });
  await expect(receive.getByRole('spinbutton', { name: `${product.name} gelen miktar` })).toHaveValue(
    String(orderedQty),
  );
  await expect(receive.getByText('Tüm kalan miktarlar teslim alınacak')).toBeVisible();
  await receive.getByRole('button', { name: 'Teslim Al' }).click();
  await expect(warehouse.getByText('Sipariş teslim alındı; stok güncellendi.')).toBeVisible();
  await expect(headerTag(warehouse, 'Teslim Alındı')).toBeVisible();
  const line = warehouse.getByRole('row', { name: new RegExp(product.sku) });
  // Sütunlar: SKU, Ürün, Miktar, Birim Maliyet, Tutar, Teslim Alınan, Kalan.
  await expectCells(line, [product.sku, product.name, String(orderedQty), null, null, String(orderedQty), '0']);

  // Ürünün stoğu teslim alınan miktar kadar artar; hareket geçmişinde sipariş koduyla görünür.
  await warehouse.getByRole('link', { name: product.name }).click();
  await expect(warehouse).toHaveURL(new RegExp(`/products/${product.id}$`));
  await expect(currentStock(warehouse)).toHaveText(String(initialStock + orderedQty));
  const movement = movementRow(warehouse, 'Satın Alma Girişi');
  await expect(movement).toHaveCount(1);
  await expect(movement).toContainText(`Satın alma siparişi ${order.code}`);
  await expect(movement).toContainText(`+${orderedQty}`);
  await warehouse.context().close();
});
