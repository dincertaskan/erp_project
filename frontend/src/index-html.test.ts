import { describe, expect, it } from 'vitest';
import html from '../index.html?raw';

describe('index.html', () => {
  it('sekme ikonunu sürüm parametresiyle yükler, böylece tarayıcı eski ikonu önbellekten göstermez', () => {
    expect(html).toMatch(/<link rel="icon" type="image\/svg\+xml" href="\/favicon\.svg\?v=\d+" \/>/);
  });
});
