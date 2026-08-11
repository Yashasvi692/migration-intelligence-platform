import { useCallback, useEffect, useState } from 'react';
import type { ListResponse, Project } from '../types/project';
import { projectService } from '../services/projectService';

interface UseProjectsResult {
  projects: Project[];
  total: number;
  loading: boolean;
  error: string | null;
  search: string;
  setSearch: (s: string) => void;
  page: number;
  setPage: (p: number) => void;
  refresh: () => void;
}

export function useProjects(pageSize = 20): UseProjectsResult {
  const [projects, setProjects] = useState<Project[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);

  const fetch = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result: ListResponse<Project> = await projectService.list(
        page,
        pageSize,
        search || undefined
      );
      setProjects(result.items);
      setTotal(result.total);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load projects');
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, search]);

  useEffect(() => {
    fetch();
  }, [fetch]);

  return { projects, total, loading, error, search, setSearch, page, setPage, refresh: fetch };
}
