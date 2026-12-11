import { apiClient } from './api'
import type { PmDeptTask, PmMessage, PmTaskActivity, PmTaskDetail } from '@/types'

// Project Management edit / delete / cancel / reopen calls (2026-12-10). Kept apart from lib/api.ts (shared registry).
// Admin overrides send `override_reason` (at least 10 characters; the server audits it).

/** Extra fields the server now sends that @/types does not list yet. */
export type PmRemarkX = PmTaskActivity['remarks'][number] & { edited_at?: string | null; can_edit?: boolean; can_delete?: boolean }
export type PmSubtaskExtra = { cancel_reason?: string | null; can_cancel?: boolean; can_reopen?: boolean }

const body = (overrideReason?: string) => (overrideReason ? { data: { override_reason: overrideReason } } : {})

export const projectsRecordActionsApi = {
  /** Reopen a Closed / Cancelled project (reason required). */
  reopenProject: async (id: number, reason: string) => { const { data } = await apiClient.post(`/projects/${id}/transition`, { action: 'reopen', reason }); return data },
  /** Delete a project; an admin outside the normal rule sends the override reason. */
  deleteProject: async (id: number, overrideReason?: string) => { const { data } = await apiClient.delete(`/projects/${id}`, body(overrideReason)); return data },
  /** Delete a milestone; an admin may delete one with completed tasks, with a reason. */
  deleteMilestone: async (projectId: number, msId: number, overrideReason?: string) => {
    const { data } = await apiClient.delete(`/projects/${projectId}/project-tasks/${msId}`, body(overrideReason)); return data
  },
  cancelTask: async (sid: number, reason: string): Promise<PmDeptTask> => { const { data } = await apiClient.post(`/pm-ongoing/subtasks/${sid}/cancel`, { reason }); return data },
  reopenTask: async (sid: number, reason?: string): Promise<PmDeptTask> => { const { data } = await apiClient.post(`/pm-ongoing/subtasks/${sid}/reopen`, { reason: reason || null }); return data },
  renameChecklistItem: async (sid: number, title: string): Promise<PmDeptTask> => { const { data } = await apiClient.patch(`/pm-ongoing/subtasks/${sid}`, { title }); return data },
  editRemark: async (rid: number, comment: string, overrideReason?: string): Promise<PmTaskActivity> => {
    const { data } = await apiClient.patch(`/pm-ongoing/remarks/${rid}`, { comment, override_reason: overrideReason || null }); return data
  },
  deleteRemark: async (rid: number, overrideReason?: string): Promise<PmTaskActivity> => { const { data } = await apiClient.delete(`/pm-ongoing/remarks/${rid}`, body(overrideReason)); return data },
  // WBS task page (pm-work)
  editTime: async (logId: number, payload: { work_date?: string; hours?: number; note?: string | null }): Promise<PmTaskDetail> => {
    const { data } = await apiClient.patch(`/pm-work/time/${logId}`, payload); return data
  },
  editComment: async (cid: number, comment: string, overrideReason?: string): Promise<PmTaskDetail> => {
    const { data } = await apiClient.patch(`/pm-work/comments/${cid}`, { comment, override_reason: overrideReason || null }); return data
  },
  deleteComment: async (cid: number, overrideReason?: string): Promise<PmTaskDetail> => { const { data } = await apiClient.delete(`/pm-work/comments/${cid}`, body(overrideReason)); return data },
  editMessage: async (mid: number, text: string, overrideReason?: string): Promise<PmMessage> => {
    const { data } = await apiClient.patch(`/pm-work/messages/${mid}`, { body: text, override_reason: overrideReason || null }); return data
  },
  deleteMessage: async (mid: number, overrideReason?: string) => { const { data } = await apiClient.delete(`/pm-work/messages/${mid}`, body(overrideReason)); return data },
}

/** Same rule as the server (projects/record_actions.own_post_lock): the author, the same day, before someone
 *  else wrote after it. `later` = the posts after this one. */
export function ownPostOpen(authorId: number | null | undefined, createdAt: string | null | undefined, me: number | undefined, later: { user_id?: number | null }[]): boolean {
  if (!me || authorId !== me) return false
  if (later.some((x) => x.user_id !== authorId)) return false
  if (!createdAt) return true
  const d = new Date(createdAt)
  const now = new Date()
  return d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth() && d.getDate() === now.getDate()
}
