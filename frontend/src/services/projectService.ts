import { apiClient } from './apiClient';
import type {
  ListResponse,
  Project,
  ProjectCreate,
  ProjectUpdate,
  StandardResponse,
} from '../types/project';

export const projectService = {
  async list(page = 1, pageSize = 20, search?: string): Promise<ListResponse<Project>> {
    const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
    if (search) params.set('search', search);
    const res = await apiClient.get<StandardResponse<ListResponse<Project>>>(
      `/v1/projects?${params.toString()}`
    );
    return res.data;
  },

  async getById(id: string): Promise<Project> {
    const res = await apiClient.get<StandardResponse<Project>>(`/v1/projects/${id}`);
    return res.data;
  },

  async create(data: ProjectCreate): Promise<Project> {
    const res = await apiClient.post<StandardResponse<Project>>('/v1/projects', data);
    return res.data;
  },

  async update(id: string, data: ProjectUpdate): Promise<Project> {
    const res = await apiClient.patch<StandardResponse<Project>>(`/v1/projects/${id}`, data);
    return res.data;
  },

  async delete(id: string): Promise<void> {
    await apiClient.delete(`/v1/projects/${id}`);
  },
};
