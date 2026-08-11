import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { TraceabilityDiagram } from './TraceabilityDiagram';

describe('TraceabilityDiagram', () => {
  const links = [
    {
      from: 'High CPU Usage',
      fromType: 'finding' as const,
      to: 'Log Analysis #42',
      toType: 'evidence' as const,
    },
    {
      from: 'Upgrade to Java 21',
      fromType: 'recommendation' as const,
      to: 'Migration KB',
      toType: 'knowledge' as const,
    },
  ];

  it('renders title when provided', () => {
    render(<TraceabilityDiagram links={links} title="Traceability" />);
    expect(screen.getByText('Traceability')).toBeInTheDocument();
  });

  it('renders source names', () => {
    render(<TraceabilityDiagram links={links} />);
    expect(screen.getByText('High CPU Usage')).toBeInTheDocument();
    expect(screen.getByText('Upgrade to Java 21')).toBeInTheDocument();
  });

  it('renders target names', () => {
    render(<TraceabilityDiagram links={links} />);
    expect(screen.getByText('Log Analysis #42')).toBeInTheDocument();
    expect(screen.getByText('Migration KB')).toBeInTheDocument();
  });

  it('renders type badges', () => {
    render(<TraceabilityDiagram links={links} />);
    expect(screen.getAllByText('finding').length).toBeGreaterThan(0);
    expect(screen.getAllByText('evidence').length).toBeGreaterThan(0);
    expect(screen.getAllByText('recommendation').length).toBeGreaterThan(0);
    expect(screen.getAllByText('knowledge').length).toBeGreaterThan(0);
  });

  it('shows empty state when no links', () => {
    render(<TraceabilityDiagram links={[]} />);
    expect(screen.getByText('No traceability links available.')).toBeInTheDocument();
  });
});
