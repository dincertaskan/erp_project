import { expect, test, type Page } from '@playwright/test';
import {
  ADMIN,
  Api,
  WAREHOUSE,
  createProduct,
  currentStock,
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
let surplus: TestProduct & { system: number; counted: number };
let shortage: TestProduct & { system: number; counted: number };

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
/** Fark sütunu (SKU, Ürün, Sistem Stoğu, Hazırlanan, Beklenen, Sayılan, Fark); açık sayımda sonda silme düğmesi de var. */
const differenceCell = (page: Page, product: TestProduct) => countRow(page, product).getByRole('cell').nth(6);

test('depo stok sayımı yapar; farklar sayım hareketiyle stoğa işlenir', async ({ browser }) => {
  const note = `E2E sayım ${runId}`;
  const warehouse = await signIn(browser, WAREHOUSE);
  await warehouse.goto('/stock/counts');
  await warehouse.getByRole('button', { name: 'Yeni Sayım' }).click();
  const start = warehouse.getByRole('dialog', { name: 'Yeni Sayım' });
  await start.getByLabel('Not').fill(note);
  await start.getByRole('button', { name: 'Sayımı Başlat' }).click();
  await expect(warehouse).toHaveURL(/\/stock\/counts\/\d+$/);
  const countId = Number(new URL(warehouse.url()).pathname.split('/').pop());
  await expect(headerTag(warehouse, 'Açık')).toBeVisible();
  await expect(warehouse.getByText(note)).toBeVisible();

  await addCountLine(warehouse, surplus, surplus.counted);
  await addCountLine(warehouse, shortage, shortage.counted);
  await expect(countRow(warehouse, surplus).getByRole('cell')).toContainText([
    surplus.sku,
    String(surplus.system),
    '0',
    String(surplus.system),
  ]);
  await expect(differenceCell(warehouse, surplus)).toHaveText('+3');
  await expect(differenceCell(warehouse, shortage)).toHaveText('−3');

  await warehouse.getByRole('button', { name: 'Sayımı Tamamla' }).click();
  const confirm = warehouse.getByRole('dialog', { name: `Sayım #${countId} tamamlansın mı?` });
  await expect(confirm).toContainText('2 ürün sayıldı, 2 üründe fark var.');
  await confirm.getByRole('button', { name: 'Sayımı Tamamla' }).click();
  await expect(warehouse.getByText('Sayım tamamlandı; farklar stoğa işlendi.')).toBeVisible();
  await expect(headerTag(warehouse, 'Tamamlandı')).toBeVisible();
  await expect(warehouse.getByText(`Sayım düzeltmesi #${countId}`)).toBeVisible();
  // Tamamlanan sayımda değerler kilitlenir; fark tamamlanma anındaki beklenen miktara göredir.
  await expect(countRow(warehouse, surplus).getByRole('cell')).toContainText([
    surplus.sku,
    String(surplus.system),
    '0',
    String(surplus.system),
    String(surplus.counted),
    '+3',
  ]);
  await expect(countRow(warehouse, shortage).getByRole('cell')).toContainText([
    shortage.sku,
    String(shortage.system),
    '0',
    String(shortage.system),
    String(shortage.counted),
    '−3',
  ]);

  // Sayımlar listesinde kapanmış sayım ve farklı ürün sayısı görünür.
  await warehouse.goto('/stock/counts');
  const listRow = warehouse.getByRole('row', { name: new RegExp(`Sayım #${countId}\\b`) });
  await expect(listRow.getByRole('cell')).toContainText([`Sayım #${countId}`, 'Tamamlandı', note, '2', '2']);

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
