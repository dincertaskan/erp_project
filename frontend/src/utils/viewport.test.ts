import { isPhoneViewport, PHONE_MEDIA_QUERY } from './viewport';

const originalMatchMedia = window.matchMedia;

afterEach(() => {
  window.matchMedia = originalMatchMedia;
});

function viewport(phone: boolean) {
  window.matchMedia = (query: string) => ({
    ...originalMatchMedia(query),
    matches: phone && query === PHONE_MEDIA_QUERY,
  });
}

describe('isPhoneViewport', () => {
  it('is true below the md breakpoint', () => {
    viewport(true);
    expect(isPhoneViewport()).toBe(true);
  });

  it('is false on wider screens', () => {
    viewport(false);
    expect(isPhoneViewport()).toBe(false);
  });

  it('treats a browser without matchMedia as a desktop', () => {
    // @ts-expect-error matchMedia olmayan ortamı taklit eder
    window.matchMedia = undefined;
    expect(isPhoneViewport()).toBe(false);
  });
});
