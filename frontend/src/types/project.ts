export type ProjectStatus =
  | 'CREATED'
  | 'CONFIGURING'
  | 'ANALYZED'
  | 'ANALYZING'
  | 'REVIEWING'
  | 'COMPLETED'
  | 'ARCHIVED';

export interface Project {
  id: string;
  name: string;
  objective: string | null;
  current_technology: string | null;
  target_technology: string | null;
  current_version: string | null;
  target_version: string | null;
  status: ProjectStatus;
  priority: number | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface ProjectCreate {
  name: string;
  objective?: string;
  current_technology?: string;
  target_technology?: string;
  current_version?: string;
  target_version?: string;
  priority?: number;
}

export interface ProjectUpdate {
  name?: string;
  objective?: string;
  current_technology?: string;
  target_technology?: string;
  current_version?: string;
  target_version?: string;
  priority?: number;
}

export interface PaginationInfo {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface StandardResponse<T> {
  data: T;
  error?: string;
}

export interface ListResponse<T> {
  items: T[];
  total: number;
  pagination?: PaginationInfo;
}
