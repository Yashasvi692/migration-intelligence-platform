import { intelligenceService, type MigrationIntelligence } from './intelligenceService';
import { knowledgeService, type KnowledgeItem } from './knowledgeService';
import type { Project } from '../types/project';

export interface Finding {
  finding_id: string;
  description: string;
  severity: string;
}

export interface Recommendation {
  recommendation_id: string;
  action: string;
  confidence: string;
  expected_benefit?: string;
  implementation_effort?: string;
  rationale?: string;
  related_risks?: string[];
  evidence_refs?: string[];
  dependencies?: string[];
}

export interface RiskAssessment {
  risk_id: string;
  description: string;
  impact: string;
  confidence: string;
  mitigation?: string;
}

export interface Alternative {
  alternative_id: string;
  description: string;
  complexity: string;
  confidence: string;
}

export interface EvidenceItem {
  knowledge_item_id: string;
  title: string;
  category: string;
  description: string | null;
  confidence: number;
  relevance_score: number;
  validation_status?: string | null;
  source: string;
  tags: string[];
}

export interface ProjectContextData {
  project: Project | null;
  intelligence: MigrationIntelligence | null;
  findings: Finding[];
  recommendations: Recommendation[];
  risks: RiskAssessment[];
  alternatives: Alternative[];
  evidenceItems: EvidenceItem[];
  knowledgeItems: KnowledgeItem[];
}

function parseField<T>(raw: string | null | undefined): T[] {
  if (!raw) return [];
  try {
    return JSON.parse(raw) as T[];
  } catch {
    return [];
  }
}

function evidenceFromIntelligence(intel: MigrationIntelligence | null): EvidenceItem[] {
  if (!intel?.supporting_evidence) return [];
  try {
    const parsed = JSON.parse(intel.supporting_evidence);
    return parsed.items ?? [];
  } catch {
    return [];
  }
}

export async function fetchProjectContext(projectId: string): Promise<ProjectContextData> {
  const [intelligence, knowledgeResp] = await Promise.all([
    intelligenceService.getLatest(projectId).catch(() => null),
    knowledgeService.list(projectId, 0, 100).catch(() => ({ items: [], total: 0 })),
  ]);

  return {
    project: null,
    intelligence,
    findings: parseField<Finding>(intelligence?.findings),
    recommendations: parseField<Recommendation>(intelligence?.recommendations),
    risks: parseField<RiskAssessment>(intelligence?.risk_assessment),
    alternatives: parseField<Alternative>(intelligence?.alternative_analysis),
    evidenceItems: evidenceFromIntelligence(intelligence),
    knowledgeItems: knowledgeResp.items ?? [],
  };
}

export function assembleSystemContext(data: ProjectContextData): string {
  const {
    project,
    intelligence,
    findings,
    recommendations,
    risks,
    alternatives,
    evidenceItems,
    knowledgeItems,
  } = data;
  const lines: string[] = [];
  const sep = '='.repeat(60);

  lines.push('PROJECT CONTEXT');
  lines.push(sep);
  if (project) {
    lines.push(`Name: ${project.name}`);
    lines.push(`Objective: ${project.objective || 'N/A'}`);
    if (project.current_technology || project.target_technology) {
      lines.push(
        `Technology Migration: ${project.current_technology || '?'} ${
          project.current_version || ''
        } → ${project.target_technology || '?'} ${project.target_version || ''}`
      );
    }
    lines.push(`Status: ${project.status}`);
    lines.push(`Priority: ${project.priority != null ? `${project.priority}/5` : 'N/A'}`);
  }
  lines.push('');

  lines.push('INTELLIGENCE OVERVIEW');
  lines.push(sep);
  lines.push(`Confidence Level: ${intelligence?.confidence_level || 'N/A'}`);
  lines.push(`Total Findings: ${findings.length}`);
  lines.push(`Total Recommendations: ${recommendations.length}`);
  lines.push(`Total Risk Assessments: ${risks.length}`);
  lines.push(`Total Alternative Strategies: ${alternatives.length}`);
  lines.push(`Total Evidence Items: ${evidenceItems.length}`);
  lines.push(`Total Knowledge Items: ${knowledgeItems.length}`);
  lines.push('');

  if (findings.length > 0) {
    lines.push('FINDINGS');
    lines.push('-'.repeat(40));
    findings.forEach((f, i) => {
      lines.push(`${i + 1}. ${f.description} (Severity: ${f.severity})`);
    });
    lines.push('');
  }

  if (recommendations.length > 0) {
    lines.push('RECOMMENDATIONS');
    lines.push('-'.repeat(40));
    recommendations.forEach((r, i) => {
      lines.push(`${i + 1}. ${r.action}`);
      lines.push(`   Confidence: ${r.confidence}`);
      if (r.expected_benefit) lines.push(`   Benefit: ${r.expected_benefit}`);
      if (r.implementation_effort) lines.push(`   Effort: ${r.implementation_effort}`);
      if (r.rationale) lines.push(`   Rationale: ${r.rationale}`);
      if (r.related_risks?.length) lines.push(`   Related Risks: ${r.related_risks.join(', ')}`);
    });
    lines.push('');
  }

  if (risks.length > 0) {
    lines.push('RISK ASSESSMENTS');
    lines.push('-'.repeat(40));
    risks.forEach((r, i) => {
      lines.push(`${i + 1}. ${r.description}`);
      lines.push(`   Impact: ${r.impact}`);
      lines.push(`   Confidence: ${r.confidence}`);
      if (r.mitigation) lines.push(`   Mitigation: ${r.mitigation}`);
    });
    lines.push('');
  }

  if (alternatives.length > 0) {
    lines.push('ALTERNATIVE STRATEGIES');
    lines.push('-'.repeat(40));
    alternatives.forEach((a, i) => {
      lines.push(
        `${i + 1}. ${a.description} (Complexity: ${a.complexity}, Confidence: ${a.confidence})`
      );
    });
    lines.push('');
  }

  if (evidenceItems.length > 0) {
    lines.push('EVIDENCE');
    lines.push('-'.repeat(40));
    evidenceItems.forEach((e, i) => {
      lines.push(`${i + 1}. ${e.title}`);
      if (e.description) lines.push(`   Description: ${e.description}`);
      lines.push(`   Source: ${e.source || 'Unknown'}`);
      lines.push(`   Category: ${e.category}`);
      lines.push(`   Confidence: ${e.confidence}`);
      lines.push(
        `   Relevance: ${e.relevance_score > 0 ? `${Math.round(e.relevance_score * 100)}%` : 'N/A'}`
      );
      if (e.validation_status) lines.push(`   Validation: ${e.validation_status}`);
    });
    lines.push('');
  }

  if (knowledgeItems.length > 0) {
    lines.push('KNOWLEDGE ITEMS');
    lines.push('-'.repeat(40));
    knowledgeItems.slice(0, 20).forEach((k, i) => {
      lines.push(`${i + 1}. ${k.title}`);
      lines.push(`   Category: ${k.knowledge_category}`);
      lines.push(`   Confidence: ${k.confidence_score ?? 'N/A'}`);
      lines.push(`   Validation: ${k.validation_status}`);
      lines.push(`   Version: ${k.version}`);
    });
    if (knowledgeItems.length > 20) {
      lines.push(`   ... and ${knowledgeItems.length - 20} more knowledge items`);
    }
    lines.push('');
  }

  return lines.join('\n');
}

const HIGH_SEVERITY = new Set(['high', 'critical', 'blocker']);

export function buildContextAwareGreeting(
  data: ProjectContextData,
  project: Project | null
): string {
  const p = project || data.project;
  if (!p) return 'Hello! I am your AI assistant. How can I help you with your migration project?';

  const lines: string[] = [];
  lines.push(`I am analyzing **${p.name}**`);

  if (p.current_technology && p.target_technology) {
    lines.push(
      `— a migration from **${p.current_technology}** ${p.current_version || ''} to **${
        p.target_technology
      }** ${p.target_version || ''}`
    );
  }
  lines.push(` (Status: ${(p.status ?? '').toLowerCase()})`);
  if (p.priority != null) {
    const pLabel =
      p.priority >= 3 ? 'high priority' : p.priority >= 2 ? 'medium priority' : 'standard priority';
    lines.push(`, ${pLabel}`);
  }
  lines.push('.');

  const parts: string[] = [];
  if (data.findings.length > 0)
    parts.push(`${data.findings.length} finding${data.findings.length !== 1 ? 's' : ''}`);
  if (data.recommendations.length > 0)
    parts.push(
      `${data.recommendations.length} recommendation${data.recommendations.length !== 1 ? 's' : ''}`
    );
  if (data.risks.length > 0)
    parts.push(`${data.risks.length} risk assessment${data.risks.length !== 1 ? 's' : ''}`);
  if (data.evidenceItems.length > 0)
    parts.push(
      `${data.evidenceItems.length} evidence item${data.evidenceItems.length !== 1 ? 's' : ''}`
    );

  if (parts.length > 0) {
    lines.push(` I have reviewed ${parts.join(', ')}.`);
  }

  lines.push(
    ' I can explain the analysis, walk you through risks and recommendations, and suggest concrete next steps.'
  );
  lines.push(' What would you like to know?');

  return lines.join('');
}

export function buildContextAwarePrompts(
  data: ProjectContextData,
  project: Project | null
): string[] {
  const prompts: string[] = [];
  const isAnalyzed = data.intelligence !== null;

  if (data.recommendations.length > 0) {
    const top = data.recommendations.slice(0, 3);
    const actions = top
      .map((r) => r.action ?? '(untitled)')
      .filter(Boolean)
      .join(', ');
    if (actions) {
      prompts.push(
        `Walk me through the top recommendation${top.length > 1 ? 's' : ''}: ${actions}`
      );
    }
  }

  const highRisks = data.risks.filter((r) => (r.impact ?? '') === 'high');
  if (highRisks.length > 0) {
    prompts.push(`What are the ${highRisks.length} highest risks and how do we mitigate them?`);
  }

  const criticalFindings = data.findings.filter((f) =>
    HIGH_SEVERITY.has((f.severity ?? '').toLowerCase())
  );
  if (criticalFindings.length > 0) {
    prompts.push(`What are the most critical findings?`);
  } else if (isAnalyzed) {
    prompts.push('Summarize the analysis findings');
  }

  if (data.evidenceItems.length > 0) {
    const topEvidence = data.evidenceItems.filter((e) => e.confidence >= 0.7).slice(0, 2);
    if (topEvidence.length > 0) {
      prompts.push(
        `How confident are we in the evidence for "${topEvidence[0].title || '(untitled)'}"?`
      );
    }
  }

  if (project?.current_technology && project?.target_technology) {
    prompts.push(
      `What breaking changes exist between ${project.current_technology} and ${project.target_technology}?`
    );
  }

  prompts.push('What are the recommended next steps?');

  return prompts;
}

export function prependContextToMessage(context: string, message: string): string {
  return `${context}\n\nEND PROJECT CONTEXT\n\nUser question: ${message}`;
}
