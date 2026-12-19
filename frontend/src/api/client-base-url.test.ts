import { apiBaseUrl } from './client';

describe('apiBaseUrl', () => {
  it('falls back to the same-origin /api path when no address is configured', () => {
    expect(apiBaseUrl(undefined)).toBe('/api');
    expect(apiBaseUrl('')).toBe('/api');
    expect(apiBaseUrl('   ')).toBe('/api');
  });

  it('uses the configured address without a trailing slash', () => {
    expect(apiBaseUrl('https://amberp-api.onrender.com')).toBe('https://amberp-api.onrender.com');
    expect(apiBaseUrl('https://amberp-api.onrender.com/')).toBe('https://amberp-api.onrender.com');
  });
});
