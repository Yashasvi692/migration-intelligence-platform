import { useCallback, useEffect, useState } from 'react';
import { useProject } from '../../context/ProjectContext';
import { SkeletonList } from '../../components/Skeleton';
import { ErrorMessage } from '../../components/ErrorMessage';
import { intelligenceService } from '../../services/intelligenceService';

interface EvidenceItem {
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

const CATEGORY_TONES: Record<string, string> = {
  technology: 'tech',
  dependency: 'dep',
  framework: 'fw',
  architecture: 'arch',
  library: 'lib',
  compatibility: 'compat',
  risk: 'risk',
  security: 'security',
};

function categoryTone(category: string): string {
  return CATEGORY_TONES[category.toLowerCase()] ?? 'default';
}

export default function EvidenceExplorerPage() {
  const { projectId } = useProject();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [evidenceItems, setEvidenceItems] = useState<EvidenceItem[]>([]);

  const fetch = useCallback(async () => {
    if (!projectId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const latest = await intelligenceService.getLatest(projectId);
      if (latest.supporting_evidence) {
        const parsed = JSON.parse(latest.supporting_evidence);
        setEvidenceItems(parsed.items ?? []);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load evidence');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    fetch();
  }, [fetch]);

  const confSort = (c: number) => (c >= 0.7 ? 'high' : c >= 0.4 ? 'medium' : 'low');

  return (
    <div className="evidence-explorer-page">
      <header className="page-header">
        <h2>Evidence Explorer</h2>
      </header>

      {loading && <SkeletonList count={4} />}
      {error && <ErrorMessage message={error} onRetry={fetch} />}

      {!loading && !error && projectId && (
        <ul className="evidence-list">
          {evidenceItems.length > 0 ? (
            evidenceItems.map((e) => (
              <li key={e.knowledge_item_id} className="evidence-card">
                <div className="evidence-header">
                  <h4>{e.title}</h4>
                  <div className="evidence-badges">
                    {e.validation_status && (
                      <span
                        className={`evidence-status evidence-${
                          e.validation_status === 'validated'
                            ? 'verified'
                            : e.validation_status === 'pending'
                            ? 'pending'
                            : 'contested'
                        }`}
                      >
                        {e.validation_status}
                      </span>
                    )}
                    <span className={`conf-badge conf-${confSort(e.confidence)}`}>
                      {confSort(e.confidence)} confidence
                    </span>
                  </div>
                </div>
                <div className="evidence-meta">
                  <span className={`evidence-category ev-cat-${categoryTone(e.category)}`}>
                    {e.category}
                  </span>
                  <span className="meta-source">Source: {e.source || 'Unknown'}</span>
                  <span className="meta-relevance">
                    Relevance: {Math.round(e.relevance_score * 100)}%
                  </span>
                </div>
                {e.description && <p className="evidence-description">{e.description}</p>}
                {e.tags && e.tags.length > 0 && (
                  <div className="evidence-tags">
                    {e.tags.map((t, i) => (
                      <span key={i} className="category-tag">
                        {t}
                      </span>
                    ))}
                  </div>
                )}
              </li>
            ))
          ) : (
            <p className="empty-state">
              No evidence items found. Generate intelligence for this project first.
            </p>
          )}
        </ul>
      )}
    </div>
  );
}
