import { expect, request, type APIRequestContext, type Browser, type Page } from '@playwright/test';

const baseURL = process.env.E2E_BASE_URL ?? 'http://localhost:5173';
/** Kurulum çağrıları varsayılan olarak önyüz sunucusunun /api vekili üzerinden gider. */
export const apiURL = (process.env.E2E_API_URL ?? `${baseURL}/api`).replace(/\/$/, '');

const demoPassword = process.env.E2E_DEMO_PASSWORD ?? 'Demo1234';

export interface Account {
  email: string;
  password: string;
}

export const ADMIN: Account = { email: 'yonetici@example.com', password: demoPassword };
export const WAREHOUSE: Account = { email: 'depo@example.com', password: demoPassword };

/** Her çalıştırmada benzersiz ek; paylaşılan veritabanında kayıtlar çakışmaz. */
export const runId = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`.toUpperCase();

/** Rolün kendi tarayıcı oturumunda (ayrı context) arayüzden giriş yapar. */
export async function signIn(browser: Browser, account: Account): Promise<Page> {
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto('/login');
  await page.getByLabel('E-posta').fill(account.email);
  await page.getByLabel('Şifre', { exact: true }).fill(account.password);
  await page.getByRole('button', { name: 'Giriş Yap' }).click();
  await expect(page).not.toHaveURL(/\/login/);
  return page;
}

/** API ile giriş yapılmış istek bağlamı; yalnızca test verisi hazırlamak için kullanılır. */
export class Api {
  private constructor(
    private readonly ctx: APIRequestContext,
    readonly user: { id: number; customer: { id: number } | null },
  ) {}

  static async as(account: Account): Promise<Api> {
    const anon = await request.newContext();
    const res = await anon.post(`${apiURL}/auth/login`, { data: { email: account.email, password: account.password } });
    expect(res.status(), `giriş: ${account.email}`).toBe(200);
    const { access_token: token, user } = await res.json();
    await anon.dispose();
    const ctx = await request.newContext({ extraHTTPHeaders: { Authorization: `Bearer ${token}` } });
    return new Api(ctx, user);
  }

  async get<T>(path: string, params?: Record<string, string | number | boolean>): Promise<T> {
    const res = await this.ctx.get(`${apiURL}${path}`, { params });
    expect(res.ok(), `GET ${path}: ${res.status()}`).toBeTruthy();
    return res.json();
  }

  async post<T>(path: string, data: unknown): Promise<T> {
    const res = await this.ctx.post(`${apiURL}${path}`, { data });
    expect(res.ok(), `POST ${path}: ${res.status()} ${await res.text()}`).toBeTruthy();
    return res.json();
  }

  dispose() {
    return this.ctx.dispose();
  }
}

/** Ürün eklemek için ilk aktif kategori. */
export async function anyActiveCategory(admin: Api): Promise<{ id: number; name: string }> {
  const categories = await admin.get<{ id: number; name: string; is_active: boolean }[]>('/categories');
  const active = categories.find((category) => category.is_active);
  if (!active) throw new Error('Aktif kategori yok; veritabanı seed edilmiş mi?');
  return active;
}
