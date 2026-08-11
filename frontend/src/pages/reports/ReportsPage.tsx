import { useCallback, useEffect, useState } from 'react';
import { useProject } from '../../context/ProjectContext';
import { SkeletonCardGrid } from '../../components/Skeleton';
import {
  intelligenceService,
  type MigrationIntelligence,
} from '../../services/intelligenceService';

function parseField<T>(raw: string | null | undefined): T[] {
  if (!raw) return [];
  try {
    return JSON.parse(raw) as T[];
  } catch {
    return [];
  }
}

const REPORT_TYPES = [
  {
    id: 'summary',
    title: 'Migration Summary',
    description: 'Project overview and migration path',
    icon: 'M',
    tone: 'report-blue',
  },
  {
    id: 'findings',
    title: 'Findings Report',
    description: 'Detailed analysis findings and severity',
    icon: 'F',
    tone: 'report-violet',
  },
  {
    id: 'risks',
    title: 'Risk Assessment',
    description: 'Migration risks and mitigation strategies',
    icon: 'R',
    tone: 'report-amber',
  },
  {
    id: 'recommendations',
    title: 'Recommendations',
    description: 'Prioritized migration recommendations',
    icon: 'P',
    tone: 'report-green',
  },
];

export default function ReportsPage() {
  const { project, projectId } = useProject();
  const [intelligence, setIntelligence] = useState<MigrationIntelligence | null>(null);
  const [loading, setLoading] = useState(false);

  const fetch = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    try {
      const latest = await intelligenceService.getLatest(projectId);
      setIntelligence(latest);
    } catch {
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    if (project?.status === 'ANALYZED' || project?.status === 'COMPLETED') {
      fetch();
    }
  }, [project?.status, fetch]);

  const hasData =
    intelligence?.findings || intelligence?.recommendations || intelligence?.risk_assessment;

  const findingsCount = parseField<unknown>(intelligence?.findings).length;
  const recommendationsCount = parseField<unknown>(intelligence?.recommendations).length;
  const riskCount = parseField<unknown>(intelligence?.risk_assessment).length;

  const metaFor = (id: string): string | null => {
    if (id === 'summary')
      return `${findingsCount} findings · ${recommendationsCount} recommendations`;
    if (id === 'findings') return `${findingsCount} findings`;
    if (id === 'risks') return `${riskCount} risks`;
    if (id === 'recommendations') return `${recommendationsCount} recommendations`;
    return null;
  };

  return (
    <div className="reports-page">
      <header className="page-header">
        <h2>Reports</h2>
        {project && <span className="knowledge-context-hint">{project.name}</span>}
      </header>

      {loading && <SkeletonCardGrid count={4} />}

      {!loading && hasData && (
        <div className="overview-grid">
          <div className="overview-card">
            <h3>Available Reports</h3>
            <p className="reports-intro">
              Intelligence data is available for this project. Report generation capabilities will
              be available in a future update.
            </p>
            <div className="report-types">
              {REPORT_TYPES.map((rt) => (
                <div key={rt.id} className="report-type-card">
                  <div className={`report-type-icon ${rt.tone}`} aria-hidden="true">
                    {rt.icon}
                  </div>
                  <strong>{rt.title}</strong>
                  <span>{rt.description}</span>
                  {metaFor(rt.id) && <span className="report-type-meta">{metaFor(rt.id)}</span>}
                </div>
              ))}
            </div>
          </div>

          <div className="overview-card">
            <h3>Data Summary</h3>
            <dl className="info-list">
              <dt>Project</dt>
              <dd>{project?.name}</dd>
              <dt>Status</dt>
              <dd>{project?.status ?? '—'}</dd>
              <dt>Intelligence</dt>
              <dd>{intelligence ? 'Available' : '—'}</dd>
              <dt>Last Updated</dt>
              <dd>{intelligence ? new Date(intelligence.updated_at).toLocaleDateString() : '—'}</dd>
            </dl>
          </div>
        </div>
      )}

      {!loading && !hasData && (
        <div className="overview-card reports-empty-card">
          <h3>Generated Reports</h3>
          <p className="empty-state">
            Reports will be available here once the reporting module is activated.
            {(!project?.status || project.status === 'CREATED') &&
              ' Run migration analysis to generate data for reports.'}
          </p>
        </div>
      )}
    </div>
  );
}
