interface ConfidenceIndicatorProps {
  value: number;
  label?: string;
  size?: 'small' | 'medium' | 'large';
}

function confidenceColor(value: number): string {
  if (value >= 80) return 'high';
  if (value >= 50) return 'medium';
  return 'low';
}

export function ConfidenceIndicator({ value, label, size = 'medium' }: ConfidenceIndicatorProps) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div
      className={`confidence-indicator confidence-${size}`}
      role="figure"
      aria-label={label ?? `Confidence: ${clamped}%`}
    >
      {label && <span className="confidence-label">{label}</span>}
      <div className="confidence-track">
        <div
          className={`confidence-fill conf-${confidenceColor(clamped)}`}
          role="progressbar"
          aria-valuenow={clamped}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label={`${label ?? 'Confidence'}: ${clamped}%`}
          style={{ width: `${clamped}%` }}
        />
      </div>
      <span className={`confidence-value conf-${confidenceColor(clamped)}`}>{clamped}%</span>
    </div>
  );
}
