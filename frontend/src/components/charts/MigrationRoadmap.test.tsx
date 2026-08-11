import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { MigrationRoadmap } from './MigrationRoadmap';

describe('MigrationRoadmap', () => {
  const phases = [
    {
      name: 'Foundation',
      description: 'Upgrade core infrastructure',
      technologies: [{ from: 'Tomcat 9', to: 'Tomcat 10' }],
    },
    {
      name: 'Migration',
      description: 'Migrate application stack',
      technologies: [
        { from: 'Java 8', to: 'Java 21' },
        { from: 'Spring Boot 2.3', to: 'Spring Boot 3.x' },
      ],
    },
  ];

  it('renders title when provided', () => {
    render(<MigrationRoadmap phases={phases} title="Roadmap" />);
    expect(screen.getByText('Roadmap')).toBeInTheDocument();
  });

  it('renders without title', () => {
    render(<MigrationRoadmap phases={phases} />);
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
  });

  it('renders phase names', () => {
    render(<MigrationRoadmap phases={phases} />);
    expect(screen.getByText('Foundation')).toBeInTheDocument();
    expect(screen.getByText('Migration')).toBeInTheDocument();
  });

  it('renders phase descriptions', () => {
    render(<MigrationRoadmap phases={phases} />);
    expect(screen.getByText('Upgrade core infrastructure')).toBeInTheDocument();
    expect(screen.getByText('Migrate application stack')).toBeInTheDocument();
  });

  it('renders technology mappings', () => {
    render(<MigrationRoadmap phases={phases} />);
    expect(screen.getByText('Tomcat 9')).toBeInTheDocument();
    expect(screen.getByText('Tomcat 10')).toBeInTheDocument();
    expect(screen.getByText('Spring Boot 2.3')).toBeInTheDocument();
    expect(screen.getByText('Spring Boot 3.x')).toBeInTheDocument();
  });

  it('renders phase numbers', () => {
    render(<MigrationRoadmap phases={phases} />);
    expect(screen.getByText('Phase 1')).toBeInTheDocument();
    expect(screen.getByText('Phase 2')).toBeInTheDocument();
  });

  it('handles empty phases', () => {
    render(<MigrationRoadmap phases={[]} />);
    expect(screen.getByRole('figure')).toBeInTheDocument();
  });

  it('handles phases with no technology mappings', () => {
    const emptyTech = [{ name: 'Planning', description: 'Initial planning', technologies: [] }];
    render(<MigrationRoadmap phases={emptyTech} />);
    expect(screen.getByText('Planning')).toBeInTheDocument();
  });
});
