'use client'

import Select from '@/components/shared/Select'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { useRequireOrgTab } from '@/app/dashboard/organization/_lib/useRequireOrgTab'
import { approvalsApi, organizationApi, rolesApi, usersApi } from '@/lib/api'
import { ApprovesInRow, DirectoryUser, PermissionRegistry, Role } from '@/types'
import { BRAND } from '@/lib/theme'
import { useCan } from '@/lib/permissions'
import { useFormDraft } from '@/lib/formDraft'
import DraftBanner from '@/components/shared/DraftBanner'
import { FormPage, SheetSection, SheetIcon, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import OrganizationNav from '@/components/organization/OrganizationNav'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import { recordPath, useRecordId } from '@/lib/recordRef'
import PermissionMatrixEditor, { expandGrants } from '@/components/organization/PermissionMatrixEditor'
import RoleNotificationsEditor, { NotificationEventCatalog } from '@/components/organization/RoleNotificationsEditor'
import Checkbox from '@/components/Checkbox'
import MessageDialog from '@/components/erp/MessageDialog'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import PromptDialog from '@/components/erp/PromptDialog'
import TourButton from '@/components/tour/TourButton'
import ApprovesInPanel from '@/components/organization/ApprovesInPanel'
import AnchoredPopover from '@/components/shared/AnchoredPopover'
import RoleMemberAccess, { MemberTab } from '@/components/organization/RoleMemberAccess'
import { extractErrorMessages } from '@/lib/validation'

// One role: its name/flags, its Permission Matrix (module › tab › action) and
// who holds it. `/roles/new` is the same page in create mode.

type Tab = 'Permissions' | 'Data access' | 'Notifications' | 'Users' | 'Approves in'

export default function RoleDetailPage() {
  const params = useParams()
  const isNew = params.id === 'new'
  // /roles/new is a create form — a viewer without Create never lands on it.
  const { isAuthorized, isLoading } = useRequireOrgTab('roles', isNew ? 'create' : 'view')
  const { can, canDelete, canFeature } = useCan()
  const router = useRouter()
  const { id: resolvedRoleId, error: linkError } = useRecordId(isNew ? null : (params.id as string))
  const roleId = isNew ? null : resolvedRoleId

  const [catalog, setCatalog] = useState<PermissionRegistry | null>(null)
  const [role, setRole] = useState<Role | null>(null)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [isActive, setIsActive] = useState(true)
  const [isDefault, setIsDefault] = useState(false)
  const [permissions, setPermissions] = useState<string[]>([])
  const [dataScopes, setDataScopes] = useState<Record<string, string>>({})
  const [notifyEvents, setNotifyEvents] = useState<Record<string, string[]>>({})
  const [assigneeRules, setAssigneeRules] = useState<NonNullable<Role['assignee_rules']>>({})
  const [visibilityRules, setVisibilityRules] = useState<NonNullable<Role['visibility_rules']>>({})
  // Options for the "Assign to" rule popup (departments / roles / people).
  const [deptOptions, setDeptOptions] = useState<{ id: number; label: string; sub?: string | null }[]>([])
  const [roleOptions, setRoleOptions] = useState<{ id: number; label: string }[]>([])
  const [eventCatalog, setEventCatalog] = useState<NotificationEventCatalog | null>(null)
  const [tab, setTab] = useState<Tab>('Permissions')
  // "Settings for": '' = the role (all holders), else one holder's id — that
  // user's own access on the Permissions / Data access / Notifications / Approves in tabs.
  const [forUser, setForUser] = useState('')
  const [directory, setDirectory] = useState<DirectoryUser[]>([])
  const [memberIds, setMemberIds] = useState<number[]>([])
  const [memberSearch, setMemberSearch] = useState('')
  const memberAnchorRef = useRef<HTMLDivElement>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loadError, setLoadError] = useState('')
  const [askCopy, setAskCopy] = useState(false)
  const [askDelete, setAskDelete] = useState(false)
  // Where to go once an error message is closed (role created, users not added).
  const [afterError, setAfterError] = useState('')
  // Workflow stages this role approves in (read-only; set up in Approval Workflows).
  const [approvesIn, setApprovesIn] = useState<ApprovesInRow[] | null>(null)
  const [approvesErr, setApprovesErr] = useState('')
  // Confirm before a change that leaves a workflow stage without its approvers.
  const [askDeactivate, setAskDeactivate] = useState(false)
  const [askEmptyMembers, setAskEmptyMembers] = useState(false)

  // `part` = what was just saved: 'role' resets only the role's own fields (keeps
  // unsaved Users-tab picks), 'members' only who holds it (keeps unsaved ticks).
  const applyRole = (r: Role, part: 'all' | 'role' | 'members' = 'all') => {
    setRole(r)
    if (part !== 'members') {
      setName(r.name); setDescription(r.description || ''); setIsActive(r.is_active)
      setIsDefault(r.is_default); setPermissions(r.permissions); setDataScopes(r.data_scopes || {}); setNotifyEvents(r.notification_events || {}); setAssigneeRules(r.assignee_rules || {}); setVisibilityRules(r.visibility_rules || {})
    }
    if (part !== 'role') setMemberIds((r.users || []).map((u) => u.id))
  }

  useEffect(() => {
    if (!isAuthorized) return
    Promise.all([rolesApi.catalog(), roleId ? rolesApi.get(roleId) : Promise.resolve(null), usersApi.directory()])
      .then(([cat, r, dir]) => { setCatalog(cat); if (r) applyRole(r); setDirectory(dir) })
      .catch((err) => setLoadError(extractErrorMessages(err, 'Could not load this role. It may have been deleted — go back to the role list and reload.').join(' ')))
  }, [isAuthorized, roleId])

  // Departments and roles for the "Assign to" rule popup — load on their own; the popup works without them.
  useEffect(() => {
    if (!isAuthorized) return
    organizationApi.listDepartments()
      .then((ds: { id: number; name: string; branch_name?: string | null }[]) => setDeptOptions(ds.map((d) => ({ id: d.id, label: d.name, sub: d.branch_name || null }))))
      .catch(() => setDeptOptions([]))
    rolesApi.list().then((rs) => setRoleOptions(rs.map((r) => ({ id: r.id, label: r.name })))).catch(() => setRoleOptions([]))
  }, [isAuthorized])

  useEffect(() => {
    if (!isAuthorized || !roleId) return
    approvalsApi.approvesInRole(roleId).then(setApprovesIn)
      .catch((err) => setApprovesErr(extractErrorMessages(err, 'Could not load the approvals this role takes part in.').join(' ')))
  }, [isAuthorized, roleId])

  // The notifiable-event list loads on its own so the rest of the page never waits on it.
  const [eventError, setEventError] = useState('')
  useEffect(() => {
    if (!isAuthorized) return
    rolesApi.notificationEvents().then(setEventCatalog)
      .catch((err) => setEventError(extractErrorMessages(err, 'Could not load the list of notification events. Reload the page; if it persists, the backend may not be updated yet.').join(' ')))
  }, [isAuthorized])

  const draft = useFormDraft(
    isNew ? 'org-role-new' : null,
    { name, description, isActive, isDefault, permissions, dataScopes, notifyEvents, assigneeRules, visibilityRules, memberIds },
    (d: { name?: string; description?: string; isActive?: boolean; isDefault?: boolean; permissions?: string[]; dataScopes?: Record<string, string>; notifyEvents?: Record<string, string[]>; assigneeRules?: NonNullable<Role['assignee_rules']>; visibilityRules?: NonNullable<Role['visibility_rules']>; memberIds?: number[] }) => {
      setName(d.name || ''); setDescription(d.description || '')
      setIsActive(d.isActive ?? true); setIsDefault(d.isDefault ?? false)
      setPermissions(d.permissions || []); setDataScopes(d.dataScopes || {}); setNotifyEvents(d.notifyEvents || {})
      setAssigneeRules(d.assigneeRules || {}); setVisibilityRules(d.visibilityRules || {}); setMemberIds(d.memberIds || [])
    },
  )

  const readOnly = !!role?.is_system
  const grantCount = useMemo(() => (catalog ? expandGrants(catalog, permissions).size : 0), [catalog, permissions])
  const moduleCount = useMemo(() => new Set(Array.from(catalog ? expandGrants(catalog, permissions) : []).map((g) => g.split(':')[0])).size, [catalog, permissions])

  if (isLoading || !isAuthorized) return null
  if (linkError) return (<div><OrganizationNav /><InvalidRecordLink message={linkError} listHref="/dashboard/organization/roles" listLabel="Back to roles" /></div>)
  if (!isNew && !roleId) return <div><OrganizationNav /></div>

  const payload = () => ({ name: name.trim(), description: description.trim() || null, permissions, data_scopes: dataScopes, notification_events: notifyEvents, assignee_rules: assigneeRules, visibility_rules: visibilityRules, is_default: isDefault, is_active: isActive })
  // Modules this role opens — only those can carry a data scope.
  const grantedModules = catalog
    ? Array.from(new Set(Array.from(expandGrants(catalog, permissions)).map((g) => g.split(':')[0])))
        .filter((mk) => mk !== 'organization' && catalog.modules[mk])
        .sort((a, b) => catalog.modules[a].label.localeCompare(catalog.modules[b].label))
    : []
  const scopeLabels = catalog?.scope_labels || {}
  // What a module with no data access set falls back to (server setting).
  const defaultScope = catalog?.default_scope || 'assigned'
  // Levels narrow → wide (server order); an Edit scope never set = "Own + assigned", clamped to View.
  const levels = catalog?.scope_levels || []
  const rank = (lv: string) => levels.indexOf(lv)
  const DEFAULT_EDIT = 'assigned'
  // Modules this role opens whose records fall back to the default scope (amber hint on Data access).
  const defaultScoped = defaultScope === 'organization' ? [] : grantedModules.filter((mk) => !dataScopes[mk])
  const defaultScopeWords = defaultScope === 'own' ? 'only see records they created or requested'
    : defaultScope === 'assigned' ? 'only see their own and assigned records'
      : `only see records at the “${scopeLabels[defaultScope] || defaultScope}” level`

  // Stages that name this role directly — they lose their approvers if the role goes.
  const roleStages = (approvesIn || []).filter((r) => r.kind === 'approver' && r.how.startsWith('Holders of this role'))
  const stageList = (rows: ApprovesInRow[]) => rows.map((r) => `${r.module_label} › ${r.document} (stage ${r.stage_sequence} “${r.stage_name}”)`).join('; ')

  const save = async (confirmed = false) => {
    if (name.trim().length < 2) { setError('Give the role a name (at least 2 characters), e.g. "Store Keeper".'); return }
    if (!confirmed && !isNew && role?.is_active && !isActive && (approvesIn || []).some((r) => r.kind !== 'escalation')) { setAskDeactivate(true); return }
    setAskDeactivate(false)
    setSaving(true); setError('')
    try {
      if (isNew) {
        const created = await rolesApi.create(payload())
        draft.clear()
        const path = recordPath('/dashboard/organization/roles', created)
        // Users picked while creating are saved with the role, in one click.
        if (!isDefault && memberIds.length > 0) {
          try {
            await rolesApi.setUsers(created.id, memberIds)
          } catch (err) {
            // The role exists now — open it after the message so users can be retried from its Users tab.
            setAfterError(path)
            setError(`The role “${created.name}” was created, but its users couldn't be added: ${extractErrorMessages(err, 'unknown error').join(' ')} Add them again from the Users tab.`)
            return
          }
        }
        router.replace(path)
        return
      }
      const updated = await rolesApi.update(roleId!, payload()) as Role & { dropped_permissions?: string[] }
      applyRole(updated, 'role')
      const dropped = updated.dropped_permissions || []
      setNotice('Role saved. Its holders are told by a bell notification, and their open pages pick up the new access within a minute (or on reload).'
        + (dropped.length ? ` ${dropped.length} old permission(s) for screens that no longer exist were removed: ${dropped.map(grantWords).join('; ')}.` : '')
        + (membersChanged ? ' Your changes on the Users tab are NOT saved yet — open Users and click Save Users.' : ''))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the role.').join(' '))
    } finally {
      setSaving(false)
    }
  }

  const saveMembers = async (confirmed = false) => {
    if (!roleId) return
    if (!confirmed && memberIds.length === 0 && roleStages.length > 0) { setAskEmptyMembers(true); return }
    setAskEmptyMembers(false)
    setSaving(true); setError('')
    try {
      applyRole(await rolesApi.setUsers(roleId, memberIds), 'members')
      setNotice('Users updated — the people added or removed are told by a bell notification.'
        + (roleDirty ? ' Your changes on the other tabs (permissions, data access, notifications, name) are NOT saved yet — open one of them and click Save Role.' : ''))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not update who holds this role.').join(' '))
    } finally {
      setSaving(false)
    }
  }

  const doCopy = async (newName: string) => {
    setAskCopy(false)
    try {
      const copy = await rolesApi.copy(roleId!, newName.trim())
      router.push(recordPath('/dashboard/organization/roles', copy))
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not copy the role.').join(' '))
    }
  }

  const doDelete = async () => {
    setAskDelete(false)
    try {
      await rolesApi.remove(roleId!)
      router.push('/dashboard/organization/roles')
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not delete the role.').join(' '))
    }
  }

  const membersChanged = !!role && JSON.stringify([...memberIds].sort()) !== JSON.stringify((role.users || []).map((u) => u.id).sort())
  // Unsaved changes on the Save Role tabs (compared with the role as saved).
  const roleDirty = !!role && stableJson({ name: name.trim(), description: description.trim(), isActive, isDefault, permissions: [...permissions].sort(), dataScopes, notifyEvents, assigneeRules, visibilityRules })
    !== stableJson({ name: role.name, description: (role.description || '').trim(), isActive: role.is_active, isDefault: role.is_default, permissions: [...role.permissions].sort(), dataScopes: role.data_scopes || {}, notifyEvents: role.notification_events || {}, assigneeRules: role.assignee_rules || {}, visibilityRules: role.visibility_rules || {} })
  // An old permission id in plain words: "Module › tab › action" where the module is still known.
  function grantWords(g: string) {
    const [mk, tk, a] = g.split(':')
    const mod = catalog?.modules[mk]
    const tab = (tk || '').split('.')[0]
    return [mod?.label || mk, mod?.subtabs[tab] || tk, catalog?.action_labels[a] || a].filter(Boolean).join(' › ')
  }
  const members = memberIds.map((id) => directory.find((u) => u.id === id) || role?.users?.find((u) => u.id === id)).filter(Boolean) as { id: number; name: string; email: string; department?: string | null }[]
  const q = memberSearch.trim().toLowerCase()
  const candidates = q ? directory.filter((u) => !memberIds.includes(u.id) && (u.name.toLowerCase().includes(q) || u.email.toLowerCase().includes(q))).slice(0, 8) : []

  const canSave = isNew ? can('organization', 'roles', 'create') : can('organization', 'roles', 'edit')
  // Data access / Notifications / Users tabs are features (core/features/organization.py).
  const canEditMembers = canFeature('organization', 'roles', 'members', 'edit')
  const seeRoleTab = (t: Tab) => (t === 'Data access' ? canFeature('organization', 'roles', 'data_access', 'view')
    : t === 'Notifications' ? canFeature('organization', 'roles', 'notifications', 'view')
      : t === 'Users' ? canFeature('organization', 'roles', 'members', 'view')
        : t === 'Approves in' ? !isNew : true)
  const view: Tab = seeRoleTab(tab) ? tab : 'Permissions'
  // Holders as saved (unsaved Users-tab changes aren't holders yet).
  const holders = role && !role.is_default ? (role.users || []) : []
  const picked = forUser && view !== 'Users' ? holders.find((u) => String(u.id) === forUser) || null : null
  const locked = readOnly || !canSave
  const saveLabel = saving ? 'Saving…' : isNew ? 'Create Role' : 'Save Role'
  const tabBtn = (t: Tab): React.CSSProperties => ({
    padding: '10px 6px', marginRight: 16, border: 'none', background: 'transparent', cursor: 'pointer',
    borderBottom: tab === t ? `2px solid ${BRAND.primary}` : '2px solid transparent', opacity: 1,
    color: tab === t ? BRAND.primary : SHEET.MUTED, fontWeight: 600, fontSize: 13, fontFamily: 'inherit',
  })
  const subtitle = `${grantCount} permission(s) across ${moduleCount} module(s)${role && !role.is_default ? ` · held by ${role.user_count} user(s)` : ''}${role?.is_default ? ' · applies to everyone' : ''}`

  return (
    <FormPage nav={<OrganizationNav />} icon="shield" title={isNew ? 'New Role' : role?.name || 'Role'} subtitle={subtitle}
      onBack={() => router.push('/dashboard/organization/roles')} backTour="org-role-back"
      footer={<>
        <div style={{ display: 'flex', gap: 10, marginRight: 'auto', flexWrap: 'wrap' }}>
          {!isNew && can('organization', 'roles', 'create') && (
            <button type="button" data-tour="org-role-copy" onClick={() => setAskCopy(true)} style={sheetBtn('secondary')}><SheetIcon name="doc" size={15} />Copy</button>
          )}
          {!isNew && !readOnly && canDelete('organization', 'roles') && (
            <button type="button" data-tour="org-role-delete" onClick={() => setAskDelete(true)} style={{ ...sheetBtn('secondary'), color: '#b91c1c', borderColor: 'rgba(220,38,38,0.3)' }}><SheetIcon name="trash" size={15} />Delete</button>
          )}
        </div>
        {view === 'Users' && !isNew && role && membersChanged && (
          <button type="button" data-tour="org-role-users-discard" onClick={() => applyRole(role, 'members')} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}
            title="Throw away the unsaved changes on the Users tab">Discard changes</button>
        )}
        {view !== 'Users' && !isNew && role && roleDirty && !readOnly && (
          <button type="button" data-tour="org-role-discard" onClick={() => applyRole(role, 'role')} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}
            title="Throw away the unsaved changes on the Permissions, Data access, Notifications tabs and the role details">Discard changes</button>
        )}
        {view === 'Users' && !isNew && role && !role.is_default && canEditMembers && (
          <button type="button" onClick={() => saveMembers()} disabled={saving || !membersChanged} data-tour="org-role-users-save" style={sheetBtn('primary', SHEET.BLUE, saving || !membersChanged)}>
            <SheetIcon name="users" size={16} />{saving ? 'Saving…' : 'Save Users'}
          </button>
        )}
        {(view !== 'Users' || isNew) && !picked && !readOnly && canSave && (
          <button type="button" onClick={() => save()} disabled={saving} data-tour="org-role-save" style={sheetBtn('primary', SHEET.BLUE, saving)}>
            <SheetIcon name="check" size={16} />{saveLabel}
          </button>
        )}
      </>}>
      <MessageDialog open={!!error} variant="error" title="Role & Permissions" message={error}
        onClose={() => { setError(''); if (afterError) { setAfterError(''); router.replace(afterError) } }} />
      <MessageDialog open={!!notice} variant="success" title="Saved" message={notice} onClose={() => setNotice('')} />
      <PromptDialog open={askCopy} title="Copy role" message={`Name for the new editable copy of “${role?.name}”:`} placeholder="e.g. Store Keeper – Plant 2"
        confirmLabel="Create copy" requireValue onConfirm={doCopy} onCancel={() => setAskCopy(false)} />
      <ConfirmDialog open={askDelete} danger title="Delete role" confirmLabel="Delete"
        message={`Delete “${role?.name}”? This can't be undone. A role still held by users can't be deleted — remove it from them first, or mark it inactive.${roleStages.length ? ` It is the approver of: ${stageList(roleStages)}. Pick another approver for those stages in Organization › Approval Workflows first, or documents there will be refused on submit.` : ''}`}
        onConfirm={doDelete} onCancel={() => setAskDelete(false)} />
      <ConfirmDialog open={askDeactivate} title="Deactivate a role that approves?" confirmLabel="Deactivate anyway"
        message={`“${role?.name}” takes part in approvals: ${stageList((approvesIn || []).filter((r) => r.kind !== 'escalation'))}. Once inactive it gives nobody anything — stages that rely on it find no approver and those documents are refused on submit. Documents already waiting keep their approvers. Change those stages in Organization › Approval Workflows first, or deactivate anyway.`}
        onConfirm={() => save(true)} onCancel={() => setAskDeactivate(false)} />
      <ConfirmDialog open={askEmptyMembers} title="Remove every holder?" confirmLabel="Save anyway"
        message={`Nobody would hold “${role?.name}”, but it is the approver of: ${stageList(roleStages)}. Those documents would be refused on submit until someone holds the role again or the stages get another approver in Organization › Approval Workflows.`}
        onConfirm={() => saveMembers(true)} onCancel={() => setAskEmptyMembers(false)} />

      <div style={{ padding: '20px 24px' }}>
        <DraftBanner draft={draft} />
        {loadError && <div style={{ padding: '10px 14px', borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13, marginBottom: 14 }}>{loadError}</div>}
        {readOnly && (
          <div style={{ padding: '10px 14px', borderRadius: 10, background: 'rgba(37,99,235,0.07)', border: '1px solid rgba(37,99,235,0.2)', color: '#1e40af', fontSize: 12.5, marginBottom: 14 }}>
            Built-in preset — you can assign it to users but not change it.{can('organization', 'roles', 'create') ? <> Click <b>Copy</b> to make an editable role from it.</> : null}
          </div>
        )}
        {!readOnly && !canSave && (
          <div style={{ padding: '10px 14px', borderRadius: 10, background: 'rgba(100,116,139,0.07)', border: `1px solid ${SHEET.LINE}`, color: SHEET.BODY, fontSize: 12.5, marginBottom: 14 }}>
            You can view this role; changing it needs Organization › Role &amp; Permissions › Edit.
          </div>
        )}

        <div data-tour="org-role-details">
          <SheetSection icon="tag" title="Role details">
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14 }}>
              <div style={{ flex: '1 1 260px', maxWidth: 340 }}>
                <label style={sheetLabel}>Role name <Req /></label>
                <input value={name} disabled={locked} onChange={(e) => setName(e.target.value)} placeholder="e.g. Store Keeper" style={sheetInput} />
              </div>
              <div style={{ flex: '2 1 320px', maxWidth: 620 }}>
                <label style={sheetLabel}>Description <Optional /></label>
                <input value={description} disabled={locked} onChange={(e) => setDescription(e.target.value)} placeholder="Who this role is for and what it allows" style={sheetInput} />
              </div>
            </div>
            <div style={{ display: 'flex', gap: 22, marginTop: 14, flexWrap: 'wrap' }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: SHEET.INK }}>
                <Checkbox checked={isActive} disabled={locked} onChange={() => setIsActive((v) => !v)} /> Active
                <span style={{ fontSize: 11.5, color: SHEET.MUTED }}>(an inactive role gives nobody anything)</span>
              </span>
              <span data-tour="org-role-everyone" style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: SHEET.INK }}>
                <Checkbox checked={isDefault} disabled={locked} onChange={() => setIsDefault((v) => !v)} /> Applies to everyone
                <span style={{ fontSize: 11.5, color: SHEET.MUTED }}>(every user gets it without being assigned — e.g. Employee self-service)</span>
              </span>
            </div>
          </SheetSection>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 18, borderBottom: `1px solid ${SHEET.LINE}` }}>
          <div style={{ display: 'flex', flex: 1, flexWrap: 'wrap' }}>
            {(['Permissions', 'Data access', 'Notifications', 'Users', 'Approves in'] as Tab[]).filter(seeRoleTab).map((t) => (
              <button key={t} type="button" onClick={() => setTab(t)} data-tour={`org-role-tab-${t.toLowerCase()}`}
                style={tabBtn(t)}>
                {t === 'Users' && (role || isNew) ? `Users (${isDefault ? 'everyone' : memberIds.length})` : t === 'Approves in' && approvesIn ? `Approves in (${approvesIn.length})` : t}
                {!isNew && ((t === 'Users' && membersChanged) || (t !== 'Users' && t !== 'Approves in' && roleDirty)) && (
                  <span title="Unsaved changes" aria-label="unsaved changes" style={{ color: '#b45309', marginLeft: 4 }}>•</span>
                )}
              </button>
            ))}
          </div>
          <TourButton variant="icon" />
        </div>

        {!isNew && !picked && ((view === 'Users' && roleDirty) || (view !== 'Users' && membersChanged)) && (
          <div role="status" data-tour="org-role-unsaved" style={{ padding: '10px 14px', borderRadius: 10, background: 'rgba(217,119,6,0.08)', border: '1px solid rgba(217,119,6,0.3)', color: '#92400e', fontSize: 12.5, marginBottom: 14 }}>
            {view === 'Users'
              ? <>You have unsaved changes on the Permissions / Data access / Notifications tabs (or the role details). <b>Save Users</b> saves only who holds the role — open one of those tabs and click <b>Save Role</b> too, or the changes are lost when you leave.</>
              : <>You have unsaved changes on the <b>Users</b> tab. <b>Save Role</b> saves only the role&apos;s details and access — open Users and click <b>Save Users</b> too, or the changes are lost when you leave.</>}
          </div>
        )}

        {view !== 'Users' && !isNew && holders.length > 0 && (
          <div data-tour="org-role-for-user" style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 16, padding: '10px 14px', borderRadius: 12, background: picked ? 'rgba(37,99,235,0.06)' : SHEET.SOFT, border: `1px solid ${picked ? 'rgba(37,99,235,0.25)' : SHEET.LINE}` }}>
            <span style={{ fontSize: 13, fontWeight: 600, color: SHEET.INK }}>Settings for</span>
            <Select value={forUser} onChange={(e) => setForUser(e.target.value)} style={{ ...sheetInput, width: 300, maxWidth: '100%' }}>
              <option value="">{`This role — all ${holders.length} holder${holders.length === 1 ? '' : 's'}`}</option>
              {holders.map((u) => <option key={u.id} value={String(u.id)}>{u.name}</option>)}
            </Select>
            <span style={{ fontSize: 12, color: SHEET.MUTED }}>
              {picked ? <>Showing <b>{picked.name}</b>&apos;s real access. Changes here apply to <b>{picked.name} only</b> — not to the role.</> : 'Pick a holder to see exactly what they get, or give them something different.'}
            </span>
          </div>
        )}

        {picked && catalog && (
          <RoleMemberAccess key={`${picked.id}`} tab={view as MemberTab} user={{ id: picked.id, name: picked.name }} catalog={catalog} eventCatalog={eventCatalog} />
        )}

        {!picked && view === 'Permissions' && catalog && (
          <div data-tour="org-role-matrix">
            <SheetSection icon="list" title="Permission matrix">
              <p style={{ ...sheetHint, margin: '0 0 12px' }}>
                Pick a preset per module, then fine-tune tabs and actions. A dash (—) means that action doesn&apos;t exist on that tab.
                Ticking any action also ticks View; unticking View clears the row.
              </p>
              {defaultScoped.length > 0 && (
                <p data-tour="org-role-scope-default-summary" style={{ fontSize: 12, color: '#92400e', background: 'rgba(217,119,6,0.08)', border: '1px solid rgba(217,119,6,0.25)', borderRadius: 8, padding: '6px 10px', margin: '0 0 12px' }}>
                  Records: {scopeLabels[defaultScope] || defaultScope} (default) in {defaultScoped.map((mk) => catalog.modules[mk].label).join(', ')} — holders will {defaultScopeWords} there.
                  {seeRoleTab('Data access') ? <> Set <button type="button" onClick={() => setTab('Data access')} style={{ background: 'none', border: 'none', padding: 0, color: '#92400e', fontWeight: 700, textDecoration: 'underline', cursor: 'pointer', fontSize: 12 }}>Data access</button> to widen.</> : ' Ask someone with Data access rights to widen it.'}
                </p>
              )}
              <PermissionMatrixEditor registry={catalog} value={permissions} onChange={setPermissions} readOnly={locked}
                assigneeRules={assigneeRules} onAssigneeRulesChange={locked ? undefined : setAssigneeRules}
                visibilityRules={visibilityRules} onVisibilityRulesChange={locked ? undefined : setVisibilityRules} roleName={name.trim() || undefined}
                assigneeOptions={{ departments: deptOptions, roles: roleOptions, users: directory.map((u) => ({ id: u.id, label: u.name || u.email, sub: u.department || null })) }} />
            </SheetSection>
          </div>
        )}

        {!picked && view === 'Data access' && catalog && (
          <div data-tour="org-role-scopes">
            <SheetSection icon="building" title="Data access">
              <p style={{ ...sheetHint, margin: '0 0 12px' }}>
                Permissions say <b>what</b> holders can do; data access says <b>which records</b> they see in each module.
                Own = records they created or requested · Own + assigned = also records assigned to them · Department = records of
                people in their department (same plant) · Plant = their plant · Multiple plants = every plant assigned to them in
                Branches · Entire organization = everything. Not set = {scopeLabels[defaultScope] || defaultScope}. Anyone always sees records they must approve. When a user holds several
                roles, the widest access wins; a personal override on the user page beats all roles.
                The second column says which of those records they may <b>change</b> (edit, upload, move a stage) — Default = {scopeLabels[DEFAULT_EDIT] || DEFAULT_EDIT}, and it is never wider than what they see.
              </p>
              {grantedModules.length === 0 ? (
                <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>This role doesn&apos;t open any module yet — tick permissions first.</p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxWidth: 820 }}>
                  <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', fontSize: 11, fontWeight: 700, color: SHEET.MUTED, textTransform: 'uppercase', letterSpacing: 0.3 }}>
                    <span style={{ flex: '1 1 160px' }}>Module</span>
                    <span style={{ width: 220 }}>Which records they see</span>
                    <span style={{ width: 260 }}>Which records may they change?</span>
                  </div>
                  {grantedModules.map((mk) => {
                    const scopeOff = locked || !canFeature('organization', 'roles', 'data_access', 'edit')
                    const viewLevel = dataScopes[mk] || defaultScope
                    const editKey = `${mk}:edit`
                    // Edit scope can never be wider than View (the server clamps too).
                    const editChoices = levels.filter((lv) => rank(lv) <= rank(viewLevel))
                    const editDefault = rank(DEFAULT_EDIT) <= rank(viewLevel) ? DEFAULT_EDIT : viewLevel
                    return (
                      <div key={mk} style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
                          <span style={{ flex: '1 1 160px', fontSize: 13, color: SHEET.INK, fontWeight: 600 }}>{catalog.modules[mk].label}</span>
                          <Select value={viewLevel} disabled={scopeOff} style={{ ...sheetInput, width: 220 }} aria-label={`${catalog.modules[mk].label}: which records they see`}
                            onChange={(e) => setDataScopes((s) => {
                              const next = { ...s }
                              const v = e.target.value
                              if (v === defaultScope) delete next[mk]
                              else next[mk] = v
                              // Narrowing View narrows a wider Edit with it.
                              if (next[editKey] && rank(next[editKey]) > rank(v)) next[editKey] = v
                              return next
                            })}>
                            {levels.map((lv) => <option key={lv} value={lv}>{scopeLabels[lv] || lv}</option>)}
                          </Select>
                          <Select value={dataScopes[editKey] && rank(dataScopes[editKey]) <= rank(viewLevel) ? dataScopes[editKey] : ''} disabled={scopeOff}
                            style={{ ...sheetInput, width: 260 }} aria-label={`${catalog.modules[mk].label}: which records may they change`}
                            onChange={(e) => setDataScopes((s) => {
                              const next = { ...s }
                              if (e.target.value) next[editKey] = e.target.value
                              else delete next[editKey]
                              return next
                            })}>
                            <option value="">{`Default (${scopeLabels[editDefault] || editDefault})`}</option>
                            {editChoices.map((lv) => <option key={lv} value={lv}>{scopeLabels[lv] || lv}</option>)}
                          </Select>
                        </div>
                        {!dataScopes[mk] && defaultScope !== 'organization' && (
                          <span data-tour="org-role-scope-default" style={{ fontSize: 11.5, color: '#92400e', background: 'rgba(217,119,6,0.08)', border: '1px solid rgba(217,119,6,0.25)', borderRadius: 8, padding: '4px 8px', alignSelf: 'flex-start' }}>
                            Records: {scopeLabels[defaultScope] || defaultScope} (default) — users will {defaultScopeWords}. Set Data access to widen.
                          </span>
                        )}
                      </div>
                    )
                  })}
                </div>
              )}
            </SheetSection>
          </div>
        )}

        {!picked && view === 'Notifications' && catalog && (
          <div>
            <SheetSection icon="send" title="Notifications">
              <p style={{ ...sheetHint, margin: '0 0 12px' }}>
                Pick the events this role&apos;s members are told about, and how (portal bell, email, Microsoft Teams). A member only
                gets an event for a record they can open — they need the permission shown under the event and data access to that
                record — and nobody is notified of what they did themselves. The people named in each module&apos;s own
                Settings › Notifications still get those notices too.
              </p>
              {eventError ? <p style={{ fontSize: 13, color: '#b91c1c', margin: 0 }}>{eventError}</p> : eventCatalog
                ? <RoleNotificationsEditor catalog={eventCatalog} registry={catalog} permissions={permissions} value={notifyEvents} onChange={setNotifyEvents} readOnly={locked || !canFeature('organization', 'roles', 'notifications', 'edit')} />
                : <p style={{ fontSize: 13, color: SHEET.MUTED, margin: 0 }}>Loading the event list…</p>}
            </SheetSection>
          </div>
        )}

        {!picked && view === 'Approves in' && role && (
          <div data-tour="org-role-approves-in">
            <SheetSection icon="flag" title="Approves in">
              <p style={{ ...sheetHint, margin: '0 0 12px' }}>
                The approval stages this role&apos;s holders take part in. Read-only — approvals are set up per document in
                Organization › Approval Workflows, which is the only place that decides who approves.
              </p>
              <ApprovesInPanel rows={approvesIn} error={approvesErr} empty="This role isn't an approver in any workflow." />
            </SheetSection>
          </div>
        )}

        {view === 'Users' && (role || isNew) && (
          <div data-tour="org-role-users">
            <SheetSection icon="users" title="Who holds this role">
              {(isNew ? isDefault : role?.is_default) ? (
                <p style={{ fontSize: 13, color: SHEET.BODY, margin: 0 }}>This role applies to every user automatically — untick “Applies to everyone”{isNew ? '' : ' and save'} to assign it to specific people instead.</p>
              ) : (
                <>
                  {isNew && <p style={{ ...sheetHint, margin: '0 0 10px' }}>The people you add here get the role when you click Create Role.</p>}
                  {canEditMembers && (
                    <div ref={memberAnchorRef} style={{ maxWidth: 420, marginBottom: 14 }}>
                      <input value={memberSearch} onChange={(e) => setMemberSearch(e.target.value)} placeholder="Add a user — type a name or email…" style={sheetInput} />
                      <AnchoredPopover anchorRef={memberAnchorRef} open={candidates.length > 0} style={{ border: `1px solid ${SHEET.LINE}` }}>
                          {candidates.map((u) => (
                            <button key={u.id} type="button" onClick={() => { setMemberIds((ids) => [...ids, u.id]); setMemberSearch('') }}
                              style={{ display: 'block', width: '100%', textAlign: 'left', padding: '8px 12px', border: 'none', background: 'none', cursor: 'pointer', fontSize: 13, color: SHEET.BODY }}>
                              {u.name} <span style={{ color: SHEET.MUTED, fontSize: 11.5 }}>{u.email}{u.department ? ` · ${u.department}` : ''}</span>
                            </button>
                          ))}
                      </AnchoredPopover>
                    </div>
                  )}
                  {members.length === 0 && <p style={{ fontSize: 13, color: SHEET.MUTED }}>Nobody holds this role yet.</p>}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                    {members.map((u) => (
                      <div key={u.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 12px', borderRadius: 10, border: `1px solid ${SHEET.LINE}`, background: '#fff' }}>
                        <span style={{ fontSize: 13, color: SHEET.INK, cursor: 'pointer' }} onClick={() => router.push(recordPath('/dashboard/users', u))}>
                          {u.name} <span style={{ color: SHEET.MUTED, fontSize: 11.5 }}>{u.email}{u.department ? ` · ${u.department}` : ''}</span>
                        </span>
                        {canEditMembers && (
                          <button type="button" onClick={() => setMemberIds((ids) => ids.filter((x) => x !== u.id))} style={{ fontSize: 11.5, fontWeight: 600, color: '#b91c1c', background: 'none', border: 'none', cursor: 'pointer' }}>Remove</button>
                        )}
                      </div>
                    ))}
                  </div>
                </>
              )}
            </SheetSection>
          </div>
        )}
      </div>
    </FormPage>
  )
}

/** JSON with object keys sorted, so two equal settings compare equal whatever order the keys were added in. */
function stableJson(v: unknown): string {
  const norm = (x: unknown): unknown => Array.isArray(x) ? x.map(norm)
    : x && typeof x === 'object' ? Object.fromEntries(Object.keys(x as Record<string, unknown>).sort().map((k) => [k, norm((x as Record<string, unknown>)[k])]))
      : x
  return JSON.stringify(norm(v))
}
