import { passwordProblem, passwordRuleStatus } from './password';

describe('password rules', () => {
  it('reports the first unmet rule in Turkish', () => {
    expect(passwordProblem('kisa')).toBe('Şifre en az 8 karakter olmalıdır.');
    expect(passwordProblem('kucukharf1')).toBe('Şifre en az bir büyük harf içermelidir.');
    expect(passwordProblem('BUYUKHARF1')).toBe('Şifre en az bir küçük harf içermelidir.');
    expect(passwordProblem('Rakamsizsifre')).toBe('Şifre en az bir rakam içermelidir.');
  });

  it('accepts Turkish letters like the server does', () => {
    expect(passwordProblem('Çiğdem2026')).toBeNull();
    expect(passwordProblem('ŞİFREçok1')).toBeNull();
  });

  it('marks each rule as met or unmet for the checklist', () => {
    const met = (value: string) =>
      passwordRuleStatus(value)
        .filter((rule) => rule.met)
        .map((rule) => rule.label);
    expect(passwordRuleStatus('').map((rule) => rule.label)).toEqual([
      'En az 8 karakter',
      'Büyük harf',
      'Küçük harf',
      'Rakam',
    ]);
    expect(met('')).toEqual([]);
    expect(met('abcdefgh')).toEqual(['En az 8 karakter', 'Küçük harf']);
    expect(met('Demo1234')).toEqual(['En az 8 karakter', 'Büyük harf', 'Küçük harf', 'Rakam']);
  });
});
