import { useCallback, useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useProject } from '../../context/ProjectContext';
import { SkeletonPage } from '../../components/Skeleton';
import { ErrorMessage } from '../../components/ErrorMessage';
import {
  knowledgeService,
  type KnowledgeItem,
  type KnowledgeVersion,
} from '../../services/knowledgeService';

export default function KnowledgeDetailPage() {
  const { kid } = useParams<{ kid: string }>();
  const { projectId } = useProject();
  const navigate = useNavigate();

  const [item, setItem] = useState<KnowledgeItem | null>(null);
  const [versions, setVersions] = useState<KnowledgeVersion[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetch = useCallback(async () => {
    if (!kid || !projectId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [knowledgeItem, versionResult] = await Promise.all([
        knowledgeService.getById(projectId, kid),
        knowledgeService.getVersions(projectId, kid),
      ]);
      setItem(knowledgeItem);
      setVersions(versionResult.items);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load knowledge item');
    } finally {
      setLoading(false);
    }
  }, [kid, projectId]);

  useEffect(() => {
    fetch();
  }, [fetch]);

  if (loading) return <SkeletonPage />;
  if (error) return <ErrorMessage message={error} onRetry={fetch} />;

  if (!kid || !projectId)
    return <p className="empty-state">Select a project to view knowledge details.</p>;

  return (
    <div className="knowledge-detail-page">
      <header className="page-header">
        <div>
          <button
            className="btn btn-secondary"
            onClick={() => navigate('/projects/' + projectId + '/knowledge')}
            aria-label="Back to knowledge"
          >
            &larr; Back
          </button>
          <h2>{item?.title ?? 'Knowledge Item'}</h2>
        </div>
      </header>

      {item && (
        <div className="overview-grid">
          <div className="overview-card">
            <h3>Metadata</h3>
            <dl className="info-list">
              <dt>ID</dt>
              <dd>{item.id}</dd>
              <dt>Category</dt>
              <dd>{item.knowledge_category}</dd>
              <dt>Version</dt>
              <dd>{item.version}</dd>
              <dt>Status</dt>
              <dd>{item.validation_status}</dd>
              <dt>Lifecycle</dt>
              <dd>{item.lifecycle_stage}</dd>
              <dt>Confidence</dt>
              <dd>
                {item.confidence_score != null
                  ? `${(item.confidence_score * 100).toFixed(0)}%`
                  : '—'}
              </dd>
              <dt>Created</dt>
              <dd>{new Date(item.created_at).toLocaleDateString()}</dd>
              <dt>Updated</dt>
              <dd>{new Date(item.updated_at).toLocaleDateString()}</dd>
            </dl>
          </div>

          {item.description && (
            <div className="overview-card">
              <h3>Description</h3>
              <p>{item.description}</p>
            </div>
          )}

          <div className="overview-card">
            <h3>Version History</h3>
            {versions.length > 0 ? (
              <ul className="version-list">
                {versions.map((v) => (
                  <li key={v.id}>
                    v{v.version_number} — {v.change_summary ?? 'No summary'}
                    <span className="version-date">
                      {' '}
                      ({new Date(v.created_at).toLocaleDateString()})
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="empty-state">No version history available.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
