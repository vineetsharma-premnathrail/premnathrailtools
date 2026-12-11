'use client'

import Select from '@/components/shared/Select'
import { Fragment, useEffect, useRef, useState } from 'react'
import { CaretDown, CaretRight } from '@phosphor-icons/react'
import { createPortal } from 'react-dom'
import { useRequireOrgTab } from '@/app/dashboard/organization/_lib/useRequireOrgTab'
import { organizationApi, usersApi } from '@/lib/api'
import { Branch, Department, DepartmentMember, DirectoryUser } from '@/types'
import { TEXT, GLASS, SHADOWS, BRAND } from '@/lib/theme'
import OrganizationNav from '@/components/organization/OrganizationNav'
import MessageDialog from '@/components/erp/MessageDialog'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { extractErrorMessages } from '@/lib/validation'
import { useCan } from '@/lib/permissions'
import { RecordLink, useBranchPath, useUserPath } from '@/components/crm/RecordLink'
import { FormSheet, SheetSection, SheetIcon, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { placePopover } from '@/lib/popover'
import { pillStyle, primaryBtnStyle, RowCount } from '@/components/shared/ui'

export default function OrganizationDepartmentPage() {
  const { isAuthorized, isLoading } = useRequireOrgTab('department')
  const { can } = useCan()
  const userPath = useUserPath()
  const branchPath = useBranchPath()
  const canCreate = can('organization', 'department', 'create')
  const canEdit = can('organization', 'department', 'edit')
  const canDelete = can('organization', 'department', 'delete')
  const [departments, setDepartments] = useState<Department[]>([])
  const [branches, setBranches] = useState<Branch[]>([])
  const [directory, setDirectory] = useState<DirectoryUser[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [expandedId, setExpandedId] = useState<number | null>(null)
  const [members, setMembers] = useState<Record<number, DepartmentMember[]>>({})
  const [membersLoading, setMembersLoading] = useState<number | null>(null)

  const [branchFilter, setBranchFilter] = useState('')

  // Add Department modal
  const [showAddModal, setShowAddModal] = useState(false)
  const [newName, setNewName] = useState('')
  const [newBranchId, setNewBranchId] = useState('')
  const [headIds, setHeadIds] = useState<number[]>([])
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [branchDropdownOpen, setBranchDropdownOpen] = useState(false)
  const [branchDropdownCoords, setBranchDropdownCoords] = useState({ top: 0, left: 0 })
  const branchHeaderRef = useRef<HTMLSpanElement>(null)
  const branchDropdownRef = useRef<HTMLDivElement>(null)

  // Portaled to <body> with position:fixed, like SearchableSelect/DateField —
  // this header lives inside a table wrapper with overflow:'auto' + a
  // backdrop-filter glass card, which clips/breaks stacking for a normal
  // position:absolute dropdown.
  const openBranchDropdown = () => {
    const rect = branchHeaderRef.current?.getBoundingClientRect()
    if (rect) setBranchDropdownCoords(placePopover(rect, { width: 200, height: 260 }))
    setBranchDropdownOpen((v) => !v)
  }

  useEffect(() => {
    if (!branchDropdownOpen) return
    const handleClickOutside = (e: MouseEvent) => {
      const target = e.target as Node
      if (branchHeaderRef.current?.contains(target)) return
      if (branchDropdownRef.current?.contains(target)) return
      setBranchDropdownOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [branchDropdownOpen])

  const visibleDepartments = branchFilter
    ? departments.filter((d) => String(d.branch_id) === branchFilter)
    : departments

  const load = async () => {
    setLoading(true)
    try {
      const [d, b] = await Promise.all([organizationApi.listDepartments(), organizationApi.listBranches()])
      setDepartments(d)
      setBranches(b)
    } catch (err) {
      setError(extractErrorMessages(err, 'Failed to load departments.').join(' '))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isAuthorized) load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthorized])

  useEffect(() => {
    if (isAuthorized) usersApi.directory().then(setDirectory).catch(() => setDirectory([]))
  }, [isAuthorized])

  const openAddModal = () => {
    setNewName('')
    setNewBranchId('')
    setHeadIds([])
    setFormError('')
    setShowAddModal(true)
  }

  // Heads of an existing department, edited from its row (2026-11-19: anyone may be made head,
  // from any unit). Order = primary, secondary, then the rest.
  const headIdsOf = (d: Department) => [d.head_user_id, d.secondary_head_user_id, ...(d.additional_head_user_ids || [])].filter((i): i is number => !!i)
  const [headsFor, setHeadsFor] = useState<Department | null>(null)
  const [editHeadIds, setEditHeadIds] = useState<number[]>([])
  const [headsSaving, setHeadsSaving] = useState(false)
  const [headsError, setHeadsError] = useState('')
  const openHeads = (d: Department) => { setHeadsFor(d); setEditHeadIds(headIdsOf(d)); setHeadsError('') }

  const saveHeads = async (d: Department, ids: number[]): Promise<string | null> => {
    try {
      await organizationApi.updateDepartment(d.id, {
        head_user_id: ids[0] ?? null, secondary_head_user_id: ids[1] ?? null, additional_head_user_ids: ids.slice(2),
      })
      await Promise.all([load(), refreshMembers(d.id)])
      return null
    } catch (err) {
      return extractErrorMessages(err, `Could not change the heads of ${d.name}. Reload the page and try again; if it keeps failing, check the people picked are still active users.`).join(' ')
    }
  }
  const handleSaveHeads = async () => {
    if (!headsFor) return
    setHeadsSaving(true)
    setHeadsError('')
    const err = await saveHeads(headsFor, editHeadIds)
    setHeadsSaving(false)
    if (err) setHeadsError(err)
    else setHeadsFor(null)
  }
  // Quick "Make head" / "Remove as head" on a member's line.
  const [rowHeadBusy, setRowHeadBusy] = useState<number | null>(null)
  const toggleMemberHead = async (d: Department, m: DepartmentMember) => {
    const current = headIdsOf(d)
    const next = m.is_head ? current.filter((id) => id !== m.id) : [...current, m.id]
    setRowHeadBusy(m.id)
    const err = await saveHeads(d, next)
    setRowHeadBusy(null)
    if (err) setError(err)
  }

  const handleCreate = async () => {
    if (!newName.trim()) {
      setFormError('Department name is required')
      return
    }
    setSaving(true)
    setFormError('')
    try {
      await organizationApi.createDepartment({
        name: newName.trim(),
        branch_id: newBranchId ? Number(newBranchId) : undefined,
        head_user_id: headIds[0] ?? undefined,
        secondary_head_user_id: headIds[1] ?? undefined,
        additional_head_user_ids: headIds.length > 2 ? headIds.slice(2) : undefined,
      })
      setShowAddModal(false)
      load()
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setFormError(detail || 'Failed to create department.')
    } finally {
      setSaving(false)
    }
  }

  const [addMemberSearch, setAddMemberSearch] = useState('')
  const [addMemberSaving, setAddMemberSaving] = useState(false)
  const [memberDept, setMemberDept] = useState<Department | null>(null)
  const [memberError, setMemberError] = useState('')
  const [memberNotice, setMemberNotice] = useState('')

  const openAddMember = (d: Department) => {
    setAddMemberSearch('')
    setMemberError('')
    setMemberNotice('')
    setMemberDept(d)
  }

  const refreshMembers = async (deptId: number) => {
    try {
      const data = await organizationApi.getDepartmentMembers(deptId)
      setMembers((prev) => ({ ...prev, [deptId]: data }))
    } catch {
      // leave existing list as-is on refresh failure
    }
  }

  const handleAddMember = async (deptId: number, userId: number) => {
    setAddMemberSaving(true)
    setMemberError('')
    setMemberNotice('')
    try {
      const added = await organizationApi.addDepartmentMember(deptId, userId)
      setAddMemberSearch('')
      setMemberNotice(`${added?.name || directory.find((u) => u.id === userId)?.name || 'The person'} is now a member of this department (saved).`)
      await refreshMembers(deptId)
    } catch (err) {
      setMemberError(extractErrorMessages(err, 'Could not add this person to the department. Reload the page and try again; if it keeps failing, check they are still an active user.').join(' '))
    } finally {
      setAddMemberSaving(false)
    }
  }

  // Remove a member: asks first, and shows the server's real reason when it is refused.
  const [removeFor, setRemoveFor] = useState<{ dept: Department; member: DepartmentMember } | null>(null)
  const [removing, setRemoving] = useState(false)
  const [actionError, setActionError] = useState('')
  const handleRemoveMember = async () => {
    if (!removeFor) return
    const { dept, member } = removeFor
    setRemoving(true)
    try {
      await organizationApi.removeDepartmentMember(dept.id, member.id)
      await refreshMembers(dept.id)
      setRemoveFor(null)
    } catch (err) {
      setRemoveFor(null)
      setActionError(extractErrorMessages(err, `Could not remove ${member.name} from ${dept.name}. Reload the page and try again; they may already have been moved to another department.`).join(' '))
    } finally {
      setRemoving(false)
    }
  }

  // Edit a department: rename it or move it to another branch (heads have their own popup).
  const [editFor, setEditFor] = useState<Department | null>(null)
  const [editName, setEditName] = useState('')
  const [editBranchId, setEditBranchId] = useState('')
  const [editSaving, setEditSaving] = useState(false)
  const [editError, setEditError] = useState('')
  const openEdit = (d: Department) => {
    setEditFor(d)
    setEditName(d.name)
    setEditBranchId(d.branch_id ? String(d.branch_id) : '')
    setEditError('')
  }
  const editUnchanged = !!editFor && editName.trim() === editFor.name && editBranchId === (editFor.branch_id ? String(editFor.branch_id) : '')
  const handleSaveEdit = async () => {
    if (!editFor) return
    if (!editName.trim()) {
      setEditError('Department name is required.')
      return
    }
    setEditSaving(true)
    setEditError('')
    try {
      const payload: Record<string, unknown> = {}
      if (editName.trim() !== editFor.name) payload.name = editName.trim()
      if (editBranchId !== (editFor.branch_id ? String(editFor.branch_id) : '')) payload.branch_id = editBranchId ? Number(editBranchId) : null
      await organizationApi.updateDepartment(editFor.id, payload)
      await Promise.all([load(), refreshMembers(editFor.id)])
      setEditFor(null)
    } catch (err) {
      setEditError(extractErrorMessages(err, `Could not save department '${editFor.name}'. Reload the page and try again.`).join(' '))
    } finally {
      setEditSaving(false)
    }
  }

  // Delete a department: the server refuses while it still has members, heads or records using it,
  // and says which — shown as is.
  const [deleteFor, setDeleteFor] = useState<Department | null>(null)
  const handleDelete = async () => {
    if (!deleteFor) return
    const d = deleteFor
    setDeleteFor(null)
    try {
      await organizationApi.deleteDepartment(d.id)
      if (expandedId === d.id) setExpandedId(null)
      await load()
    } catch (err) {
      setActionError(extractErrorMessages(err, `Could not delete department '${d.name}'. Reload the page and try again.`).join(' '))
    }
  }

  // "Reports to" popup — sets User.reporting_manager_id: the reporting
  // hierarchy approvals ("Requester's reporting manager") and task pickers follow.
  const [managerFor, setManagerFor] = useState<{ dept: Department; member: DepartmentMember } | null>(null)
  const [managerPick, setManagerPick] = useState<number | null>(null)
  const [managerSearch, setManagerSearch] = useState('')
  const [managerSaving, setManagerSaving] = useState(false)
  const [managerError, setManagerError] = useState('')

  const openManager = (dept: Department, member: DepartmentMember) => {
    setManagerFor({ dept, member })
    setManagerPick(member.reporting_manager_id ?? null)
    setManagerSearch('')
    setManagerError('')
  }

  const handleSaveManager = async () => {
    if (!managerFor) return
    setManagerSaving(true)
    setManagerError('')
    try {
      await organizationApi.setDepartmentMemberManager(managerFor.dept.id, managerFor.member.id, managerPick)
      await refreshMembers(managerFor.dept.id)
      setManagerFor(null)
    } catch (err) {
      setManagerError(extractErrorMessages(err, 'Could not save who this person reports to. Reload the page and try again; if it keeps failing, check both people are still active users.').join(' '))
    } finally {
      setManagerSaving(false)
    }
  }

  const toggleExpand = async (d: Department) => {
    if (expandedId === d.id) {
      setExpandedId(null)
      return
    }
    setExpandedId(d.id)
    setAddMemberSearch('')
    if (!members[d.id]) {
      setMembersLoading(d.id)
      try {
        const data = await organizationApi.getDepartmentMembers(d.id)
        setMembers((prev) => ({ ...prev, [d.id]: data }))
      } catch {
        setMembers((prev) => ({ ...prev, [d.id]: [] }))
      } finally {
        setMembersLoading(null)
      }
    }
  }

  if (isLoading || !isAuthorized) return null

  return (
    <div>
      <OrganizationNav />

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 8 }}>
        <div>
          <p style={{ fontSize: 11.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 4px' }}>
            Organization
          </p>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 8px' }}>Department</h1>
        </div>
        {canCreate && <button
          data-tour="org-dept-add-btn"
          onClick={openAddModal}
          style={primaryBtnStyle}
        >
          <span style={{ fontSize: 17, lineHeight: 1 }}>+</span> Add Department
        </button>}
      </div>
      <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 20px' }}>
        Auto-populated from Azure AD on sign-in and admin Azure sync — see Organization &gt; Role &amp; Permissions &gt; Sync Azure Users. You can also add departments manually below.
      </p>

      <MessageDialog
        open={!!error}
        variant="error"
        title="Failed to Load Departments"
        message={error}
        onClose={() => setError('')}
        actionLabel="Reload"
        onAction={() => window.location.reload()}
      />
      <MessageDialog open={!!actionError} variant="error" title="Not saved" message={actionError} onClose={() => setActionError('')} />
      <ConfirmDialog
        open={!!removeFor}
        title="Remove from department"
        message={removeFor ? `Remove ${removeFor.member.name} from department '${removeFor.dept.name}'? They will have no department until they are added to another one, and 'Department head' approvals for their documents stop going to this department's head.` : ''}
        confirmLabel={removing ? 'Removing…' : 'Remove'}
        onConfirm={handleRemoveMember}
        onCancel={() => !removing && setRemoveFor(null)}
      />
      <ConfirmDialog
        open={!!deleteFor}
        title="Delete department"
        message={deleteFor ? `Delete department '${deleteFor.name}'${deleteFor.branch_name ? ` (${deleteFor.branch_name})` : ''}? This cannot be undone. It is refused while the department still has members or heads, or records use it.` : ''}
        confirmLabel="Delete department"
        onConfirm={handleDelete}
        onCancel={() => setDeleteFor(null)}
      />
      {editFor && (
        <FormSheet width={580} icon="building" title="Edit Department" subtitle={editFor.name}
          onClose={() => setEditFor(null)} busy={editSaving}
          footer={<>
            <button type="button" onClick={() => setEditFor(null)} disabled={editSaving} style={sheetBtn('secondary', SHEET.INK, editSaving)}>Cancel</button>
            <button type="button" onClick={handleSaveEdit} disabled={editSaving || editUnchanged} style={sheetBtn('primary', SHEET.BLUE, editSaving || editUnchanged)}>
              <SheetIcon name="check" size={16} />{editSaving ? 'Saving…' : 'Save'}
            </button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {editError && (
              <div role="alert" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                {editError}
              </div>
            )}
            <SheetSection icon="building" title="Department">
              <div style={{ marginBottom: 14 }}>
                <label style={sheetLabel}>Name <Req /></label>
                <input style={sheetInput} value={editName} onChange={(e) => setEditName(e.target.value)} disabled={editSaving} autoFocus />
                <p style={sheetHint}>Renaming also renames the department on every member&apos;s record.</p>
              </div>
              <div>
                <label style={sheetLabel}>Branch <Optional /></label>
                <Select style={sheetInput} value={editBranchId} onChange={(e) => setEditBranchId(e.target.value)} disabled={editSaving}>
                  <option value="">— All branches —</option>
                  {branches.map((b) => (
                    <option key={b.id} value={b.id}>{b.name}</option>
                  ))}
                </Select>
                <p style={sheetHint}>Leave empty for a department that spans all branches. Heads are changed with the Heads button.</p>
              </div>
            </SheetSection>
          </div>
        </FormSheet>
      )}

      {showAddModal && (
        <FormSheet width={580} icon="building" title="Add Department" subtitle="Create a department Azure AD sync didn't already populate"
          onClose={() => setShowAddModal(false)} busy={saving}
          footer={<>
            <button type="button" data-tour="org-dept-cancel" onClick={() => setShowAddModal(false)} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
            <button type="button" data-tour="org-dept-save" onClick={handleCreate} disabled={saving} style={sheetBtn('primary', SHEET.BLUE, saving)}>
              <SheetIcon name="check" size={16} />{saving ? 'Saving…' : 'Save Department'}
            </button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {formError && (
              <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                {formError}
              </div>
            )}
            <SheetSection icon="building" title="Department">
              <div style={{ marginBottom: 14 }}>
                <label style={sheetLabel}>Name <Req /></label>
                <input data-tour="org-dept-name" style={sheetInput} value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="Accounts" autoFocus />
              </div>
              <div>
                <label style={sheetLabel}>Branch <Optional /></label>
                <Select data-tour="org-dept-branch" style={sheetInput} value={newBranchId} onChange={(e) => {
                  setNewBranchId(e.target.value)
                }}>
                  <option value="">— Select —</option>
                  {branches.map((b) => (
                    <option key={b.id} value={b.id}>{b.name}</option>
                  ))}
                </Select>
                <p style={sheetHint}>Leave empty for a department that spans all branches.</p>
              </div>
            </SheetSection>

            <SheetSection icon="users" title="Head of Department">
              <div data-tour="org-dept-heads">
                <label style={sheetLabel}>Heads (one or more) <Optional /></label>
                <HeadPicker ids={headIds} onChange={setHeadIds} directory={directory} branches={branches} disabled={saving} />
                <p style={sheetHint}>The first person picked is the primary head, the second the secondary head. Anyone can be picked, from any branch.</p>
              </div>
            </SheetSection>
          </div>
        </FormSheet>
      )}

      {memberDept && (() => {
        const list = members[memberDept.id] || []
        const q = addMemberSearch.trim().toLowerCase()
        const matches = q
          ? directory
              .filter((u) => !list.some((m) => m.id === u.id))
              .filter((u) => u.name.toLowerCase().includes(q) || u.email.toLowerCase().includes(q))
              .slice(0, 8)
          : []
        return (
          <FormSheet width={580} icon="users" title="Add member" subtitle={`Department '${memberDept.name}'`}
            onClose={() => setMemberDept(null)} busy={addMemberSaving}
            footer={<button type="button" onClick={() => setMemberDept(null)} disabled={addMemberSaving} style={sheetBtn('secondary', SHEET.INK, addMemberSaving)}>Done</button>}>
            <div style={{ padding: '20px 24px' }}>
              {memberError && (
                <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                  {memberError}
                </div>
              )}
              {memberNotice && (
                <div role="status" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#15803d', fontSize: 13 }}>
                  {memberNotice}
                </div>
              )}
              <SheetSection icon="search" title="Find a person">
                <label style={sheetLabel}>Name or email <Req /></label>
                <input
                  style={sheetInput}
                  value={addMemberSearch}
                  onChange={(e) => setAddMemberSearch(e.target.value)}
                  placeholder="Search name or email…"
                  disabled={addMemberSaving}
                  autoFocus
                />
                {matches.length > 0 && (
                  <div style={{ marginTop: 6, border: `1px solid ${SHEET.LINE}`, borderRadius: 10, overflow: 'hidden' }}>
                    {matches.map((u) => (
                      <div
                        key={u.id}
                        onClick={() => !addMemberSaving && handleAddMember(memberDept.id, u.id)}
                        style={{ padding: '8px 12px', fontSize: 12.5, cursor: addMemberSaving ? 'wait' : 'pointer', color: TEXT.secondary, borderTop: '1px solid rgba(0,0,0,0.04)' }}
                      >
                        <span style={{ fontWeight: 600 }}>{u.name}</span> · {u.email}
                      </div>
                    ))}
                  </div>
                )}
                <p style={sheetHint}>Clicking a match moves that person into this department at once (their plant and department head change with it) — a green note confirms each one. To undo, use Remove on their line in the member list. Add as many as you need, then click Done.</p>
              </SheetSection>
            </div>
          </FormSheet>
        )
      })()}

      {headsFor && (
        <FormSheet width={580} icon="users" title="Heads of Department" subtitle={`${headsFor.name}${headsFor.branch_name ? ` · ${headsFor.branch_name}` : ''}`}
          onClose={() => setHeadsFor(null)} busy={headsSaving}
          footer={<>
            <button type="button" onClick={() => setHeadsFor(null)} disabled={headsSaving} style={sheetBtn('secondary', SHEET.INK, headsSaving)}>Cancel</button>
            <button type="button" onClick={handleSaveHeads} disabled={headsSaving} style={sheetBtn('primary', SHEET.BLUE, headsSaving)}>
              <SheetIcon name="check" size={16} />{headsSaving ? 'Saving…' : 'Save'}
            </button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {headsError && (
              <div role="alert" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                {headsError}
              </div>
            )}
            <SheetSection icon="users" title="Heads">
              <label style={sheetLabel}>Heads (one or more) <Optional /></label>
              <HeadPicker ids={editHeadIds} onChange={setEditHeadIds} directory={directory} branches={branches} disabled={headsSaving} autoFocus />
              <p style={sheetHint}>Anyone can be a head, from any branch. The first is the primary head, the second the secondary head. Approval steps set to &quot;Department head&quot; go to these people; remove everyone to leave the department without a head.</p>
            </SheetSection>
          </div>
        </FormSheet>
      )}

      {managerFor && (() => {
        const { dept, member } = managerFor
        const q = managerSearch.trim().toLowerCase()
        // Empty search suggests colleagues from this department; typing searches everyone
        // (a head usually reports to someone outside the department).
        const pool: { id: number; name: string; email: string }[] = q
          ? directory.filter((u) => u.name.toLowerCase().includes(q) || u.email.toLowerCase().includes(q))
          : members[dept.id] || []
        const matches = pool.filter((u) => u.id !== member.id && u.id !== managerPick).slice(0, 8)
        const picked = managerPick
          ? directory.find((u) => u.id === managerPick)?.name
            || (members[dept.id] || []).find((m) => m.id === managerPick)?.name
            || (managerPick === member.reporting_manager_id ? member.reporting_manager_name : null)
            || `User #${managerPick}`
          : null
        const unchanged = managerPick === (member.reporting_manager_id ?? null)
        return (
          <FormSheet width={580} icon="users" title="Reports to" subtitle={`${member.name} · ${dept.name}`}
            onClose={() => setManagerFor(null)} busy={managerSaving}
            footer={<>
              <button type="button" onClick={() => setManagerFor(null)} disabled={managerSaving} style={sheetBtn('secondary', SHEET.INK, managerSaving)}>Cancel</button>
              <button type="button" onClick={handleSaveManager} disabled={managerSaving || unchanged} style={sheetBtn('primary', SHEET.BLUE, managerSaving || unchanged)}>
                <SheetIcon name="check" size={16} />{managerSaving ? 'Saving…' : 'Save'}
              </button>
            </>}>
            <div style={{ padding: '20px 24px' }}>
              {managerError && (
                <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }}>
                  {managerError}
                </div>
              )}
              <SheetSection icon="users" title="Reporting manager">
                <label style={sheetLabel}>Reports to <Optional /></label>
                {picked ? (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 8 }}>
                    <span style={{ ...pillStyle(BRAND.primary), gap: 6, padding: '4px 10px', fontSize: 12.5, fontWeight: 600 }}>
                      {picked}
                      <button type="button" aria-label="Clear reporting manager" onClick={() => setManagerPick(null)} disabled={managerSaving}
                        style={{ border: 'none', background: 'none', padding: 0, cursor: 'pointer', fontWeight: 700, color: 'inherit', fontSize: 13 }}>×</button>
                    </span>
                  </div>
                ) : (
                  <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 8px' }}>No reporting manager.</p>
                )}
                <input
                  style={sheetInput}
                  value={managerSearch}
                  onChange={(e) => setManagerSearch(e.target.value)}
                  placeholder="Search name or email…"
                  disabled={managerSaving}
                  autoFocus
                />
                {matches.length > 0 && (
                  <div style={{ marginTop: 6, border: `1px solid ${SHEET.LINE}`, borderRadius: 10, overflow: 'hidden' }}>
                    {matches.map((u) => (
                      <div
                        key={u.id}
                        onClick={() => { setManagerPick(u.id); setManagerSearch('') }}
                        style={{ padding: '8px 12px', fontSize: 12.5, cursor: 'pointer', color: TEXT.secondary, borderTop: '1px solid rgba(0,0,0,0.04)' }}
                      >
                        <span style={{ fontWeight: 600 }}>{u.name}</span> · {u.email}
                      </div>
                    ))}
                  </div>
                )}
                <p style={sheetHint}>This builds the reporting hierarchy shown in the tree. Approval steps set to "Requester's reporting manager" go to this person, and where a role limits task assignment to the person's team, that team is everyone below them here.</p>
              </SheetSection>
            </div>
          </FormSheet>
        )
      })()}

      <div data-tour="org-dept-table" style={{ borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'hidden' }}>
       <div style={{ overflow: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 600 }}>
          <thead>
            <tr style={{ background: `${BRAND.primary}0d` }}>
              {['Name', 'Code', 'Branch', 'Head'].map((h, hi) =>
                h === 'Branch' ? (
                  <th
                    key={h}
                    style={{ textAlign: 'left', padding: '12px 16px', fontSize: 11, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, whiteSpace: 'nowrap' }}
                  >
                    <span
                      ref={branchHeaderRef}
                      data-tour="org-dept-branch-filter"
                      onClick={openBranchDropdown}
                      style={{ display: 'inline-flex', alignItems: 'center', gap: 4, cursor: 'pointer', userSelect: 'none', color: branchFilter ? BRAND.primaryActive : TEXT.muted }}
                    >
                      {h}
                      {branchFilter && <span>({branches.find((b) => String(b.id) === branchFilter)?.name})</span>}
                      <CaretDown size={10} />
                    </span>
                    {branchDropdownOpen && typeof document !== 'undefined' && createPortal(
                      <div
                        ref={branchDropdownRef}
                        style={{
                          position: 'fixed', top: branchDropdownCoords.top, left: branchDropdownCoords.left, zIndex: 1000, minWidth: 160,
                          background: '#fff', borderRadius: 10, border: '1px solid rgba(0,0,0,0.08)',
                          boxShadow: '0 8px 24px rgba(15,23,42,0.16)', overflow: 'hidden', textTransform: 'none', letterSpacing: 'normal',
                        }}
                      >
                        <div
                          onClick={() => { setBranchFilter(''); setBranchDropdownOpen(false) }}
                          style={{ padding: '8px 14px', fontSize: 12.5, fontWeight: !branchFilter ? 700 : 500, color: !branchFilter ? BRAND.primaryActive : TEXT.secondary, cursor: 'pointer', background: !branchFilter ? 'rgba(255,122,69,0.08)' : 'transparent' }}
                        >
                          All Branches
                        </div>
                        {branches.map((b) => (
                          <div
                            key={b.id}
                            onClick={() => { setBranchFilter(String(b.id)); setBranchDropdownOpen(false) }}
                            style={{ padding: '8px 14px', fontSize: 12.5, fontWeight: branchFilter === String(b.id) ? 700 : 500, color: branchFilter === String(b.id) ? BRAND.primaryActive : TEXT.secondary, cursor: 'pointer', background: branchFilter === String(b.id) ? 'rgba(255,122,69,0.08)' : 'transparent' }}
                          >
                            {b.name}
                          </div>
                        ))}
                      </div>,
                      document.body
                    )}
                  </th>
                ) : (
                  <th key={h} style={{ textAlign: 'left', padding: '12px 16px', fontSize: 11, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, whiteSpace: 'nowrap' }}>{h}{hi === 0 && <RowCount count={visibleDepartments.length} />}</th>
                )
              )}
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={4} style={{ padding: 24, textAlign: 'center', color: TEXT.muted, fontSize: 13 }}>Loading…</td></tr>}
            {!loading && visibleDepartments.length === 0 && (
              <tr><td colSpan={4} style={{ padding: 24, textAlign: 'center', color: TEXT.muted, fontSize: 13 }}>No departments yet — sign in or run Azure sync to populate this.</td></tr>
            )}
            {visibleDepartments.map((d, i) => {
              const isOpen = expandedId === d.id
              const list = members[d.id]
              return (
                <Fragment key={d.id}>
                  <tr
                    data-tour={i === 0 ? 'org-dept-row' : undefined}
                    onClick={() => toggleExpand(d)}
                    style={{ borderTop: '1px solid rgba(0,0,0,0.05)', cursor: 'pointer', background: isOpen ? 'rgba(255,122,69,0.05)' : undefined }}
                  >
                    <td style={{ padding: '12px 16px', fontSize: 13, fontWeight: 600, display: 'flex', alignItems: 'center', gap: 6 }}>
                      <CaretRight
                        size={14}
                        style={{ flex: 'none', color: TEXT.muted, transition: 'transform .15s', transform: isOpen ? 'rotate(90deg)' : 'rotate(0deg)' }}
                      />
                      {d.name}
                    </td>
                    <td style={{ padding: '12px 16px', fontSize: 13, color: TEXT.secondary }}>{d.code}</td>
                    <td style={{ padding: '12px 16px', fontSize: 13, color: TEXT.secondary }}>{d.branch_name ? <RecordLink href={branchPath(d, 'branch_id')} style={{ color: TEXT.secondary, fontWeight: 400 }} title="Open the branch">{d.branch_name}</RecordLink> : '—'}</td>
                    <td style={{ padding: '12px 16px', fontSize: 13, color: TEXT.secondary }}>{d.head_user_name || '—'}</td>
                  </tr>
                  {isOpen && (
                    <tr>
                      <td colSpan={4} style={{ padding: '4px 16px 16px 40px', background: 'rgba(0,0,0,0.015)' }} onClick={(e) => e.stopPropagation()}>
                        {membersLoading === d.id ? (
                          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: 0 }}>Loading…</p>
                        ) : !list || list.length === 0 ? (
                          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 10px 0' }}>No users linked to this department yet.</p>
                        ) : (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: 2, marginBottom: 10 }}>
                            {memberTree(list).map(({ m, guides, last, outsideManager }) => (
                              <div key={m.id} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12.5, padding: '4px 0', color: TEXT.secondary }}>
                                <span style={{ color: TEXT.muted, fontFamily: 'monospace', whiteSpace: 'pre' }}>{guides.map((g) => (g ? '   ' : '│  ')).join('')}{last ? '└─' : '├─'}</span>
                                <span style={{ fontWeight: m.is_head ? 700 : 500, color: m.is_head ? BRAND.primaryActive : TEXT.secondary }}><RecordLink href={userPath(m)} style={{ color: 'inherit', fontWeight: 'inherit' }} title="Open the user">{m.name}</RecordLink></span>
                                {m.is_head && (
                                  <span style={{ fontSize: 9.5, fontWeight: 700, padding: '2px 6px', borderRadius: 6, background: 'rgba(255,122,69,0.14)', color: BRAND.primaryActive, textTransform: 'uppercase' }}>Head</span>
                                )}
                                {m.designation && <span style={{ color: TEXT.muted }}>· {m.designation}</span>}
                                <span style={{ color: TEXT.muted }}>· {m.email}</span>
                                {outsideManager && <span style={{ color: TEXT.muted }}>· reports to <span style={{ fontWeight: 600, color: TEXT.secondary }}><RecordLink href={userPath(m, 'reporting_manager_id')} style={{ color: 'inherit', fontWeight: 'inherit' }} title="Open the user">{m.reporting_manager_name || `User #${m.reporting_manager_id}`}</RecordLink></span></span>}
                                {canEdit && (
                                  <button type="button" onClick={() => openManager(d, m)}
                                    style={{ border: 'none', background: 'none', padding: 0, color: BRAND.primaryActive, cursor: 'pointer', fontSize: 11, fontWeight: 600 }}>
                                    Reports to
                                  </button>
                                )}
                                {canEdit && (
                                  <button type="button" onClick={() => toggleMemberHead(d, m)} disabled={rowHeadBusy === m.id}
                                    title={m.is_head ? `${m.name} stops being a head of ${d.name}` : `${m.name} becomes a head of ${d.name} and gets its approvals`}
                                    style={{ border: 'none', background: 'none', padding: 0, color: m.is_head ? TEXT.muted : '#15803d', cursor: rowHeadBusy === m.id ? 'default' : 'pointer', fontSize: 11, fontWeight: 600 }}>
                                    {rowHeadBusy === m.id ? 'Saving…' : m.is_head ? 'Remove as head' : 'Make head'}
                                  </button>
                                )}
                                {!m.is_head && canEdit && (
                                  <button type="button" onClick={() => setRemoveFor({ dept: d, member: m })}
                                    style={{ border: 'none', background: 'none', padding: 0, color: '#b91c1c', cursor: 'pointer', fontSize: 11, fontWeight: 600 }}>
                                    Remove
                                  </button>
                                )}
                              </div>
                            ))}
                          </div>
                        )}

                        {(canEdit || canDelete) && (
                          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                            {canEdit && <button type="button" data-tour="org-dept-add-member" onClick={() => openAddMember(d)} style={sheetBtn('secondary', SHEET.INK)}>
                              <SheetIcon name="plus" size={14} />Add member
                            </button>}
                            {canEdit && <button type="button" data-tour="org-dept-edit-heads" onClick={() => openHeads(d)} style={sheetBtn('secondary', SHEET.INK)}>
                              <SheetIcon name="users" size={14} />Heads
                            </button>}
                            {canEdit && <button type="button" data-tour="org-dept-edit" onClick={() => openEdit(d)} style={sheetBtn('secondary', SHEET.INK)}>
                              <SheetIcon name="edit" size={14} />Edit
                            </button>}
                            {canDelete && <button type="button" data-tour="org-dept-delete" onClick={() => setDeleteFor(d)} style={sheetBtn('danger')}>
                              Delete
                            </button>}
                          </div>
                        )}
                      </td>
                    </tr>
                  )}
                </Fragment>
              )
            })}
          </tbody>
        </table>
       </div>
      </div>
    </div>
  )
}

// Heads as removable chips (first = primary) plus a search over every active user of every branch.
function HeadPicker({ ids, onChange, directory, branches, disabled, autoFocus }: {
  ids: number[]; onChange: (ids: number[]) => void; directory: DirectoryUser[]; branches: Branch[]; disabled?: boolean; autoFocus?: boolean
}) {
  const [search, setSearch] = useState('')
  const q = search.trim().toLowerCase()
  const branchName = (id?: number | null) => branches.find((b) => b.id === id)?.name
  const matches = q
    ? directory.filter((u) => !ids.includes(u.id) && (u.name.toLowerCase().includes(q) || u.email.toLowerCase().includes(q))).slice(0, 8)
    : []
  return (
    <>
      {ids.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 8 }}>
          {ids.map((id, i) => (
            <span key={id} style={{ ...pillStyle(BRAND.primary), gap: 6, padding: '4px 10px', fontSize: 12.5, fontWeight: 600 }}>
              {directory.find((u) => u.id === id)?.name || `User #${id}`}
              <span style={{ fontWeight: 500, opacity: 0.75 }}>{i === 0 ? '· primary' : i === 1 ? '· secondary' : ''}</span>
              <button type="button" aria-label="Remove head" onClick={() => onChange(ids.filter((h) => h !== id))} disabled={disabled}
                style={{ border: 'none', background: 'none', padding: 0, cursor: 'pointer', fontWeight: 700, color: 'inherit', fontSize: 13 }}>×</button>
            </span>
          ))}
        </div>
      )}
      <input style={sheetInput} value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search name or email…" disabled={disabled} autoFocus={autoFocus} />
      {matches.length > 0 && (
        <div style={{ marginTop: 6, border: `1px solid ${SHEET.LINE}`, borderRadius: 10, overflow: 'hidden' }}>
          {matches.map((u) => (
            <div key={u.id} role="button" tabIndex={0}
              onClick={() => { onChange([...ids, u.id]); setSearch('') }}
              onKeyDown={(e) => { if (e.key === 'Enter') { onChange([...ids, u.id]); setSearch('') } }}
              style={{ padding: '8px 12px', fontSize: 12.5, cursor: 'pointer', color: TEXT.secondary, borderTop: '1px solid rgba(0,0,0,0.04)' }}>
              <span style={{ fontWeight: 600 }}>{u.name}</span> · {u.email}
              {(u.designation || branchName(u.branch_id)) && <span style={{ color: TEXT.muted }}> · {[u.designation, branchName(u.branch_id)].filter(Boolean).join(' · ')}</span>}
            </div>
          ))}
        </div>
      )}
    </>
  )
}

type TreeRow = { m: DepartmentMember; guides: boolean[]; last: boolean; outsideManager: boolean }

// Department members as a reporting tree: someone whose reporting manager is in
// this department sits under them; heads and everyone else (no manager, or a
// manager outside the department) are top-level, heads first. `guides[i]` is
// true when the ancestor at depth i was the last child (no "│" below it).
function memberTree(list: DepartmentMember[]): TreeRow[] {
  const ids = new Set(list.map((m) => m.id))
  const byHeadThenName = (a: DepartmentMember, b: DepartmentMember) => Number(b.is_head) - Number(a.is_head) || a.name.localeCompare(b.name)
  const children = new Map<number, DepartmentMember[]>()
  const roots: DepartmentMember[] = []
  for (const m of list) {
    const mid = m.reporting_manager_id
    if (mid && mid !== m.id && ids.has(mid)) children.set(mid, [...(children.get(mid) || []), m])
    else roots.push(m)
  }
  const rows: TreeRow[] = []
  const seen = new Set<number>()
  const walk = (nodes: DepartmentMember[], guides: boolean[]) => {
    const sorted = nodes.filter((n) => !seen.has(n.id)).sort(byHeadThenName)
    sorted.forEach((m, i) => {
      seen.add(m.id)
      const last = i === sorted.length - 1
      rows.push({ m, guides, last, outsideManager: !!m.reporting_manager_id && !ids.has(m.reporting_manager_id) })
      walk(children.get(m.id) || [], [...guides, last])
    })
  }
  walk(roots, [])
  // An old reporting loop inside the department has no root — still list everyone.
  walk(list.filter((m) => !seen.has(m.id)), [])
  return rows
}
