import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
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
  expected_benefit: string | null;
  rationale: string | null;
  implementation_effort?: string;
  timeline_estimate?: string;
  dependencies: string[];
  assumptions: string[];
  related_risks: string[];
  evidence_refs: string[];
  confidence: string;
}

interface Alternative {
  alternative_id: string;
  description: string;
  expected_benefits: string[];
  limitations: string[];
  risks: string[];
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

export default function RecommendationDetailPage() {
  const navigate = useNavigate();
  const { projectId } = useProject();
  const [searchParams] = useSearchParams();
  const recId = searchParams.get('recId');

  const [intelligence, setIntelligence] = useState<MigrationIntelligence | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetch = useCallback(async () => {
    if (!projectId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const latest = await intelligenceService.getLatest(projectId);
      setIntelligence(latest);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load recommendation detail');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    fetch();
  }, [fetch]);

  const recommendations: Recommendation[] = parseField(intelligence?.recommendations);
  const alternatives: Alternative[] = parseField(intelligence?.alternative_analysis);

  const rec = recId
    ? recommendations.find((r) => r.recommendation_id === recId)
    : recommendations[0];

  if (loading) return <SkeletonPage />;
  if (error) return <ErrorMessage message={error} onRetry={fetch} />;

  return (
    <div className="rec-detail-page">
      <header className="page-header">
        <div>
          <button
            className="btn btn-secondary"
            onClick={() => navigate('/projects/' + projectId + '/intelligence')}
            aria-label="Back to intelligence"
          >
            &larr; Back
          </button>
          <h2>Recommendation Detail</h2>
        </div>
      </header>

      {!projectId && (
        <p className="empty-state">Select a project to view recommendation details.</p>
      )}

      {rec && (
        <div className="overview-grid">
          <div className="overview-card rec-main-card">
            <h3>Recommendation</h3>
            <p className="rec-title">{rec.action}</p>
            <dl className="info-list">
              <dt>Confidence</dt>
              <dd>
                <span className={`conf-badge conf-${rec.confidence}`}>{rec.confidence}</span>
              </dd>
              {rec.expected_benefit && (
                <>
                  <dt>Expected Benefit</dt>
                  <dd>{rec.expected_benefit}</dd>
                </>
              )}
              {rec.implementation_effort && (
                <>
                  <dt>Effort</dt>
                  <dd>{rec.implementation_effort}</dd>
                </>
              )}
              {rec.timeline_estimate && (
                <>
                  <dt>Timeline</dt>
                  <dd>{rec.timeline_estimate}</dd>
                </>
              )}
            </dl>
            {rec.evidence_refs && rec.evidence_refs.length > 0 && (
              <div className="rec-evidence-refs">
                <span className="ref-label">Supporting Evidence</span>
                <div className="ref-tags">
                  {rec.evidence_refs.map((ref, i) => (
                    <span key={i} className="ref-tag">
                      {ref}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {rec.rationale && (
            <div className="overview-card">
              <h3>Rationale</h3>
              <p className="justification-text">{rec.rationale}</p>
            </div>
          )}

          {rec.dependencies && rec.dependencies.length > 0 && (
            <div className="overview-card">
              <h3>Dependencies</h3>
              <ul className="compact-list">
                {rec.dependencies.map((d, i) => (
                  <li key={i}>{d}</li>
                ))}
              </ul>
            </div>
          )}

          {rec.assumptions && rec.assumptions.length > 0 && (
            <div className="overview-card">
              <h3>Assumptions</h3>
              <ul className="compact-list">
                {rec.assumptions.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            </div>
          )}

          {rec.related_risks && rec.related_risks.length > 0 && (
            <div className="overview-card">
              <h3>Related Risks</h3>
              <ul className="compact-list">
                {rec.related_risks.map((risk, i) => (
                  <li key={i} className="risk-item">
                    {risk}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {alternatives.length > 0 && (
        <div className="overview-card rec-alternatives">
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

      {!rec && !loading && projectId && (
        <p className="empty-state">
          No recommendation found. Generate intelligence for this project first.
        </p>
      )}
    </div>
  );
}
