import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useProject } from '../../context/ProjectContext';
import { SkeletonPage } from '../../components/Skeleton';
import { ErrorMessage } from '../../components/ErrorMessage';
import {
  intelligenceService,
  type MigrationIntelligence,
} from '../../services/intelligenceService';

interface Recommendation {
  recommendation_id: string;
  action: string;
  confidence: string;
  related_risks?: string[];
  expected_benefit?: string;
  implementation_effort?: string;
  rationale?: string;
  evidence_refs?: string[];
  dependencies?: string[];
}
interface RiskAssessment {
  risk_id: string;
  description: string;
  impact: string;
  confidence: string;
  mitigation?: string;
}

interface Alternative {
  alternative_id: string;
  description: string;
  complexity: string;
  confidence: string;
}

function parseField<T>(raw: string | null | undefined): T[] {
  if (!raw) return [];
  try {
    return JSON.parse(raw) as T[];
  } catch {
    return [];
  }
}

const confMap: Record<string, number> = { high: 90, medium: 70, low: 40 };

export default function IntelligenceDashboardPage() {
  const { projectId, project } = useProject();

  const [intelligence, setIntelligence] = useState<MigrationIntelligence | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetch = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const latest = await intelligenceService.getLatest(projectId);
      setIntelligence(latest);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load intelligence');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    fetch();
  }, [fetch]);

  const recommendations: Recommendation[] = parseField(intelligence?.recommendations);
  const riskAssessments: RiskAssessment[] = parseField(intelligence?.risk_assessment);
  const alternatives: Alternative[] = parseField(intelligence?.alternative_analysis);
  const findings = parseField<{ finding_id: string; description: string; severity: string }>(
    intelligence?.findings
  );

  const highRisk = riskAssessments.filter((r) => r.impact === 'high').length;
  const mediumRisk = riskAssessments.filter((r) => r.impact === 'medium').length;
  const lowRisk = riskAssessments.filter((r) => r.impact === 'low').length;
  const totalRisk = riskAssessments.length || 1;

  const avgConfidence = recommendations.length
    ? Math.round(
        recommendations.reduce((s, r) => s + (confMap[r.confidence] ?? 50), 0) /
          recommendations.length
      )
    : 0;

  return (
    <div className="intelligence-dashboard-page">
      <header className="page-header">
        <h2>Migration Intelligence</h2>
        {project && <span className="knowledge-context-hint">{project.name}</span>}
      </header>

      {loading && <SkeletonPage />}
      {error && <ErrorMessage message={error} onRetry={fetch} />}

      {!loading && !error && !intelligence && (
        <p className="empty-state">No intelligence data found. Run migration analysis first.</p>
      )}

      {!loading && !error && intelligence && (
        <>
          <div className="overview-grid">
            <div className="overview-card">
              <h3>Summary</h3>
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
                  <span className="stat-value">{alternatives.length}</span>
                  <span className="stat-label">Alternatives</span>
                </div>
                <div className="stat">
                  <span className="stat-value">{avgConfidence}%</span>
                  <span className="stat-label">Avg Confidence</span>
                </div>
              </div>
            </div>

            {riskAssessments.length > 0 && (
              <div className="overview-card">
                <h3>Risk Overview</h3>
                <div className="risk-bars">
                  <div className="risk-bar">
                    <span>High</span>
                    <div className="bar">
                      <div
                        className="bar-fill fill-high"
                        role="progressbar"
                        aria-valuenow={Math.round((highRisk / totalRisk) * 100)}
                        aria-valuemin={0}
                        aria-valuemax={100}
                        aria-label={`High risk: ${Math.round((highRisk / totalRisk) * 100)}%`}
                        style={{ width: `${Math.round((highRisk / totalRisk) * 100)}%` }}
                      />
                    </div>
                    <span
                      style={{
                        fontSize: '0.8rem',
                        fontWeight: 600,
                        minWidth: 30,
                        textAlign: 'right',
                      }}
                    >
                      {highRisk}
                    </span>
                  </div>
                  <div className="risk-bar">
                    <span>Medium</span>
                    <div className="bar">
                      <div
                        className="bar-fill fill-medium"
                        role="progressbar"
                        aria-valuenow={Math.round((mediumRisk / totalRisk) * 100)}
                        aria-valuemin={0}
                        aria-valuemax={100}
                        aria-label={`Medium risk: ${Math.round((mediumRisk / totalRisk) * 100)}%`}
                        style={{ width: `${Math.round((mediumRisk / totalRisk) * 100)}%` }}
                      />
                    </div>
                    <span
                      style={{
                        fontSize: '0.8rem',
                        fontWeight: 600,
                        minWidth: 30,
                        textAlign: 'right',
                      }}
                    >
                      {mediumRisk}
                    </span>
                  </div>
                  <div className="risk-bar">
                    <span>Low</span>
                    <div className="bar">
                      <div
                        className="bar-fill fill-low"
                        role="progressbar"
                        aria-valuenow={Math.round((lowRisk / totalRisk) * 100)}
                        aria-valuemin={0}
                        aria-valuemax={100}
                        aria-label={`Low risk: ${Math.round((lowRisk / totalRisk) * 100)}%`}
                        style={{ width: `${Math.round((lowRisk / totalRisk) * 100)}%` }}
                      />
                    </div>
                    <span
                      style={{
                        fontSize: '0.8rem',
                        fontWeight: 600,
                        minWidth: 30,
                        textAlign: 'right',
                      }}
                    >
                      {lowRisk}
                    </span>
                  </div>
                </div>
              </div>
            )}
          </div>

          {findings.length > 0 && (
            <div className="overview-card" style={{ marginTop: 20 }}>
              <h3>Findings</h3>
              <table className="tech-table">
                <thead>
                  <tr>
                    <th scope="col">Finding</th>
                    <th scope="col">Severity</th>
                  </tr>
                </thead>
                <tbody>
                  {findings.map((f) => (
                    <tr key={f.finding_id}>
                      <td>{f.description}</td>
                      <td>
                        <span className={`conf-badge conf-${f.severity}`}>{f.severity}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {recommendations.length > 0 && (
            <div className="rec-list">
              <h3>Recommendations</h3>
              <ul>
                {recommendations.map((r) => (
                  <li key={r.recommendation_id}>
                    <Link
                      to={`/projects/${projectId}/intelligence/${intelligence.id}?recId=${r.recommendation_id}`}
                      className="rec-card"
                      aria-label={`View recommendation: ${r.action}`}
                    >
                      <div className="rec-header">
                        <h4>{r.action}</h4>
                        <span className={`conf-badge conf-${r.confidence}`}>
                          {r.confidence} confidence
                        </span>
                      </div>
                      <div className="rec-meta">
                        {r.expected_benefit && (
                          <span className="meta-chip meta-benefit" title="Expected benefit">
                            {r.expected_benefit}
                          </span>
                        )}
                        {r.implementation_effort && (
                          <span className="meta-chip meta-effort" title="Implementation effort">
                            {r.implementation_effort}
                          </span>
                        )}
                        {r.related_risks && r.related_risks.length > 0 && (
                          <span className="meta-chip meta-risks">
                            {r.related_risks.length} risk{r.related_risks.length !== 1 ? 's' : ''}
                          </span>
                        )}
                        {r.evidence_refs && r.evidence_refs.length > 0 && (
                          <span className="meta-chip meta-evidence">
                            {r.evidence_refs.length} evidence ref
                            {r.evidence_refs.length !== 1 ? 's' : ''}
                          </span>
                        )}
                        {r.dependencies && r.dependencies.length > 0 && (
                          <span className="meta-chip meta-alternatives">
                            {r.dependencies.length} dependenc
                            {r.dependencies.length !== 1 ? 'ies' : 'y'}
                          </span>
                        )}
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {alternatives.length > 0 && (
            <div className="overview-card" style={{ marginTop: 20 }}>
              <h3>Alternative Strategies</h3>
              <table className="tech-table">
                <thead>
                  <tr>
                    <th scope="col">Strategy</th>
                    <th scope="col">Complexity</th>
                    <th scope="col">Confidence</th>
                  </tr>
                </thead>
                <tbody>
                  {alternatives.map((a) => (
                    <tr key={a.alternative_id}>
                      <td>{a.description}</td>
                      <td>{a.complexity}</td>
                      <td>
                        <span className={`conf-badge conf-${a.confidence}`}>{a.confidence}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}
