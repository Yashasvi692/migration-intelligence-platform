import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import IntelligenceDashboardPage from './IntelligenceDashboardPage';
import { renderWithProject } from '../../test/testUtils';

vi.mock('../../services/intelligenceService', () => ({
  intelligenceService: {
    getLatest: vi.fn().mockRejectedValue(new Error('No intelligence')),
  },
}));

describe('IntelligenceDashboardPage', () => {
  it('renders heading', () => {
    render(renderWithProject(<IntelligenceDashboardPage />));
    expect(screen.getByText('Migration Intelligence')).toBeInTheDocument();
  });

  it('shows error when intelligence fetch fails', async () => {
    render(renderWithProject(<IntelligenceDashboardPage />));
    expect(await screen.findByText(/No intelligence/i)).toBeInTheDocument();
  });
});
