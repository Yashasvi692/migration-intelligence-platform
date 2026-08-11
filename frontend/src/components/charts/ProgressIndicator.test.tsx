import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ProgressIndicator } from './ProgressIndicator';

describe('ProgressIndicator', () => {
  const steps = [
    { label: 'Code Analysis', status: 'completed' as const, description: 'All files scanned' },
    {
      label: 'Dependency Resolution',
      status: 'active' as const,
      description: 'Resolving 12 dependencies',
    },
    { label: 'Migration Planning', status: 'pending' as const },
  ];

  it('renders title when provided', () => {
    render(<ProgressIndicator steps={steps} title="Migration Progress" />);
    expect(screen.getByText('Migration Progress')).toBeInTheDocument();
  });

  it('renders without title', () => {
    render(<ProgressIndicator steps={steps} />);
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
  });

  it('renders all step labels', () => {
    render(<ProgressIndicator steps={steps} />);
    expect(screen.getByText('Code Analysis')).toBeInTheDocument();
    expect(screen.getByText('Dependency Resolution')).toBeInTheDocument();
    expect(screen.getByText('Migration Planning')).toBeInTheDocument();
  });

  it('renders descriptions when provided', () => {
    render(<ProgressIndicator steps={steps} />);
    expect(screen.getByText('All files scanned')).toBeInTheDocument();
    expect(screen.getByText('Resolving 12 dependencies')).toBeInTheDocument();
  });

  it('sets aria-current on active step', () => {
    render(<ProgressIndicator steps={steps} />);
    const activeStep = screen.getByText('Dependency Resolution').closest('li');
    expect(activeStep).toHaveAttribute('aria-current', 'step');
  });

  it('renders as an ordered list', () => {
    render(<ProgressIndicator steps={steps} />);
    expect(screen.getByRole('list')).toBeInTheDocument();
  });

  it('handles empty steps', () => {
    render(<ProgressIndicator steps={[]} />);
    expect(screen.getByRole('figure')).toBeInTheDocument();
  });
});
