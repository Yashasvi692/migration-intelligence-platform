import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useProject } from '../../context/ProjectContext';
import { useProjectContext } from '../../hooks/useProjectContext';
import { analysisService, type AnalysisResult } from '../../services/analysisService';
import {
  intelligenceService,
  type MigrationIntelligence,
} from '../../services/intelligenceService';
import { SkeletonHero, SkeletonLine } from '../../components/Skeleton';
import { ErrorMessage } from '../../components/ErrorMessage';
import { priorityValueToLabel } from '../../constants/priority';
import { statusLabels, statusOrder, isStepCompleted } from '../../constants/status';

const analysisSteps = [
  { id: 'project', label: 'Loading Project', desc: 'Reading project configuration' },
  { id: 'context', label: 'Context Generation', desc: 'Building project context model' },
  { id: 'knowledge', label: 'Knowledge Import', desc: 'Importing context into knowledge base' },
  { id: 'retrieval', label: 'Evidence Retrieval', desc: 'Searching for relevant evidence' },
  {
    id: 'intelligence',
    label: 'Intelligence Generation',
    desc: 'Generating migration intelligence',
  },
  { id: 'complete', label: 'Complete', desc: 'Analysis ready for review' },
];

export default function ProjectOverviewPage() {
  const { project, projectId, refresh } = useProject();
  const { context: projectContext, loading: projectContextLoading } = useProjectContext();
  const navigate = useNavigate();
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [contextData, setContextData] = useState<{
    technology_view: Record<string, unknown>;
  } | null>(null);
  const [contextLoading, setContextLoading] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [intelligence, setIntelligence] = useState<MigrationIntelligence | null>(null);
  const stepTimer = useRef<ReturnType<typeof setInterval> | null>(null);

  const fetchIntelligence = useCallback(async () => {
    if (!projectId) return;
    try {
      const latest = await intelligenceService.getLatest(projectId);
      setIntelligence(latest);
    } catch {}
  }, [projectId]);

  const fetchContext = useCallback(async () => {
    const { apiClient } = await import('../../services/apiClient');
    try {
      setContextLoading(true);
      const res = await apiClient.get<{ data: { technology_view: Record<string, unknown> } }>(
        `/v1/projects/${projectId}/context`
      );
      setContextData(res.data);
    } catch {
    } finally {
      setContextLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    if (project?.status === 'ANALYZED' || project?.status === 'COMPLETED') {
      fetchContext();
      fetchIntelligence();
    }
  }, [project?.status, fetchContext, fetchIntelligence]);

  useEffect(() => {
    if (analyzing) {
      setCurrentStep(0);
      stepTimer.current = setInterval(() => {
        setCurrentStep((prev) => {
          if (prev >= analysisSteps.length - 1) {
            if (stepTimer.current) clearInterval(stepTimer.current);
            return prev;
          }
          return prev + 1;
        });
      }, 2500);
    } else {
      if (stepTimer.current) {
        clearInterval(stepTimer.current);
        stepTimer.current = null;
      }
    }
    return () => {
      if (stepTimer.current) {
        clearInterval(stepTimer.current);
        stepTimer.current = null;
      }
    };
  }, [analyzing]);

  const handleRunAnalysis = async () => {
    if (!projectId) return;
    setAnalyzing(true);
    setAnalysisError(null);
    setAnalysisResult(null);
    try {
      const result = await analysisService.runAnalysis(projectId);
      setAnalysisResult(result);
      setCurrentStep(analysisSteps.length - 1);
      refresh();
      fetchContext();
      fetchIntelligence();
    } catch (e: unknown) {
      setAnalysisError(e instanceof Error ? e.message : 'Analysis failed');
    } finally {
      setAnalyzing(false);
    }
  };

  if (!project) return null;

  const isAnalyzed =
    project.status === 'ANALYZED' || project.status === 'COMPLETED' || analysisResult !== null;
  const isRunning = analyzing || project.status === 'ANALYZING';

  function parseField<T>(raw: string | null | undefined): T[] {
    if (!raw) return [];
    try {
      return JSON.parse(raw) as T[];
    } catch {
      return [];
    }
  }

  const recommendations = parseField<{
    recommendation_id: string;
    action: string;
    confidence: string;
    expected_benefit?: string;
    implementation_effort?: string;
  }>(intelligence?.recommendations);
  const findings = parseField<{ finding_id: string; description: string; severity: string }>(
    intelligence?.findings
  );
  const riskAssessments = parseField<{
    risk_id: string;
    description: string;
    impact: string;
    confidence: string;
  }>(intelligence?.risk_assessment);
  const highRiskCount = riskAssessments.filter((r) => r.impact === 'high').length;
  const evidenceCount = projectContext?.evidenceItems.length ?? 0;

  return (
    <div className="project-overview-page">
      {analysisError && <ErrorMessage message={analysisError} />}

      {projectContextLoading ? (
        <SkeletonHero />
      ) : (
        <section className="migration-summary" aria-label="Migration Summary">
          <div className="summary-primary">
            <div className="summary-header">
              <div>
                <h2 className="summary-title">{project.name}</h2>
                <div className="summary-meta">
                  <span className={`status-badge status-${project.status.toLowerCase()}`}>
                    {statusLabels[project.status] ?? project.status}
                  </span>
                  {intelligence?.confidence_level && (
                    <span className={`conf-badge conf-${intelligence.confidence_level}`}>
                      Confidence: {intelligence.confidence_level}
                    </span>
                  )}
                  <span className="summary-priority">{priorityValueToLabel(project.priority)}</span>
                </div>
              </div>
            </div>

            <div className="summary-route">
              <span className="tech-label from">
                {project.current_technology ?? '?'}
                {project.current_version ? ` ${project.current_version}` : ''}
              </span>
              <span className="route-arrow" aria-hidden="true">
                &rarr;
              </span>
              <span className="tech-label to">
                {project.target_technology ?? '?'}
                {project.target_version ? ` ${project.target_version}` : ''}
              </span>
            </div>

            {project.objective && <p className="summary-objective">{project.objective}</p>}

            {isAnalyzed && !analyzing && (
              <div className="summary-stats">
                <div className="stat">
                  <span className="stat-value">{findings.length}</span>
                  <span className="stat-label">Findings</span>
                </div>
                <div className="stat">
                  <span className="stat-value">{recommendations.length}</span>
                  <span className="stat-label">Recommendations</span>
                </div>
                <div className="stat">
                  <span className="stat-value">{projectContext?.knowledgeItems.length ?? 0}</span>
                  <span className="stat-label">Knowledge Items</span>
                </div>
                <div className="stat">
                  <span className="stat-value">{evidenceCount}</span>
                  <span className="stat-label">Evidence Items</span>
                </div>
                <div className="stat">
                  <span className="stat-value">{highRiskCount}</span>
                  <span className="stat-label">High Risks</span>
                </div>
              </div>
            )}
          </div>
        </section>
      )}

      <div className="overview-grid">
        <div className="overview-card">
          <h3>Project Info</h3>
          <dl className="info-list">
            <dt>Priority</dt>
            <dd>{priorityValueToLabel(project.priority)}</dd>
            <dt>Created</dt>
            <dd>{new Date(project.created_at).toLocaleDateString()}</dd>
            <dt>Updated</dt>
            <dd>{new Date(project.updated_at).toLocaleDateString()}</dd>
            {project.completed_at && (
              <>
                <dt>Completed</dt>
                <dd>{new Date(project.completed_at).toLocaleDateString()}</dd>
              </>
            )}
          </dl>
        </div>

        <div className="overview-card">
          <h3>Migration Path</h3>
          <dl className="info-list">
            <dt>Current</dt>
            <dd>
              {project.current_technology ?? '—'} {project.current_version ?? ''}
            </dd>
            <dt>Target</dt>
            <dd>
              {project.target_technology ?? '—'} {project.target_version ?? ''}
            </dd>
          </dl>
        </div>

        <div className="overview-card">
          <h3>Status</h3>
          <ol className="status-timeline" aria-label="Project status timeline">
            {statusOrder.map((s) => (
              <li
                key={s}
                className={`status-step ${project.status === s ? 'active' : ''} ${
                  isStepCompleted(project.status, s) ? 'completed' : ''
                }`}
                aria-current={project.status === s ? 'step' : undefined}
              >
                <div className="step-indicator" aria-hidden="true" />
                <span className="step-label">{statusLabels[s] ?? s}</span>
              </li>
            ))}
          </ol>
          <div className="analysis-actions">
            <button
              className="btn btn-primary"
              onClick={handleRunAnalysis}
              disabled={isRunning}
              aria-label="Run Migration Analysis"
            >
              {isRunning ? 'Analyzing...' : 'Run Migration Analysis'}
            </button>
            {analysisError && <div className="form-error">{analysisError}</div>}
          </div>
        </div>

        {isAnalyzed && !analyzing && findings.length > 0 && (
          <div className="overview-card">
            <h3>Findings Overview</h3>
            <div className="summary-stats">
              <div className="stat">
                <span className="stat-value">{findings.length}</span>
                <span className="stat-label">Findings</span>
              </div>
              <div className="stat">
                <span className="stat-value">{recommendations.length}</span>
                <span className="stat-label">Recommendations</span>
              </div>
              <div className="stat">
                <span className="stat-value">{highRiskCount}</span>
                <span className="stat-label">High Risks</span>
              </div>
              {intelligence?.confidence_level && (
                <div className="stat">
                  <span
                    className={`stat-value conf-${intelligence.confidence_level}`}
                    style={{ fontSize: '1rem' }}
                  >
                    {intelligence.confidence_level}
                  </span>
                  <span className="stat-label">Confidence</span>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {isRunning && (
        <section className="analysis-progress-section" aria-label="Analysis Progress">
          <ol className="progress-step-list">
            {analysisSteps.map((step, idx) => {
              const isDone = idx < currentStep;
              const isActive = idx === currentStep;
              return (
                <li
                  key={step.id}
                  className={`progress-step-item ${isDone ? 'step-completed' : ''} ${
                    isActive ? 'step-active' : ''
                  } ${!isDone && !isActive ? 'step-pending' : ''}`}
                >
                  <div className="step-marker" aria-hidden="true">
                    {isDone ? '\u2713' : '\u25CF'}
                  </div>
                  <div className="step-content">
                    <span className="step-label-text">{step.label}</span>
                    <span className="step-description">{step.desc}</span>
                  </div>
                </li>
              );
            })}
          </ol>
          <SkeletonLine style={{ width: '70%' }} />
        </section>
      )}

      {analysisResult && !analyzing && (
        <section className="analysis-complete-section" aria-label="Analysis Complete">
          <div className="overview-card">
            <h3>Analysis Complete</h3>
            <div className="summary-stats">
              <div className="stat">
                <span className="stat-value">
                  {analysisResult.intelligence_summary.findings_count}
                </span>
                <span className="stat-label">Findings</span>
              </div>
              <div className="stat">
                <span className="stat-value">
                  {analysisResult.intelligence_summary.recommendations_count}
                </span>
                <span className="stat-label">Recommendations</span>
              </div>
              <div className="stat">
                <span className="stat-value">
                  {analysisResult.intelligence_summary.insights_count}
                </span>
                <span className="stat-label">Insights</span>
              </div>
              <div className="stat">
                <span className="stat-value">{analysisResult.knowledge_items_created}</span>
                <span className="stat-label">Knowledge Items</span>
              </div>
              {analysisResult.intelligence_summary.confidence && (
                <div className="stat">
                  <span
                    className={`stat-value conf-${analysisResult.intelligence_summary.confidence}`}
                  >
                    {analysisResult.intelligence_summary.confidence}
                  </span>
                  <span className="stat-label">Confidence</span>
                </div>
              )}
            </div>
            {analysisResult.rerun && (
              <p className="rerun-note">Re-analysis: existing artifacts were updated.</p>
            )}
            <div className="analysis-next-actions">
              <button className="btn btn-secondary" onClick={() => navigate('knowledge')}>
                Browse Knowledge
              </button>
              <button className="btn btn-secondary" onClick={() => navigate('intelligence')}>
                View Intelligence
              </button>
              <button className="btn btn-secondary" onClick={() => navigate('evidence')}>
                Review Evidence
              </button>
              <button className="btn btn-secondary" onClick={() => navigate('ai')}>
                Ask AI Assistant
              </button>
            </div>
          </div>
        </section>
      )}

      {isAnalyzed && !analyzing && (
        <div className="overview-grid">
          {contextLoading && <SkeletonLine style={{ width: '60%' }} />}
          {contextData?.technology_view && Object.keys(contextData.technology_view).length > 0 && (
            <div className="overview-card">
              <h3>Technologies Detected</h3>
              <table className="tech-table">
                <thead>
                  <tr>
                    <th scope="col">Technology</th>
                    <th scope="col">Version</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(contextData.technology_view).map(([tech, ver]) => (
                    <tr key={tech}>
                      <td>{tech}</td>
                      <td>{String(ver)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
