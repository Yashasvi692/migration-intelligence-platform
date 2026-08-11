import { NavLink, Outlet, useParams, useNavigate } from 'react-router-dom';
import { ProjectProvider, useProject } from '../context/ProjectContext';
import { SkeletonPage } from '../components/Skeleton';
import { ErrorMessage } from '../components/ErrorMessage';
import { statusLabels } from '../constants/status';

const tabs = [
  { to: '', label: 'Overview', end: true },
  { to: 'knowledge', label: 'Knowledge' },
  { to: 'intelligence', label: 'Intelligence' },
  { to: 'evidence', label: 'Evidence' },
  { to: 'ai', label: 'AI Assistant' },
  { to: 'reports', label: 'Reports' },
];

function ProjectWorkspaceInner() {
  const { project, loading, error, refresh } = useProject();
  const navigate = useNavigate();

  if (loading) return <SkeletonPage />;
  if (error) return <ErrorMessage message={error} onRetry={refresh} />;
  if (!project) return <ErrorMessage message="Project not found." />;

  return (
    <div className="project-workspace">
      <header className="workspace-header">
        <div className="workspace-header-left">
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => navigate('/projects')}
            aria-label="Back to projects"
          >
            &larr; Back
          </button>
          <div>
            <h2>{project.name}</h2>
            <span className={`status-badge status-${project.status.toLowerCase()}`}>
              {statusLabels[project.status] ?? project.status}
            </span>
          </div>
        </div>
      </header>

      <nav className="workspace-tabs" aria-label="Project sections">
        {tabs.map((tab) => (
          <NavLink
            key={tab.to}
            to={tab.to}
            end={tab.end}
            className={({ isActive }) => (isActive ? 'workspace-tab active' : 'workspace-tab')}
          >
            {tab.label}
          </NavLink>
        ))}
      </nav>

      <section className="workspace-content">
        <Outlet />
      </section>
    </div>
  );
}

export default function ProjectWorkspace() {
  const { id } = useParams<{ id: string }>();
  if (!id) return <ErrorMessage message="Project ID is required." />;
  return (
    <ProjectProvider projectId={id}>
      <ProjectWorkspaceInner />
    </ProjectProvider>
  );
}
