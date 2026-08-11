export interface MetricItem {
  label: string;
  value: number;
  status: 'good' | 'warning' | 'critical';
}

interface CompatibilityMetricsProps {
  metrics: MetricItem[];
  title?: string;
}

export function CompatibilityMetrics({ metrics, title }: CompatibilityMetricsProps) {
  return (
    <div
      className="compatibility-metrics"
      role="figure"
      aria-label={title ?? 'Compatibility metrics'}
    >
      {title && <h4 className="chart-title">{title}</h4>}
      <div className="metrics-grid">
        {metrics.map((m) => (
          <div key={m.label} className={`metric-card metric-${m.status}`}>
            <div
              className="metric-ring"
              role="progressbar"
              aria-valuenow={m.value}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label={`${m.label}: ${m.value}%`}
            >
              <svg viewBox="0 0 120 120" className="metric-ring-svg">
                <circle className="metric-ring-bg" cx="60" cy="60" r="52" />
                <circle
                  className="metric-ring-fill"
                  cx="60"
                  cy="60"
                  r="52"
                  strokeDasharray={`${(m.value / 100) * 326.73} 326.73`}
                />
              </svg>
              <span className="metric-ring-value">{m.value}%</span>
            </div>
            <span className="metric-label">{m.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
