import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useProject } from '../../context/ProjectContext';
import { SearchBar } from '../../components/SearchBar';
import { SkeletonCardGrid } from '../../components/Skeleton';
import { ErrorMessage } from '../../components/ErrorMessage';
import { knowledgeService, type KnowledgeItem } from '../../services/knowledgeService';

const MEANINGLESS = new Set(['', 'n/a', 'na', 'null', 'none', 'undefined', 'unknown', '-']);

function isMeaningful(value: string | null | undefined): boolean {
  if (value == null) return false;
  const normalized = value.trim().toLowerCase();
  return normalized.length > 0 && !MEANINGLESS.has(normalized);
}

export default function KnowledgeBrowserPage() {
  const { projectId, project } = useProject();

  const [items, setItems] = useState<KnowledgeItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');

  const fetch = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const result = await knowledgeService.list(projectId, 0, 100, undefined, search || undefined);
      setItems(result.items);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load knowledge items');
    } finally {
      setLoading(false);
    }
  }, [projectId, search]);

  useEffect(() => {
    fetch();
  }, [fetch]);

  return (
    <div className="knowledge-browser-page">
      <header className="page-header">
        <h2>Knowledge</h2>
        <div className="page-header-actions">
          {project && <span className="knowledge-context-hint">{project.name}</span>}
          <SearchBar value={search} onChange={setSearch} placeholder="Search knowledge..." />
        </div>
      </header>

      {loading && <SkeletonCardGrid count={6} />}
      {error && <ErrorMessage message={error} onRetry={fetch} />}

      {!loading && !error && (
        <>
          {items.length === 0 && (
            <p className="empty-state">
              {search
                ? 'No knowledge items match your search.'
                : 'No knowledge items found. Run migration analysis to generate knowledge.'}
            </p>
          )}
          <ul className="knowledge-list">
            {items.map((item) => (
              <li key={item.id}>
                <Link
                  to={`/projects/${projectId}/knowledge/${item.id}`}
                  className="knowledge-card"
                  aria-label={`View knowledge item: ${item.title}`}
                >
                  <h3 className="knowledge-card-title">{item.title}</h3>
                  <div className="knowledge-card-badges">
                    <span className="category-tag">{item.knowledge_category}</span>
                    {item.confidence_score != null && (
                      <span
                        className={`conf-badge ${
                          item.confidence_score >= 0.7
                            ? 'conf-high'
                            : item.confidence_score >= 0.4
                            ? 'conf-medium'
                            : 'conf-low'
                        }`}
                      >
                        {(item.confidence_score * 100).toFixed(0)}% confidence
                      </span>
                    )}
                    {isMeaningful(item.lifecycle_stage) && (
                      <span className={`lifecycle-badge lifecycle-${item.lifecycle_stage}`}>
                        {item.lifecycle_stage}
                      </span>
                    )}
                    {isMeaningful(item.validation_status) &&
                      item.validation_status.toLowerCase() !== 'draft' && (
                        <span className={`validation-badge validation-${item.validation_status}`}>
                          {item.validation_status}
                        </span>
                      )}
                  </div>
                  {item.description && <p className="knowledge-description">{item.description}</p>}
                  <div className="knowledge-card-footer">
                    <span>Updated {new Date(item.updated_at).toLocaleDateString()}</span>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
