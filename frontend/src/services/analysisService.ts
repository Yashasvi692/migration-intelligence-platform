import { apiClient } from './apiClient';
import type { StandardResponse } from '../types/project';

export interface AnalysisResult {
  project: {
    id: string;
    name: string;
    status: string;
  };
  context_id: string | null;
  knowledge_items_created: number;
  relationships_created: number;
  rerun: boolean;
  intelligence_summary: {
    findings_count: number;
    insights_count: number;
    recommendations_count: number;
    risk_assessments_count: number;
    alternatives_count: number;
    confidence: string;
  };
}

export const analysisService = {
  async runAnalysis(projectId: string): Promise<AnalysisResult> {
    const res = await apiClient.post<StandardResponse<AnalysisResult>>(
      `/v1/projects/${projectId}/analyze`
    );
    return res.data;
  },
};
