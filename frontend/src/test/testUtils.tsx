import type { ReactNode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { ProjectContext } from '../context/ProjectContext';

const mockProject = {
  id: 'test-project-id',
  name: 'Test Project',
  objective: 'Test migration objective',
  current_technology: 'Java 8',
  target_technology: 'Java 17',
  current_version: null,
  target_version: null,
  status: 'CREATED' as const,
  priority: 50,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-06-15T00:00:00Z',
  completed_at: null,
};

export function renderWithProject(
  ui: ReactNode,
  projectId = 'test-project-id',
  overrides: Partial<typeof mockProject> & { initialEntries?: string[] } = {}
) {
  const { initialEntries, ...projectOverrides } = overrides;
  const project = { ...mockProject, ...projectOverrides };

  return (
    <MemoryRouter initialEntries={initialEntries}>
      <ProjectContext.Provider
        value={{ projectId, project, loading: false, error: null, refresh: () => {} }}
      >
        {ui}
      </ProjectContext.Provider>
    </MemoryRouter>
  );
}

export function renderWithProjectLoading(ui: ReactNode) {
  return (
    <MemoryRouter>
      <ProjectContext.Provider
        value={{
          projectId: 'loading',
          project: null,
          loading: true,
          error: null,
          refresh: () => {},
        }}
      >
        {ui}
      </ProjectContext.Provider>
    </MemoryRouter>
  );
}
