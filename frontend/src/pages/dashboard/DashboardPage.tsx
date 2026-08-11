import { useNavigate } from 'react-router-dom';
import { useProjects } from '../../hooks/useProjects';
import { ErrorMessage } from '../../components/ErrorMessage';
import { SkeletonCardGrid } from '../../components/Skeleton';
import { SearchBar } from '../../components/SearchBar';
import { ProjectList } from './ProjectList';

export function DashboardPage() {
  const navigate = useNavigate();
  const { projects, total, loading, error, search, setSearch, page, setPage, refresh } =
    useProjects();

  return (
    <div className="dashboard-page">
      <header className="page-header">
        <h2>Projects</h2>
        <div className="page-header-actions">
          <SearchBar value={search} onChange={setSearch} placeholder="Search projects..." />
          <button className="btn btn-primary" onClick={() => navigate('/projects/new')}>
            + New Project
          </button>
        </div>
      </header>

      {loading && <SkeletonCardGrid count={6} />}
      {error && <ErrorMessage message={error} onRetry={refresh} />}

      {!loading && !error && (
        <>
          <p className="project-count">
            {total} project{total !== 1 ? 's' : ''}
          </p>
          <ProjectList projects={projects} />
          {total > 20 && (
            <nav className="pagination" aria-label="Pagination">
              <button
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
                aria-label="Previous page"
              >
                Previous
              </button>
              <span aria-live="polite">Page {page}</span>
              <button
                disabled={page * 20 >= total}
                onClick={() => setPage(page + 1)}
                aria-label="Next page"
              >
                Next
              </button>
            </nav>
          )}
        </>
      )}
    </div>
  );
}
