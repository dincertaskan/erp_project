import { expect, test } from "@playwright/test";

// Kayıt formunun gönder düğmesi yaygın dizüstü ekranlarında kaydırmadan görünür.
for (const viewport of [
  { width: 1366, height: 768 },
  { width: 1440, height: 900 },
]) {
  test(`kayıt sayfasında Hesap Oluştur düğmesi ${viewport.width}x${viewport.height} ekranda kaydırmadan görünür`, async ({
    page,
  }) => {
    await page.setViewportSize(viewport);
    await page.goto("/register");
    const submit = page.getByRole("button", { name: "Hesap Oluştur" });
    await expect(submit).toBeInViewport({ ratio: 1 });
    expect(await page.evaluate(() => window.scrollY)).toBe(0);
  });
}
