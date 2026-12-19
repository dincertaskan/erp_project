import { api } from './client';

export interface AssistantQueryResponse {
  status: string;
  requires_confirmation: boolean;
  tool: string;
  message: string;
  data: Record<string, unknown> | null;
}

export async function sendAssistantQuery(query: string): Promise<AssistantQueryResponse> {
  const { data } = await api.post<AssistantQueryResponse>('/assistant/query', { query });
  return data;
}

/** Kullanıcının rolüyle yanıt alabileceği hazır sorular (sunucu, aracın rol yetkisine göre süzer) */
export async function fetchAssistantSampleQueries(): Promise<string[]> {
  const { data } = await api.get<{ items: string[] }>('/assistant/sample-queries');
  return data.items;
}

export async function confirmAssistantQuery(tool: string, query: string): Promise<AssistantQueryResponse> {
  const { data } = await api.post<AssistantQueryResponse>('/assistant/confirm', { tool, query });
  return data;
}

export interface AssistantSecurityCheck {
  name: string;
  passed: boolean;
  detail: string;
}

export interface AssistantValidationItem {
  index: number;
  query: string;
  expected_tool: string;
  actual_tool: string;
  requires_confirmation: boolean;
  passed: boolean;
}

export interface AssistantValidationReport {
  total: number;
  passed: number;
  failed: number;
  accuracy: number;
  evaluated_by: string;
  security_checks: AssistantSecurityCheck[];
  results: AssistantValidationItem[];
}

export async function validateAssistantSuite(): Promise<AssistantValidationReport> {
  const { data } = await api.post<AssistantValidationReport>('/assistant/validate');
  return data;
}
