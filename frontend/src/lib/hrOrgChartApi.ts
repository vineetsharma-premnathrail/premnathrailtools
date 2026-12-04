// HR › Org Chart endpoints (backend router /hr/org-chart). Kept beside api.ts
// (same apiClient) so parallel work on the big shared client doesn't collide.
import { apiClient } from './api'
import type { OrgGraph } from '@/components/hr/orgchart/types'

export type * from '@/components/hr/orgchart/types'

const BASE = '/hr/org-chart'

export const orgChartApi = {
  // ---- Chart -------------------------------------------------------------
  graph: async (opts: { includeWorkers?: boolean } = {}): Promise<OrgGraph> => {
    const { data } = await apiClient.get(`${BASE}/graph`, {
      // includeWorkers here = contract labour (server: include_contract); people without a login are always included.
      params: { include_workers: true, include_contract: opts.includeWorkers ?? false },
    })
    return data
  },
  logExport: async (payload: { format: 'png' | 'pdf'; view: string; node_count: number }): Promise<void> => {
    await apiClient.post(`${BASE}/export-log`, payload)
  },
}
