import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { EvidenceSummary } from './EvidenceSummary';

describe('EvidenceSummary', () => {
  const items = [
    { category: 'Architecture', count: 12, status: 'verified' as const },
    { category: 'Dependencies', count: 5, status: 'pending' as const },
    { category: 'Security', count: 2, status: 'contested' as const },
  ];

  it('renders title when provided', () => {
    render(<EvidenceSummary items={items} title="Evidence Overview" />);
    expect(screen.getByText('Evidence Overview')).toBeInTheDocument();
  });

  it('renders total count', () => {
    render(<EvidenceSummary items={items} />);
    expect(screen.getByText('19 total evidence items')).toBeInTheDocument();
  });

  it('uses provided total', () => {
    render(<EvidenceSummary items={items} total={99} />);
    expect(screen.getByText('99 total evidence items')).toBeInTheDocument();
  });

  it('renders all categories', () => {
    render(<EvidenceSummary items={items} />);
    expect(screen.getByText('Architecture')).toBeInTheDocument();
    expect(screen.getByText('Dependencies')).toBeInTheDocument();
    expect(screen.getByText('Security')).toBeInTheDocument();
  });

  it('renders status labels', () => {
    render(<EvidenceSummary items={items} />);
    expect(screen.getByText('verified')).toBeInTheDocument();
    expect(screen.getByText('pending')).toBeInTheDocument();
    expect(screen.getByText('contested')).toBeInTheDocument();
  });

  it('renders table headers', () => {
    render(<EvidenceSummary items={items} />);
    expect(screen.getByText('Category')).toBeInTheDocument();
    expect(screen.getByText('Count')).toBeInTheDocument();
    expect(screen.getByText('Status')).toBeInTheDocument();
  });

  it('handles empty items', () => {
    render(<EvidenceSummary items={[]} />);
    expect(screen.getByText('0 total evidence items')).toBeInTheDocument();
  });
});
