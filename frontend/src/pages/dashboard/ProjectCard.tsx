import { Link } from 'react-router-dom';
import type { Project } from '../../types/project';
import { priorityValueToLabel } from '../../constants/priority';

interface ProjectCardProps {
  project: Project;
}

const statusLabels: Record<string, string> = {
  CREATED: 'Created',
  CONFIGURING: 'Configuring',
  ANALYZING: 'Analyzing',
  REVIEWING: 'Reviewing',
  COMPLETED: 'Completed',
  ARCHIVED: 'Archived',
};

export function ProjectCard({ project }: ProjectCardProps) {
  return (
    <Link
      to={`/projects/${project.id}`}
      className="project-card"
      aria-label={`View project: ${project.name}`}
    >
      <div className="project-card-header">
        <h3 className="project-name">{project.name}</h3>
        <span className={`status-badge status-${project.status.toLowerCase()}`}>
          {statusLabels[project.status] ?? project.status}
        </span>
      </div>
      {(project.current_technology || project.target_technology) && (
        <div className="project-tech-route" aria-hidden="true">
          {project.current_technology && (
            <span className="project-tech-chip from">
              {project.current_technology}
              {project.current_version ? ` ${project.current_version}` : ''}
            </span>
          )}
          {project.current_technology && project.target_technology && (
            <span className="project-route-arrow">&rarr;</span>
          )}
          {project.target_technology && (
            <span className="project-tech-chip to">
              {project.target_technology}
              {project.target_version ? ` ${project.target_version}` : ''}
            </span>
          )}
        </div>
      )}
      {project.objective && <p className="project-objective">{project.objective}</p>}
      <div className="project-card-meta">
        <span className="project-priority-pill">
          Priority: {priorityValueToLabel(project.priority)}
        </span>
        <span className="project-date">
          Updated: {new Date(project.updated_at).toLocaleDateString()}
        </span>
      </div>
    </Link>
  );
}
