// Types for HR › Org Chart. They mirror backend/app/modules/hr/schemas/org_chart.py
// (router /hr/org-chart). Kept module-local (no edits to types/index.ts).
// Signed record links arrive as `<key>_ref` beside each id.

export type OrgNodeKind = 'person' | 'vacant'

/** HR-only block; the API sends it only to holders of HR › Org Chart › Edit. */
export interface OrgNodeHr {
  employment_status?: string | null
  worker_type?: string | null
  grade?: string | null
  date_of_joining?: string | null
  pending_change_no?: string | null
  structure_mismatch?: boolean
  over_headcount?: boolean
  manager_left?: boolean
  /** The manager on record has no HR employee record, so the card hangs under the nearest manager who has one. */
  manager_not_in_hr?: boolean
}

export interface OrgNode {
  /** "u5" person with a login (user id), "p12" person without a login (HR record id), "v7" vacant seat (position id). */
  key: string
  kind: OrgNodeKind
  user_id?: number | null
  user_id_ref?: string
  profile_id?: number | null
  profile_id_ref?: string
  name: string
  employee_code?: string | null
  designation?: string | null
  department_id?: number | null
  department?: string | null
  branch_id?: number | null
  branch?: string | null
  photo_url?: string | null
  work_email?: string | null
  has_login?: boolean
  /** A Director (Organization › Company Info › Directors): always on the top row. */
  is_director?: boolean
  /** Not sent by the API today; used only to hide contract labour if present. */
  worker_type?: string | null
  position_id?: number | null
  position_id_ref?: string
  position_code?: string | null
  position_title?: string | null
  manager_key?: string | null
  direct_count?: number
  total_count?: number
  vacant_seats?: number | null
  vacant_since?: string | null
  hr?: OrgNodeHr | null
}

export interface OrgEdge {
  source: string
  target: string
  kind?: 'reports' | 'vacancy'
}

export interface OrgDept {
  id: number
  name: string
  code?: string | null
  branch_id?: number | null
  branch?: string | null
  /** Node keys of the department heads who are on the chart. */
  head_keys?: string[]
  member_count?: number
  vacant_seats?: number
}

export interface OrgCan {
  manage_positions: boolean
  create_positions?: boolean
  delete_positions?: boolean
  propose: boolean
  approve: boolean
  export: boolean
  view_log: boolean
  view_snapshots: boolean
  create_snapshot: boolean
  view_hr_extras: boolean
}

export interface OrgCounts {
  employees: number
  workers?: number
  departments: number
  levels: number
  positions?: number
  vacant?: number
  contract_labour?: number
  no_reporting_line?: number
}

export interface OrgGraph {
  generated_at: string
  as_of_date: string
  org: { name?: string | null; fy_label?: string | null }
  counts: OrgCounts
  nodes: OrgNode[]
  edges?: OrgEdge[]
  departments: OrgDept[]
  can: OrgCan
  /** Only for viewers who may propose: false = the "Reporting change" approval workflow is switched off. */
  reporting_change_enabled?: boolean | null
  data_check?: { loops: string[][]; manager_left: string[]; manager_not_in_hr?: string[] } | null
}

export interface OrgFilters {
  department: string
  branch: string
  vacantOnly: boolean
  noLine: boolean
}

export const EMPTY_FILTERS: OrgFilters = { department: '', branch: '', vacantOnly: false, noLine: false }
