import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { CurrentArchitecture } from './CurrentArchitecture';

describe('CurrentArchitecture', () => {
  const nodes = [
    { id: '1', label: 'Java 8', layer: 'application', status: 'current' as const },
    { id: '2', label: 'Oracle DB', layer: 'data', status: 'current' as const },
    { id: '3', label: 'Tomcat', layer: 'infrastructure', status: 'retired' as const },
  ];
  const edges = [{ from: '1', to: '2', label: 'JDBC' }];

  it('renders title when provided', () => {
    render(<CurrentArchitecture nodes={nodes} edges={edges} title="Current Architecture" />);
    expect(screen.getByText('Current Architecture')).toBeInTheDocument();
  });

  it('renders without title', () => {
    render(<CurrentArchitecture nodes={nodes} edges={edges} />);
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
  });

  it('renders all node labels', () => {
    render(<CurrentArchitecture nodes={nodes} edges={edges} />);
    expect(screen.getAllByText('Java 8').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Oracle DB').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Tomcat').length).toBeGreaterThan(0);
  });

  it('renders edge labels', () => {
    render(<CurrentArchitecture nodes={nodes} edges={edges} />);
    expect(screen.getByText('JDBC')).toBeInTheDocument();
  });

  it('sets accessible aria-label on the SVG', () => {
    render(<CurrentArchitecture nodes={nodes} edges={edges} />);
    expect(screen.getByRole('img')).toHaveAttribute(
      'aria-label',
      expect.stringContaining('Current architecture')
    );
  });

  it('handles empty nodes', () => {
    render(<CurrentArchitecture nodes={[]} edges={[]} />);
    expect(screen.getByRole('figure')).toBeInTheDocument();
  });
});
