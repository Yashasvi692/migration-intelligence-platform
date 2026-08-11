import { apiClient } from './apiClient';
import type { StandardResponse } from '../types/project';

export interface ConversationTurn {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  citations?: { source: string; title: string }[];
}

export interface ConversationSession {
  session_id: string;
  project_id: string;
  persona_id: string;
  turns: ConversationTurn[];
  turn_count: number;
  created_at: string;
  updated_at: string;
}

export const conversationService = {
  async createSession(projectId: string, personaId = 'general'): Promise<{ session_id: string }> {
    const params = new URLSearchParams({ persona_id: personaId });
    const res = await apiClient.post<
      StandardResponse<{
        session_id: string;
        project_id: string;
        persona_id: string;
        created_at: string;
      }>
    >(`/v1/projects/${projectId}/conversations?${params.toString()}`);
    return res.data;
  },

  async sendMessage(
    projectId: string,
    sessionId: string,
    content: string
  ): Promise<{ user_message: ConversationTurn; assistant_message: ConversationTurn }> {
    const params = new URLSearchParams({ content });
    const res = await apiClient.post<
      StandardResponse<{ user_message: ConversationTurn; assistant_message: ConversationTurn }>
    >(`/v1/projects/${projectId}/conversations/${sessionId}/messages?${params.toString()}`);
    return res.data;
  },

  async getSession(projectId: string, sessionId: string): Promise<ConversationSession> {
    const res = await apiClient.get<StandardResponse<ConversationSession>>(
      `/v1/projects/${projectId}/conversations/${sessionId}`
    );
    return res.data;
  },
};
