import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { RiskChart } from './RiskChart';

describe('RiskChart', () => {
  const items = [
    { label: 'High', value: 3, color: 'high' as const },
    { label: 'Medium', value: 5, color: 'medium' as const },
    { label: 'Low', value: 2, color: 'low' as const },
  ];

  it('renders title when provided', () => {
    render(<RiskChart items={items} title="Risk Overview" />);
    expect(screen.getByText('Risk Overview')).toBeInTheDocument();
  });

  it('renders without title', () => {
    render(<RiskChart items={items} />);
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
  });

  it('renders all risk items', () => {
    render(<RiskChart items={items} />);
    expect(screen.getByText('High')).toBeInTheDocument();
    expect(screen.getByText('Medium')).toBeInTheDocument();
    expect(screen.getByText('Low')).toBeInTheDocument();
  });

  it('shows values for each item', () => {
    render(<RiskChart items={items} />);
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(screen.getByText('5')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
  });

  it('sets accessible labels on progress bars', () => {
    render(<RiskChart items={items} />);
    expect(screen.getByLabelText('High: 3')).toBeInTheDocument();
    expect(screen.getByLabelText('Medium: 5')).toBeInTheDocument();
    expect(screen.getByLabelText('Low: 2')).toBeInTheDocument();
  });

  it('handles empty items', () => {
    render(<RiskChart items={[]} />);
    expect(screen.getByRole('figure')).toBeInTheDocument();
  });
});
