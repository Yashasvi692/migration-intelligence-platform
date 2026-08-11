import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import KnowledgeBrowserPage from './KnowledgeBrowserPage';
import { renderWithProject } from '../../test/testUtils';

vi.mock('../../services/knowledgeService', () => ({
  knowledgeService: {
    list: vi.fn().mockResolvedValue({ items: [], total: 0 }),
  },
}));

describe('KnowledgeBrowserPage', () => {
  it('renders heading', () => {
    render(renderWithProject(<KnowledgeBrowserPage />));
    expect(screen.getByText('Knowledge')).toBeInTheDocument();
  });

  it('shows empty state when no knowledge items exist', async () => {
    render(renderWithProject(<KnowledgeBrowserPage />));
    expect(await screen.findByText(/Run migration analysis/i)).toBeInTheDocument();
  });
});
