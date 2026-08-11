import { useCallback, useEffect, useRef, useState } from 'react';
import { fetchProjectContext, type ProjectContextData } from '../services/contextAssembly';
import { useProject } from '../context/ProjectContext';

export interface ProjectContextResult {
  context: ProjectContextData;
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

const empty: ProjectContextData = {
  project: null,
  intelligence: null,
  findings: [],
  recommendations: [],
  risks: [],
  alternatives: [],
  evidenceItems: [],
  knowledgeItems: [],
};

export function useProjectContext(): ProjectContextResult {
  const { projectId } = useProject();
  const [context, setContext] = useState<ProjectContextData>(empty);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const mountedRef = useRef(true);

  const fetch = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchProjectContext(projectId);
      if (mountedRef.current) {
        setContext(data);
      }
    } catch (e: unknown) {
      if (mountedRef.current) {
        setError(e instanceof Error ? e.message : 'Failed to load project context');
      }
    } finally {
      if (mountedRef.current) {
        setLoading(false);
      }
    }
  }, [projectId]);

  useEffect(() => {
    mountedRef.current = true;
    fetch();
    return () => {
      mountedRef.current = false;
    };
  }, [fetch]);

  return { context, loading, error, refresh: fetch };
}
