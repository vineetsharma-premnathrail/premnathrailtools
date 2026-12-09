// API calls for Main project -> Sub projects. Kept here (not in lib/api.ts) while lib/api.ts is edited by other sessions.
import { apiClient } from '@/lib/api'
import type { MainOption, MainProjectCreate, MainSubsResponse, PmProjectX } from './types'

export type AttachableProject = { id: number; project_code: string; name: string; client_name: string | null; status: string }

export const mainApi = {
  /** Create a main project (management only). A blank code gets the next MP-<year>-NN number. */
  create: async (payload: MainProjectCreate): Promise<PmProjectX> => { const { data } = await apiClient.post('/projects/main', payload); return data },
  /** Mains in Planning / Active that the user may attach a sub project to. */
  options: async (search = ''): Promise<MainOption[]> => { const { data } = await apiClient.get('/projects/main-options', { params: search ? { search } : {} }); return Array.isArray(data) ? data : [] },
  /** Sub projects of a main (only those the user may see) plus the roll-up. */
  subs: async (id: number): Promise<MainSubsResponse> => { const { data } = await apiClient.get(`/projects/${id}/subs`); return data },
  attach: async (id: number, parentProjectId: number): Promise<PmProjectX> => { const { data } = await apiClient.post(`/projects/${id}/attach`, { parent_project_id: parentProjectId }); return data },
  detach: async (id: number, reason: string): Promise<PmProjectX> => { const { data } = await apiClient.post(`/projects/${id}/detach`, { reason }); return data },
  /** Normal projects (Open / Active, not under a main) the user may attach — a light list for the picker. */
  attachable: async (search = ''): Promise<AttachableProject[]> => { const { data } = await apiClient.get('/projects/attachable', { params: search ? { search } : {} }); return Array.isArray(data) ? data : [] },
}
