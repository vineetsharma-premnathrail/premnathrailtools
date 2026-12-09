// Main project -> Sub projects (Project Management). Extra response fields and request/response shapes
// that are not yet in types/index.ts (see docs/agent-runs/2026-12-09-pm-main-sub-projects/spec.md section 5).
// When types/index.ts is free, MainFields can be merged into PmProject and this file reduced to the rest.
import type { PmProject } from '@/types'

export interface MainFields {
  /** 'main' = a main project (no work of its own); 'project' (default) = a normal project. */
  project_kind?: 'project' | 'main'
  /** Set on a sub project: the main it belongs to. */
  parent_project_id?: number | null
  parent_project_code?: string | null
  parent_project_name?: string | null
  /** The sub is on hold only because its main was put on hold. */
  held_by_parent?: boolean
  /** All sub projects of a main, whatever the viewer may see. */
  sub_count?: number
  /** CRM customer the project is for, when the server sends it. */
  customer_id?: number | null
}

export type PmProjectX = PmProject & MainFields

export const isMainProject = (p: { project_kind?: string | null } | null | undefined): boolean => p?.project_kind === 'main'

export interface MainRollup {
  progress_percent: number
  start_date?: string | null
  target_handover_date?: string | null
  budget_total?: number | null
  spend_total?: number | null
  status_counts: Record<string, number>
  stage_summary?: string | null
  /** True when the user lacks Overview view: budget_total / spend_total are then null and no money is shown. */
  budget_hidden?: boolean
  // True when the totals cover only the sub projects this user can open.
  budget_partial?: boolean
  open_sub_codes: string[]
}

export interface MainSubsResponse {
  subs: PmProjectX[]
  hidden_sub_count: number
  rollup: MainRollup
}

export interface MainOption {
  id: number
  project_code: string
  name: string
  client_name?: string | null
  customer_id?: number | null
  status: string
}

export interface MainProjectCreate {
  project_code?: string | null
  name: string
  client_name?: string | null
  customer_id?: number | null
  description?: string | null
  project_manager_id?: number | null
  priority: string
  start_date?: string | null
  target_handover_date?: string | null
}
