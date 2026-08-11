import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import ProjectOverviewPage from './ProjectOverviewPage';
import { renderWithProject } from '../../test/testUtils';

describe('ProjectOverviewPage', () => {
  it('renders project info', () => {
    render(renderWithProject(<ProjectOverviewPage />));
    expect(screen.getByText('Project Info')).toBeInTheDocument();
  });

  it('renders migration path section', () => {
    render(renderWithProject(<ProjectOverviewPage />));
    expect(screen.getByText('Migration Path')).toBeInTheDocument();
  });

  it('renders status section', () => {
    render(renderWithProject(<ProjectOverviewPage />));
    expect(screen.getByText('Status')).toBeInTheDocument();
  });
});
