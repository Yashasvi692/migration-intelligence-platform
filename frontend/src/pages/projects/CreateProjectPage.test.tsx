import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect } from 'vitest';
import CreateProjectPage from './CreateProjectPage';

describe('CreateProjectPage', () => {
  it('renders the form heading', () => {
    render(
      <MemoryRouter>
        <CreateProjectPage />
      </MemoryRouter>
    );
    expect(screen.getByRole('heading', { name: 'Create Project' })).toBeInTheDocument();
  });

  it('renders all form fields', () => {
    render(
      <MemoryRouter>
        <CreateProjectPage />
      </MemoryRouter>
    );
    expect(screen.getByLabelText('Project Name *')).toBeInTheDocument();
    expect(screen.getByLabelText('Objective')).toBeInTheDocument();
    expect(screen.getByLabelText('Current Technology')).toBeInTheDocument();
    expect(screen.getByLabelText('Target Technology')).toBeInTheDocument();
    expect(screen.getByLabelText('Priority')).toBeInTheDocument();
  });

  it('renders submit and cancel buttons', () => {
    render(
      <MemoryRouter>
        <CreateProjectPage />
      </MemoryRouter>
    );
    expect(screen.getByRole('button', { name: 'Create Project' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Cancel' })).toBeInTheDocument();
  });
});
