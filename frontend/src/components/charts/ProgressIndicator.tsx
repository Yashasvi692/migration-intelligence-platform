export interface ProgressStep {
  label: string;
  status: 'pending' | 'active' | 'completed';
  description?: string;
}

interface ProgressIndicatorProps {
  steps: ProgressStep[];
  title?: string;
}

export function ProgressIndicator({ steps, title }: ProgressIndicatorProps) {
  return (
    <div
      className="progress-indicator"
      role="figure"
      aria-label={title ?? 'Progress'}
      aria-describedby={title ? undefined : undefined}
    >
      {title && <h4 className="chart-title">{title}</h4>}
      <ol className="progress-step-list">
        {steps.map((step) => (
          <li
            key={step.label}
            className={`progress-step-item step-${step.status}`}
            aria-current={step.status === 'active' ? 'step' : undefined}
          >
            <div className="step-marker">
              {step.status === 'completed' ? '✓' : step.status === 'active' ? '●' : '○'}
            </div>
            <div className="step-content">
              <span className="step-label-text">{step.label}</span>
              {step.description && <span className="step-description">{step.description}</span>}
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
