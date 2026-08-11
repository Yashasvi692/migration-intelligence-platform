import { ProjectCard } from './ProjectCard';
import type { Project } from '../../types/project';

interface ProjectListProps {
  projects: Project[];
}

export function ProjectList({ projects }: ProjectListProps) {
  if (projects.length === 0) {
    return <p className="empty-state">No projects found.</p>;
  }
  return (
    <ul className="project-list">
      {projects.map((p) => (
        <li key={p.id}>
          <ProjectCard project={p} />
        </li>
      ))}
    </ul>
  );
}
