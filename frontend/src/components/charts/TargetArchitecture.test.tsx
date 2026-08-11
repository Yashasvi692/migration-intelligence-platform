import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { TargetArchitecture } from './TargetArchitecture';

describe('TargetArchitecture', () => {
  const nodes = [
    { id: '1', label: 'Java 21', layer: 'application', status: 'target' as const },
    { id: '2', label: 'PostgreSQL', layer: 'data', status: 'target' as const },
    { id: '3', label: 'Docker', layer: 'infrastructure', status: 'target' as const },
  ];
  const edges = [
    { from: '1', to: '2', label: 'JDBC' },
    { from: '1', to: '3', label: 'deploy' },
  ];

  it('renders title when provided', () => {
    render(<TargetArchitecture nodes={nodes} edges={edges} title="Target Architecture" />);
    expect(screen.getByText('Target Architecture')).toBeInTheDocument();
  });

  it('renders without title', () => {
    render(<TargetArchitecture nodes={nodes} edges={edges} />);
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
  });

  it('renders all node labels', () => {
    render(<TargetArchitecture nodes={nodes} edges={edges} />);
    expect(screen.getAllByText('Java 21').length).toBeGreaterThan(0);
    expect(screen.getAllByText('PostgreSQL').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Docker').length).toBeGreaterThan(0);
  });

  it('renders edge labels', () => {
    render(<TargetArchitecture nodes={nodes} edges={edges} />);
    expect(screen.getByText('JDBC')).toBeInTheDocument();
    expect(screen.getByText('deploy')).toBeInTheDocument();
  });

  it('sets accessible aria-label on the SVG', () => {
    render(<TargetArchitecture nodes={nodes} edges={edges} />);
    expect(screen.getByRole('img')).toHaveAttribute(
      'aria-label',
      expect.stringContaining('Target architecture')
    );
  });

  it('handles empty nodes', () => {
    render(<TargetArchitecture nodes={[]} edges={[]} />);
    expect(screen.getByRole('figure')).toBeInTheDocument();
  });
});
