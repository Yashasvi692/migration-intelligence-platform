import { apiClient } from './apiClient';
import type { StandardResponse, ListResponse } from '../types/project';

export interface KnowledgeItem {
  id: string;
  title: string;
  knowledge_category: string;
  description: string | null;
  confidence_score: number | null;
  validation_status: string;
  version: string;
  lifecycle_stage: string;
  publication_date: string | null;
  deprecation_status: string | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeVersion {
  id: string;
  knowledge_item_id: string;
  version_number: number;
  title: string;
  knowledge_category: string;
  description: string | null;
  confidence_score: number | null;
  validation_status: string;
  lifecycle_stage: string;
  publication_date: string | null;
  deprecation_status: string | null;
  change_summary: string | null;
  created_at: string;
}

export const knowledgeService = {
  async list(
    projectId: string,
    offset = 0,
    limit = 100,
    category?: string,
    search?: string
  ): Promise<ListResponse<KnowledgeItem>> {
    const params = new URLSearchParams({ offset: String(offset), limit: String(limit) });
    if (category) params.set('category', category);
    if (search) params.set('search', search);
    const res = await apiClient.get<StandardResponse<ListResponse<KnowledgeItem>>>(
      `/v1/projects/${projectId}/knowledge?${params.toString()}`
    );
    return res.data;
  },

  async getById(projectId: string, knowledgeId: string): Promise<KnowledgeItem> {
    const res = await apiClient.get<StandardResponse<KnowledgeItem>>(
      `/v1/projects/${projectId}/knowledge/${knowledgeId}`
    );
    return res.data;
  },

  async getVersions(
    projectId: string,
    knowledgeId: string
  ): Promise<ListResponse<KnowledgeVersion>> {
    const res = await apiClient.get<StandardResponse<ListResponse<KnowledgeVersion>>>(
      `/v1/projects/${projectId}/knowledge/${knowledgeId}/versions`
    );
    return res.data;
  },
};
