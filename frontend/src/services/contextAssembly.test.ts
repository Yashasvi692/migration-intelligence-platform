import { describe, it, expect } from 'vitest';
import {
  buildContextAwareGreeting,
  buildContextAwarePrompts,
  type ProjectContextData,
  type Finding,
} from './contextAssembly';

const emptyContext: ProjectContextData = {
  project: null,
  intelligence: null,
  findings: [],
  recommendations: [],
  risks: [],
  alternatives: [],
  evidenceItems: [],
  knowledgeItems: [],
};

const baseProject = {
  id: 'p1',
  name: 'Test Project',
  objective: 'Migrate',
  current_technology: 'Java 8',
  target_technology: 'Java 17',
  current_version: null,
  target_version: null,
  status: 'CREATED' as const,
  priority: 50,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-06-15T00:00:00Z',
  completed_at: null,
};

describe('buildContextAwareGreeting', () => {
  it('returns fallback when both project args are null', () => {
    const result = buildContextAwareGreeting(emptyContext, null);
    expect(result).toBe(
      'Hello! I am your AI assistant. How can I help you with your migration project?'
    );
  });

  it('handles project with null status', () => {
    const result = buildContextAwareGreeting(emptyContext, {
      ...baseProject,
      status: null as unknown as 'CREATED',
    });
    expect(result).toContain('Test Project');
    expect(result).toContain('(Status: )');
  });

  it('handles project with null priority', () => {
    const result = buildContextAwareGreeting(emptyContext, { ...baseProject, priority: null });
    expect(result).toContain('Test Project');
    expect(result).not.toContain('priority');
  });

  it('handles project with missing technologies', () => {
    const result = buildContextAwareGreeting(emptyContext, {
      ...baseProject,
      current_technology: null,
      target_technology: null,
    });
    expect(result).toContain('Test Project');
  });

  it('includes finding/recommendation/risk counts when present', () => {
    const ctx: ProjectContextData = {
      ...emptyContext,
      findings: [{ finding_id: 'f1', description: 'Needs upgrade', severity: 'high' }],
      recommendations: [{ recommendation_id: 'r1', action: 'Upgrade lib', confidence: 'high' }],
      risks: [{ risk_id: 'risk1', description: 'Downtime', impact: 'high', confidence: 'high' }],
    };
    const result = buildContextAwareGreeting(ctx, baseProject);
    expect(result).toContain('1 finding');
    expect(result).toContain('1 recommendation');
    expect(result).toContain('1 risk assessment');
  });
});

describe('buildContextAwarePrompts', () => {
  it('always returns the default next-steps prompt even with empty context', () => {
    const result = buildContextAwarePrompts(emptyContext, null);
    expect(result).toContain('What are the recommended next steps?');
  });

  it('handles recommendations with null/undefined action', () => {
    const ctx: ProjectContextData = {
      ...emptyContext,
      recommendations: [
        { recommendation_id: 'r1', action: '', confidence: 'high' },
        { recommendation_id: 'r2', action: null as unknown as string, confidence: 'medium' },
        { recommendation_id: 'r3', action: 'Real action', confidence: 'high' },
      ],
    };
    const result = buildContextAwarePrompts(ctx, null);
    const topPrompt = result.find((p) => p.startsWith('Walk me through'));
    expect(topPrompt).toBeTruthy();
    expect(topPrompt).toContain('Real action');
  });

  it('handles findings with undefined severity (crash regression)', () => {
    const findings: Finding[] = [
      { finding_id: 'f1', description: 'Thing one', severity: 'high' },
      { finding_id: 'f2', description: 'Thing two', severity: undefined as unknown as string },
    ];
    const ctx: ProjectContextData = { ...emptyContext, findings };
    const result = buildContextAwarePrompts(ctx, null);
    expect(result.some((p) => p.includes('most critical findings'))).toBe(true);
  });

  it('handles findings where all severities are undefined', () => {
    const findings: Finding[] = [
      { finding_id: 'f1', description: 'Thing one', severity: undefined as unknown as string },
    ];
    const ctx: ProjectContextData = {
      ...emptyContext,
      findings,
      intelligence: {} as any,
    };
    const result = buildContextAwarePrompts(ctx, null);
    expect(result.some((p) => p.includes('What are the recommended next steps?'))).toBe(true);
  });

  it('handles evidence items with no title', () => {
    const ctx: ProjectContextData = {
      ...emptyContext,
      evidenceItems: [
        {
          knowledge_item_id: 'e1',
          title: '',
          category: 'test',
          description: null,
          confidence: 0.9,
          relevance_score: 0.8,
          source: 'test',
          tags: [],
        },
      ],
    };
    const result = buildContextAwarePrompts(ctx, null);
    const evidencePrompt = result.find((p) => p.startsWith('How confident'));
    expect(evidencePrompt).toBeTruthy();
    expect(evidencePrompt).toContain('(untitled)');
  });

  it('handles risks with null impact', () => {
    const ctx: ProjectContextData = {
      ...emptyContext,
      risks: [
        { risk_id: 'r1', description: 'Risk A', impact: 'high', confidence: 'high' },
        {
          risk_id: 'r2',
          description: 'Risk B',
          impact: null as unknown as string,
          confidence: 'low',
        },
      ],
    };
    const result = buildContextAwarePrompts(ctx, null);
    expect(result.some((p) => p.includes('highest risks'))).toBe(true);
  });

  it('handles missing technologies in project', () => {
    const result = buildContextAwarePrompts(emptyContext, {
      ...baseProject,
      current_technology: null,
      target_technology: null,
    });
    expect(result).toContain('What are the recommended next steps?');
  });
});
