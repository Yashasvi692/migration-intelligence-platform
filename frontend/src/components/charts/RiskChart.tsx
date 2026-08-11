export interface RiskItem {
  label: string;
  value: number;
  color: 'high' | 'medium' | 'low';
}

interface RiskChartProps {
  items: RiskItem[];
  title?: string;
}

export function RiskChart({ items, title }: RiskChartProps) {
  const maxValue = Math.max(...items.map((i) => i.value), 1);
  return (
    <div className="risk-chart" role="figure" aria-label={title ?? 'Risk distribution'}>
      {title && <h4 className="chart-title">{title}</h4>}
      <div className="risk-chart-bars">
        {items.map((item) => (
          <div key={item.label} className="risk-chart-row">
            <span className="risk-chart-label">{item.label}</span>
            <div className="risk-chart-bar-track">
              <div
                className={`risk-chart-bar-fill fill-${item.color}`}
                role="progressbar"
                aria-valuenow={item.value}
                aria-valuemin={0}
                aria-valuemax={maxValue}
                aria-label={`${item.label}: ${item.value}`}
                style={{ width: `${(item.value / maxValue) * 100}%` }}
              />
            </div>
            <span className="risk-chart-value">{item.value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
