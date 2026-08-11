import { useNavigate } from 'react-router-dom';

const steps = [
  { id: 'upload', label: 'Upload Artifacts', done: true },
  { id: 'context', label: 'Context Analysis', done: true },
  { id: 'knowledge', label: 'Knowledge Lookup', active: true },
  { id: 'reasoning', label: 'Migration Reasoning' },
  { id: 'complete', label: 'Complete' },
];

export default function AnalysisProgressPage() {
  const navigate = useNavigate();

  return (
    <div className="analysis-progress-page">
      <header className="page-header">
        <div>
          <button
            className="btn btn-secondary"
            onClick={() => navigate('/projects')}
            aria-label="Back to projects"
          >
            &larr; Back
          </button>
          <h2>Analysis Progress</h2>
        </div>
      </header>

      <ol className="progress-timeline" aria-label="Analysis progress">
        {steps.map((s) => (
          <li
            key={s.id}
            className={`progress-step ${s.done ? 'done' : ''} ${s.active ? 'active' : ''}`}
            aria-current={s.active ? 'step' : undefined}
          >
            <div className="progress-indicator" aria-hidden="true">
              {s.done ? '\u2713' : s.active ? '\u25CF' : '\u25CB'}
            </div>
            <div className="progress-content">
              <h4>{s.label}</h4>
              {s.active && <p className="progress-status">Processing...</p>}
              {s.done && <p className="progress-status done">Complete</p>}
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
