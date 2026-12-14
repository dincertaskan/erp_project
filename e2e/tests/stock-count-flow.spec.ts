import { expect, test, type Page } from '@playwright/test';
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
 * PBI-58: stok sayımı gerçek tarayıcıda, depo personeliyle.
 * Ürünler yeni oluşturulur; hazırlanan siparişleri olmadığı için beklenen miktar sistem stoğudur
 * ve sayım sonrası stok sayılan miktara eşitlenir.
 */
type CountedProduct = TestProduct & { system: number; counted: number };

let surplus: CountedProduct;
let shortage: CountedProduct;
/** Test sırasında açılan sayım; test tamamlamadan düşerse afterAll'da iptal edilir. */
let countId: number | undefined;

test.beforeAll(async () => {
  const admin = await Api.as(ADMIN);
  surplus = {
    ...(await createProduct(admin, `E2E Sayım Fazla Ürün ${runId}`, `E2E-SF-${runId}`, 7)),
    system: 7,
    counted: 10,
  };
  shortage = {
    ...(await createProduct(admin, `E2E Sayım Eksik Ürün ${runId}`, `E2E-SE-${runId}`, 8)),
    system: 8,
    counted: 5,
  };
  await admin.dispose();
});

test.afterAll(async () => {
  // Test sayımı tamamlamadan düştüyse açık sayım API ile iptal edilir; yarıda kalan çalıştırmalar açık sayım biriktirmez.
  if (countId === undefined) return;
  const admin = await Api.as(ADMIN);
  const count = await admin.get<{ status: string }>(`/stock/counts/${countId}`);
  if (count.status === 'draft') await admin.post(`/stock/counts/${countId}/cancel`, {});
  await admin.dispose();
});

async function addCountLine(page: Page, product: TestProduct, counted: number) {
  const productSelect = page.getByRole('combobox', { name: 'Ürün', exact: true });
  await productSelect.click();
  await productSelect.fill(product.sku);
  await selectOption(page, `${product.sku} · ${product.name}`).click();
  await page.getByRole('spinbutton', { name: 'Sayılan miktar', exact: true }).fill(String(counted));
  const saved = page.waitForResponse(
    (res) => res.request().method() === 'PUT' && /\/api\/stock\/counts\/\d+\/lines$/.test(res.url()),
  );
  await page.getByRole('button', { name: 'Ekle' }).click();
  expect((await saved).status()).toBe(200);
  await expect(page.getByRole('spinbutton', { name: `${product.name} sayılan miktar` })).toHaveValue(String(counted));
}

/** Sayım tablosunda ürünün satırı. */
const countRow = (page: Page, product: TestProduct) => page.getByRole('row', { name: new RegExp(product.sku) });
/**
 * Sayım satırının hücreleri sütun sırasıyla (SKU, Ürün, Sistem Stoğu, Hazırlanan, Beklenen, Sayılan, Fark); açık
 * sayımda sonda silme düğmesi de var. Hazırlanan sipariş yok: beklenen = sistem stoğu.
 * Açık sayımda "Sayılan" hücresi giriş kutusudur (metni yok); değeri addCountLine doğrular.
 */
const expectCountRow = (page: Page, product: CountedProduct, diff: string, open: boolean) =>
  expectCells(countRow(page, product), [
    product.sku,
    product.name,
    String(product.system),
    '0',
    String(product.system),
    open ? null : String(product.counted),
    diff,
  ]);

test('depo stok sayımı yapar; farklar sayım hareketiyle stoğa işlenir', async ({ browser }) => {
  const note = `E2E sayım ${runId}`;
  const warehouse = await signIn(browser, WAREHOUSE);
  await warehouse.goto('/stock/counts');
  await warehouse.getByRole('button', { name: 'Yeni Sayım' }).click();
  const start = warehouse.getByRole('dialog', { name: 'Yeni Sayım' });
  await start.getByLabel('Not').fill(note);
  const created = warehouse.waitForResponse(
    (res) => res.request().method() === 'POST' && /\/api\/stock\/counts$/.test(res.url()),
  );
  await start.getByRole('button', { name: 'Sayımı Başlat' }).click();
  const createdRes = await created;
  expect(createdRes.status()).toBe(201);
  countId = ((await createdRes.json()) as { id: number }).id;
  await expect(warehouse).toHaveURL(new RegExp(`/stock/counts/${countId}$`));
  await expect(headerTag(warehouse, 'Açık')).toBeVisible();
  await expect(warehouse.getByText(note)).toBeVisible();

  await addCountLine(warehouse, surplus, surplus.counted);
  await addCountLine(warehouse, shortage, shortage.counted);
  await expectCountRow(warehouse, surplus, '+3', true);
  await expectCountRow(warehouse, shortage, '−3', true);

  await warehouse.getByRole('button', { name: 'Sayımı Tamamla' }).click();
  const confirm = warehouse.getByRole('dialog', { name: `Sayım #${countId} tamamlansın mı?` });
  await expect(confirm).toContainText('2 ürün sayıldı, 2 üründe fark var.');
  await confirm.getByRole('button', { name: 'Sayımı Tamamla' }).click();
  await expect(warehouse.getByText('Sayım tamamlandı; farklar stoğa işlendi.')).toBeVisible();
  await expect(headerTag(warehouse, 'Tamamlandı')).toBeVisible();
  await expect(warehouse.getByText(`Sayım düzeltmesi #${countId}`)).toBeVisible();
  // Tamamlanan sayımda değerler kilitlenir; fark tamamlanma anındaki beklenen miktara göredir.
  await expectCountRow(warehouse, surplus, '+3', false);
  await expectCountRow(warehouse, shortage, '−3', false);

  // Sayımlar listesinde kapanmış sayım ve farklı ürün sayısı görünür.
  await warehouse.goto('/stock/counts');
  const listRow = warehouse.getByRole('row', { name: new RegExp(`Sayım #${countId}\\b`) });
  // Sütunlar: Sayım, Durum, Not, Ürün, Farklı Ürün.
  await expectCells(listRow, [`Sayım #${countId}`, 'Tamamlandı', note, '2', '2']);

  // Stok sayılan miktara eşitlenir (hazırlanan sipariş yok); hareketlerde fazla ve eksik görünür.
  for (const [product, type] of [
    [surplus, 'Sayım Fazlası'],
    [shortage, 'Sayım Eksiği'],
  ] as const) {
    await warehouse.goto(`/products/${product.id}`);
    await expect(currentStock(warehouse)).toHaveText(String(product.counted));
    const movement = movementRow(warehouse, type);
    await expect(movement).toHaveCount(1);
    await expect(movement).toContainText(`Sayım düzeltmesi #${countId}`);
  }
  await warehouse.context().close();
});
