import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect } from 'vitest';
import { ProjectCard } from './ProjectCard';
import type { Project } from '../../types/project';

const mockProject: Project = {
  id: '1',
  name: 'Test Project',
  objective: 'A test migration project',
  current_technology: 'Java 8',
  target_technology: 'Java 17',
  status: 'ANALYZING',
  priority: 75,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-06-15T00:00:00Z',
  completed_at: null,
  current_version: null,
  target_version: null,
};

function renderWithRouter(ui: React.ReactElement) {
  return render(<MemoryRouter>{ui}</MemoryRouter>);
}

describe('ProjectCard', () => {
  it('renders project name', () => {
    renderWithRouter(<ProjectCard project={mockProject} />);
    expect(screen.getByText('Test Project')).toBeInTheDocument();
  });

  it('renders status badge', () => {
    renderWithRouter(<ProjectCard project={mockProject} />);
    expect(screen.getByText('Analyzing')).toBeInTheDocument();
  });

  it('renders priority as label', () => {
    renderWithRouter(<ProjectCard project={mockProject} />);
    expect(screen.getByText('Priority: HIGH')).toBeInTheDocument();
  });

  it('renders objective when present', () => {
    renderWithRouter(<ProjectCard project={mockProject} />);
    expect(screen.getByText('A test migration project')).toBeInTheDocument();
  });
});
