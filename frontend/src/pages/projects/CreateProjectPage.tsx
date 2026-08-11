import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { projectService } from '../../services/projectService';
import { priorityLabelToValue } from '../../constants/priority';
import type { PriorityLabel } from '../../constants/priority';
import type { ProjectCreate } from '../../types/project';

function extractApiError(e: unknown): string {
  if (e && typeof e === 'object' && 'data' in e) {
    const data = (e as { data: unknown }).data;
    if (data && typeof data === 'object' && 'detail' in data) {
      const detail = (data as { detail: unknown }).detail;
      if (Array.isArray(detail)) {
        return detail
          .map((d: { loc?: unknown[]; msg?: string; type?: string }) => {
            const field = d.loc ? d.loc.slice(1).join('.') : 'body';
            return `${field}: ${d.msg ?? 'validation error'}`;
          })
          .join('\n');
      }
      if (typeof detail === 'string') return detail;
    }
  }
  return e instanceof Error ? e.message : 'Failed to create project.';
}

const PRIORITY_LABELS: { value: PriorityLabel; display: string }[] = [
  { value: 'LOW', display: 'Low' },
  { value: 'MEDIUM', display: 'Medium' },
  { value: 'HIGH', display: 'High' },
  { value: 'CRITICAL', display: 'Critical' },
];

export default function CreateProjectPage() {
  const navigate = useNavigate();
  const [name, setName] = useState('');
  const [objective, setObjective] = useState('');
  const [currentTechnology, setCurrentTechnology] = useState('');
  const [targetTechnology, setTargetTechnology] = useState('');
  const [currentVersion, setCurrentVersion] = useState('');
  const [targetVersion, setTargetVersion] = useState('');
  const [priorityLabel, setPriorityLabel] = useState<PriorityLabel>('MEDIUM');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError('Project name is required.');
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const data: ProjectCreate = {
        name: name.trim(),
        objective: objective.trim() || undefined,
        current_technology: currentTechnology.trim() || undefined,
        target_technology: targetTechnology.trim() || undefined,
        current_version: currentVersion.trim() || undefined,
        target_version: targetVersion.trim() || undefined,
        priority: priorityLabelToValue(priorityLabel),
      };
      await projectService.create(data);
      navigate('/projects');
    } catch (e: unknown) {
      setError(extractApiError(e));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="create-project-page">
      <header className="page-header">
        <h2>Create Project</h2>
      </header>
      <form className="create-project-form" onSubmit={handleSubmit}>
        {error && (
          <div className="form-error" role="alert" style={{ whiteSpace: 'pre-line' }}>
            {error}
          </div>
        )}
        <div className="form-group">
          <label htmlFor="name">Project Name *</label>
          <input
            id="name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
        </div>
        <div className="form-group">
          <label htmlFor="objective">Objective</label>
          <textarea
            id="objective"
            value={objective}
            onChange={(e) => setObjective(e.target.value)}
            rows={3}
          />
        </div>
        <div className="form-row">
          <div className="form-group">
            <label htmlFor="current-tech">Current Technology</label>
            <input
              id="current-tech"
              type="text"
              value={currentTechnology}
              onChange={(e) => setCurrentTechnology(e.target.value)}
              placeholder="e.g. Java 8"
            />
          </div>
          <div className="form-group">
            <label htmlFor="target-tech">Target Technology</label>
            <input
              id="target-tech"
              type="text"
              value={targetTechnology}
              onChange={(e) => setTargetTechnology(e.target.value)}
              placeholder="e.g. Java 17"
            />
          </div>
        </div>
        <div className="form-row">
          <div className="form-group">
            <label htmlFor="current-version">Current Version</label>
            <input
              id="current-version"
              type="text"
              value={currentVersion}
              onChange={(e) => setCurrentVersion(e.target.value)}
            />
          </div>
          <div className="form-group">
            <label htmlFor="target-version">Target Version</label>
            <input
              id="target-version"
              type="text"
              value={targetVersion}
              onChange={(e) => setTargetVersion(e.target.value)}
            />
          </div>
        </div>
        <div className="form-group">
          <label htmlFor="priority">Priority</label>
          <select
            id="priority"
            value={priorityLabel}
            onChange={(e) => setPriorityLabel(e.target.value as PriorityLabel)}
          >
            {PRIORITY_LABELS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.display}
              </option>
            ))}
          </select>
        </div>
        <div className="form-actions">
          <button type="button" className="btn btn-secondary" onClick={() => navigate('/projects')}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? 'Creating...' : 'Create Project'}
          </button>
        </div>
      </form>
    </div>
  );
}
