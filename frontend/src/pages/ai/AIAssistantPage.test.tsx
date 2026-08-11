import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import AIAssistantPage from './AIAssistantPage';
import { renderWithProject } from '../../test/testUtils';

describe('AIAssistantPage', () => {
  it('renders heading', () => {
    render(renderWithProject(<AIAssistantPage />));
    expect(screen.getByText('AI Assistant')).toBeInTheDocument();
  });

  it('renders chat container', () => {
    render(renderWithProject(<AIAssistantPage />));
    expect(screen.getByRole('log')).toBeInTheDocument();
  });
});
