import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ConfidenceIndicator } from './ConfidenceIndicator';

describe('ConfidenceIndicator', () => {
  it('renders percentage value', () => {
    render(<ConfidenceIndicator value={85} />);
    expect(screen.getByText('85%')).toBeInTheDocument();
  });

  it('renders label when provided', () => {
    render(<ConfidenceIndicator value={72} label="Migration Readiness" />);
    expect(screen.getByText('Migration Readiness')).toBeInTheDocument();
  });

  it('clamps values above 100', () => {
    render(<ConfidenceIndicator value={150} />);
    expect(screen.getByText('100%')).toBeInTheDocument();
  });

  it('clamps values below 0', () => {
    render(<ConfidenceIndicator value={-10} />);
    expect(screen.getByText('0%')).toBeInTheDocument();
  });

  it('sets accessible label', () => {
    render(<ConfidenceIndicator value={92} label="Test" />);
    expect(screen.getByLabelText('Test: 92%')).toBeInTheDocument();
  });
});
