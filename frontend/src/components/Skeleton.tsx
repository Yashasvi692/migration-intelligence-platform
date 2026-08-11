import type { CSSProperties } from 'react';

interface SkeletonLineProps {
  className?: string;
  style?: CSSProperties;
}

export function SkeletonLine({ className = '', style }: SkeletonLineProps) {
  return <div className={`skeleton skeleton-line ${className}`} style={style} aria-hidden="true" />;
}

export function SkeletonCard() {
  return (
    <div className="skeleton-card" aria-hidden="true">
      <div className="skeleton-card-header">
        <SkeletonLine className="title" />
      </div>
      <SkeletonLine className="text" />
      <SkeletonLine className="text short" />
    </div>
  );
}

export function SkeletonCardGrid({ count = 6 }: { count?: number }) {
  return (
    <div className="skeleton-grid" role="status" aria-live="polite" aria-label="Loading">
      {Array.from({ length: count }, (_, i) => (
        <SkeletonCard key={i} />
      ))}
    </div>
  );
}

export function SkeletonHero() {
  return (
    <div className="skeleton-hero" role="status" aria-live="polite" aria-label="Loading">
      <SkeletonLine className="title" />
      <SkeletonLine className="subtitle" />
      <div className="skeleton-stat-row">
        <div className="skeleton-stat">
          <SkeletonLine style={{ height: 28, width: 56 }} />
          <SkeletonLine style={{ height: 10, width: 72 }} />
        </div>
        <div className="skeleton-stat">
          <SkeletonLine style={{ height: 28, width: 56 }} />
          <SkeletonLine style={{ height: 10, width: 72 }} />
        </div>
        <div className="skeleton-stat">
          <SkeletonLine style={{ height: 28, width: 56 }} />
          <SkeletonLine style={{ height: 10, width: 72 }} />
        </div>
      </div>
    </div>
  );
}

export function SkeletonPage() {
  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <SkeletonLine className="title" />
      </div>
      <SkeletonCardGrid count={3} />
    </div>
  );
}

export function SkeletonList({ count = 4 }: { count?: number }) {
  return (
    <div role="status" aria-live="polite" aria-label="Loading">
      {Array.from({ length: count }, (_, i) => (
        <div className="skeleton-card" style={{ marginBottom: 12 }} aria-hidden="true" key={i}>
          <SkeletonLine className="title" />
          <SkeletonLine className="text short" />
        </div>
      ))}
    </div>
  );
}
