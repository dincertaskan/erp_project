import { expect, test } from '@playwright/test';
import { ADMIN, Api, anyActiveCategory, expectCells, headerTag, runId, signIn, type TestProduct } from './support';

/**
 * PBI-46: stok önerisinden taslak satın alma siparişine, yönetici rolüyle gerçek tarayıcıda.
 * Ürün kritik eşiğin altında ve varsayılan tedarikçili oluşturulur. Önerilen miktar kategori tahminine bağlı
 * olduğundan (tahmin yoksa eşikten hesaplanır) senaryo ona dayanmaz: yönetici miktarı düzeltir ve taslakta
 * düzeltilen miktar doğrulanır.
 */
const supplierName = `E2E Öneri Tedarikçisi ${runId}`;
const adjustedQty = 37;

let product: TestProduct;
let supplierId: number | undefined;

test.beforeAll(async () => {
  const admin = await Api.as(ADMIN);
  const supplier = await admin.post<{ id: number }>('/suppliers', { name: supplierName });
  supplierId = supplier.id;
  const category = await anyActiveCategory(admin);
  const name = `E2E Öneri Ürünü ${runId}`;
  const sku = `E2E-ON-${runId}`;
  // Stok (2) kritik eşiğin (10) altında: öneri üretimi bu ürünü kapsar.
  const created = await admin.post<{ id: number }>('/products', {
    name,
    sku,
    category_id: category.id,
    sale_price: '120.00',
    cost_price: '80.00',
    min_stock: 10,
    initial_stock: 2,
    supplier_id: supplier.id,
    lead_time_days: 5,
    is_active: true,
  });
  product = { id: created.id, name, sku };
  await admin.dispose();
});

test.afterAll(async () => {
  // Tedarikçi pasife alınır; tekrarlanan çalıştırmalar aktif tedarikçi listesini doldurmaz.
  if (supplierId === undefined) return;
  const admin = await Api.as(ADMIN);
  await admin.patch(`/suppliers/${supplierId}/status`, { is_active: false });
  await admin.dispose();
});

test('yönetici öneri üretir, miktarı düzeltir; düzeltilen miktarla taslak satın alma açılır', async ({ browser }) => {
  const admin = await signIn(browser, ADMIN);
  await admin.goto('/stock/recommendations');
  await expect(admin.getByRole('heading', { name: 'Stok Önerileri' })).toBeVisible();

  const generated = admin.waitForResponse(
    (res) => res.request().method() === 'POST' && /\/api\/stock\/recommendations\/generate$/.test(res.url()),
  );
  await admin.getByRole('button', { name: 'Öneri Üret' }).click();
  const generateRes = await generated;
  expect(generateRes.status()).toBe(201);
  expect(((await generateRes.json()) as { created: number }).created).toBeGreaterThan(0);

  // Yeni ürünün önerisi en yeni kayıttır; listenin ilk sayfasında, bekleyen durumda görünür.
  const row = admin.getByRole('row').filter({ hasText: product.sku });
  await expect(row).toHaveCount(1);
  await expect(row.locator('.ant-tag')).toHaveText('Beklemede');
  await row.getByRole('spinbutton').fill(String(adjustedQty));
  const decided = admin.waitForResponse(
    (res) => res.request().method() === 'POST' && /\/api\/stock\/recommendations\/\d+\/decide$/.test(res.url()),
  );
  await row.getByRole('button', { name: 'Düzelt' }).click();
  const decideRes = await decided;
  expect(decideRes.status()).toBe(200);
  expect(JSON.parse(decideRes.request().postData() ?? '{}')).toMatchObject({
    action: 'adjust',
    quantity: adjustedQty,
  });
  const decision = (await decideRes.json()) as { drafts_created: number; draft_codes: string[] };
  expect(decision.drafts_created).toBe(1);
  const [draftCode] = decision.draft_codes;
  await expect(admin.getByText('Karar kaydedildi (Taslak: 1, Atlanan: 0).')).toBeVisible();
  await expect(row.locator('.ant-tag')).toHaveText('Düzeltildi');
  await expect(row.getByRole('button', { name: 'Düzelt' })).toHaveCount(0);

  // Taslak, ürünün varsayılan tedarikçisine ve düzeltilen miktarla açılmıştır.
  await admin.goto('/purchase-orders');
  await admin.getByRole('link', { name: draftCode }).click();
  await expect(admin).toHaveURL(/\/purchase-orders\/\d+$/);
  await expect(headerTag(admin, 'Taslak')).toBeVisible();
  await expect(admin.getByText(supplierName).first()).toBeVisible();
  const line = admin.getByRole('row', { name: new RegExp(product.sku) });
  // Sütunlar: SKU, Ürün, Miktar, ...
  await expectCells(line, [product.sku, product.name, String(adjustedQty)]);
  await admin.context().close();
});
