import { apiClient } from './apiClient';
import type { StandardResponse, ListResponse } from '../types/project';

export interface MigrationIntelligence {
  id: string;
  project_id: string;
  decision_context: string | null;
  findings: string | null;
  insights: string | null;
  compatibility_analysis: string | null;
  risk_assessment: string | null;
  alternative_analysis: string | null;
  recommendations: string | null;
  confidence_level: string | null;
  supporting_evidence: string | null;
  intelligence_metadata: string | null;
  created_at: string;
  updated_at: string;
}

export interface PersonaAdaptationResult {
  persona_id: string;
  adapted_summary: string;
  prioritized_findings: string[];
  adapted_insights: string[];
  relevant_risks: string[];
  adapted_recommendations: string[];
  supporting_rationale: string;
  traceability_refs: string[];
}

export const intelligenceService = {
  async list(
    projectId: string,
    offset = 0,
    limit = 100
  ): Promise<ListResponse<MigrationIntelligence>> {
    const params = new URLSearchParams({ offset: String(offset), limit: String(limit) });
    const res = await apiClient.get<StandardResponse<ListResponse<MigrationIntelligence>>>(
      `/v1/projects/${projectId}/intelligence?${params.toString()}`
    );
    return res.data;
  },

  async getLatest(projectId: string): Promise<MigrationIntelligence> {
    const res = await apiClient.get<StandardResponse<MigrationIntelligence>>(
      `/v1/projects/${projectId}/intelligence/latest`
    );
    return res.data;
  },

  async getById(projectId: string, intelligenceId: string): Promise<MigrationIntelligence> {
    const res = await apiClient.get<StandardResponse<MigrationIntelligence>>(
      `/v1/projects/${projectId}/intelligence/${intelligenceId}`
    );
    return res.data;
  },

  async generate(
    projectId: string,
    request: { query: string; technologies?: string[] }
  ): Promise<MigrationIntelligence> {
    const res = await apiClient.post<StandardResponse<MigrationIntelligence>>(
      `/v1/projects/${projectId}/intelligence/generate`,
      {
        query: request.query,
        project_id: projectId,
        technologies: request.technologies ?? [],
        preferred_categories: [],
        max_candidates: 50,
      }
    );
    return res.data;
  },

  async adaptForPersona(
    projectId: string,
    intelligenceId: string,
    personaId: string
  ): Promise<PersonaAdaptationResult> {
    const params = new URLSearchParams({ persona_id: personaId });
    const res = await apiClient.post<StandardResponse<PersonaAdaptationResult>>(
      `/v1/projects/${projectId}/intelligence/${intelligenceId}/persona?${params.toString()}`
    );
    return res.data;
  },
};
