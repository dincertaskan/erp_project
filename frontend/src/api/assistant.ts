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
