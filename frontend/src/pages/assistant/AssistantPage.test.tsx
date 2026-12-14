import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { CurrentUser } from '@/api/types';
import type { UserRole } from '@/utils/labels';
import { AssistantPage } from './AssistantPage';

const authState: { user: CurrentUser | null } = { user: null };

vi.mock('@/auth/useAuth', () => ({
  useAuth: () => authState,
}));

vi.mock('@/api/assistant', () => ({
  sendAssistantQuery: vi.fn(),
  confirmAssistantQuery: vi.fn(),
  validateAssistantSuite: vi.fn(),
}));

function userWithRole(role: UserRole): CurrentUser {
  return {
    id: 1,
    full_name: 'Test Kullanıcı',
    email: 'test@example.com',
    role,
    is_active: true,
    created_at: '2026-11-01T10:00:00Z',
    last_login_at: null,
    customer: null,
  };
}

describe('AssistantPage', () => {
  beforeEach(() => vi.clearAllMocks());

  it('shows the validation suite button to admins', () => {
    authState.user = userWithRole('admin');
    render(<AssistantPage />);
    expect(screen.getByRole('button', { name: 'Sistem Doğrulama' })).toBeInTheDocument();
  });

  it('hides the validation suite button from warehouse staff', () => {
    authState.user = userWithRole('warehouse');
    render(<AssistantPage />);
    expect(screen.queryByRole('button', { name: 'Sistem Doğrulama' })).not.toBeInTheDocument();
  });
});
