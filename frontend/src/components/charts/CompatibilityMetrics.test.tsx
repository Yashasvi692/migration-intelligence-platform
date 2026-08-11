import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { CompatibilityMetrics } from './CompatibilityMetrics';

describe('CompatibilityMetrics', () => {
  const metrics = [
    { label: 'Java', value: 92, status: 'good' as const },
    { label: 'Spring', value: 65, status: 'warning' as const },
    { label: 'Docker', value: 30, status: 'critical' as const },
  ];

  it('renders title when provided', () => {
    render(<CompatibilityMetrics metrics={metrics} title="Compatibility" />);
    expect(screen.getByText('Compatibility')).toBeInTheDocument();
  });

  it('renders without title', () => {
    render(<CompatibilityMetrics metrics={metrics} />);
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
  });

  it('renders all metric labels', () => {
    render(<CompatibilityMetrics metrics={metrics} />);
    expect(screen.getByText('Java')).toBeInTheDocument();
    expect(screen.getByText('Spring')).toBeInTheDocument();
    expect(screen.getByText('Docker')).toBeInTheDocument();
  });

  it('shows percentage values', () => {
    render(<CompatibilityMetrics metrics={metrics} />);
    expect(screen.getByText('92%')).toBeInTheDocument();
    expect(screen.getByText('65%')).toBeInTheDocument();
    expect(screen.getByText('30%')).toBeInTheDocument();
  });

  it('sets accessible labels on progress rings', () => {
    render(<CompatibilityMetrics metrics={metrics} />);
    expect(screen.getByLabelText('Java: 92%')).toBeInTheDocument();
    expect(screen.getByLabelText('Spring: 65%')).toBeInTheDocument();
    expect(screen.getByLabelText('Docker: 30%')).toBeInTheDocument();
  });

  it('handles empty metrics', () => {
    render(<CompatibilityMetrics metrics={[]} />);
    expect(screen.getByRole('figure')).toBeInTheDocument();
  });
});
