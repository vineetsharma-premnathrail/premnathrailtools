'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { rndApi } from '@/lib/api'
import { formatDate, formatDateTime } from '@/lib/format'
import { TEXT } from '@/lib/theme'
import RndNav from '@/components/rnd/RndNav'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import { useRecordId } from '@/lib/recordRef'
import RndRequestBlock from '@/components/crm/RndRequestBlock'
import RequirementTasksTab from '@/components/rnd/RequirementTasksTab'
import RndProjectHistory from '@/components/rnd/RndProjectHistory'
import RequirementDocumentsTab from '@/components/rnd/RequirementDocumentsTab'
import RequirementTechnicalOffersTab from '@/components/rnd/RequirementTechnicalOffersTab'
import RequirementReviewBar from '@/components/rnd/RequirementReviewBar'
import RequirementRevisionList from '@/components/rnd/RequirementRevisionList'
import RequirementLinkedProjects from '@/components/rnd/RequirementLinkedProjects'
import ReasonSheet from '@/components/shared/ReasonSheet'
import { rndRecordActionsApi } from '@/lib/rndRecordActionsApi'
import { secondaryBtnStyle, primaryBtnStyle, pillStyle, DetailCard, DetailGroup, DetailRow } from '@/components/shared/ui'
import { SheetIcon } from '@/components/shared/FormSheet'
import { rndRequestBadge, RndRequestCloseSheet, openQuery, daysSince, QUERY_CHANNEL_LABEL } from '@/components/crm/RndRequestBlock'
import { extractErrorMessages } from '@/lib/validation'
import { useCan } from '@/lib/permissions'
import { RecordLink, safeHref } from '@/components/crm/RecordLink'
import { priorityLabel } from '@/lib/priority'
import { REVISION_STATUS_LABEL, type RndRequirementDetailV2 } from '@/types/rndIntake'

// Requirement · Tasks · Technical Offers · Documents · Timeline (Timeline was History; its role grant key is still "history").
const TABS = ['Requirement', 'Tasks', 'Technical Offers', 'Documents', 'Timeline'] as const
type Tab = typeof TABS[number]

// Sub-tab → its R&D › Requirements feature (Organization › Role & Permissions).
const TAB_FEATURE: Partial<Record<Tab, string>> = { Tasks: 'tasks', Timeline: 'history', 'Technical Offers': 'technical_offers', Documents: 'documents' }
// ?tab= deep links (notifications, R&D Tasks rows). Old links (milestones, discussion, access, departments) land on the nearest tab.
const TAB_PARAMS: Record<string, Tab> = {
  tasks: 'Tasks', milestones: 'Tasks', departments: 'Requirement', discussion: 'Requirement', access: 'Requirement',
  documents: 'Documents', 'technical-offers': 'Technical Offers', history: 'Timeline', timeline: 'Timeline',
}

// An explicit ?tab= deep link (e.g. from a notification) always wins over the auto-jump.
const hasTabParam = () => typeof window !== 'undefined' && !!TAB_PARAMS[new URLSearchParams(window.location.search).get('tab') || '']

export default function RndRequirementDetailPage() {
  const { isAuthorized, isLoading, user } = useRequireApp('rnd')
  const { can, canFeature } = useCan()
  // Role-level gates (R&D › Requirements features) on top of the per-requirement access.
  const see = (feature: string) => canFeature('rnd', 'requirements', feature, 'view')
  const router = useRouter()
  const params = useParams<{ source: string; id: string }>()
  const source = params.source === 'tender' ? 'tender' : 'inquiry'
  const { id: resolvedId, error: linkError } = useRecordId(params.id)
  const id = resolvedId ?? 0

  const [data, setData] = useState<RndRequirementDetailV2 | null>(null)
  const [error, setError] = useState<string | string[]>('')
  const [closeOpen, setCloseOpen] = useState(false)
  const [docError, setDocError] = useState<string | string[]>('')
  // Admin override: reopen a request R&D closed without a response (2026-12-10).
  const [reopenOpen, setReopenOpen] = useState(false)
  // ?tab=tasks|documents|technical-offers|timeline (e.g. from a notification) opens that tab.
  const [tab, setTab] = useState<Tab>(() => (typeof window !== 'undefined' && TAB_PARAMS[new URLSearchParams(window.location.search).get('tab') || '']) || 'Requirement')

  const load = (openMovementIfMine = false) => {
    rndApi.getRequirement(source, id)
      .then((d) => {
        setData(d)
        // An open request for me (or the whole R&D team) → land straight on the answer form.
        const latest = d.movements[d.movements.length - 1]?.rnd_request
        if (openMovementIfMine && !hasTabParam() && latest?.status === 'open' && (latest.assigned_to_id == null ? d.my_access.respond : latest.assigned_to_id === user?.id)) setTab('Requirement')
      })
      .catch((err) => setError(extractErrorMessages(err, 'Failed to load this requirement.')))
  }

  useEffect(() => {
    if (!isAuthorized || !id) return
    load(true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthorized, source, id])

  if (isLoading || !isAuthorized) return null
  if (linkError) return (<div><RndNav /><InvalidRecordLink message={linkError} listHref="/dashboard/rnd/requirements" listLabel="Back to requirements" /></div>)

  const back = <button data-tour="rnd-reqd-back-btn" onClick={() => router.push('/dashboard/rnd/requirements')} type="button" style={secondaryBtnStyle}>← Back</button>

  if (error && !data) {
    return (
      <div>
        <RndNav />
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, flexWrap: 'wrap' }}>
          <p style={{ fontSize: 13, color: '#b91c1c', margin: 0, maxWidth: 640 }}>{Array.isArray(error) ? error.join(' ') : error}</p>
          {back}
        </div>
      </div>
    )
  }
  if (!data) return <div><RndNav /><p style={{ fontSize: 13, color: TEXT.muted }}>Loading…</p></div>

  const intake = data.intake
  const accepted = !intake || intake.status === 'accepted'
  // Respond, new tasks and offer uploads wait for R&D to accept the latest revision (server-enforced too).
  const acceptFirst = intake && !accepted ? `Accept the requirement first (${intake.revision_code} is ${REVISION_STATUS_LABEL[intake.status].toLowerCase()}).` : ''
  const currentReq = data.movements[data.movements.length - 1]?.rnd_request ?? null
  const canRespond = data.my_access.respond && canFeature('rnd', 'requirements', 'crm_request', 'submit')
  // The answer form: the head / Respond-right holders for team requests, the named engineer for older assigned ones.
  const canAnswerCrm = canFeature('rnd', 'requirements', 'crm_request', 'submit') && (data.my_access.respond || (currentReq?.assigned_to_id != null && currentReq.assigned_to_id === user?.id))
  const visibleTabs = TABS.filter((t) => !TAB_FEATURE[t] || see(TAB_FEATURE[t] as string))
  const shownTab = visibleTabs.includes(tab) ? tab : 'Requirement'
  const docAccess = {
    ...data.my_access,
    upload: data.my_access.upload && canFeature('rnd', 'requirements', 'documents', 'create'),
    download: data.my_access.download && canFeature('rnd', 'requirements', 'documents', 'export'),
  }
  const taskGates = {
    tasks: {
      create: canFeature('rnd', 'requirements', 'tasks', 'create'), edit: canFeature('rnd', 'requirements', 'tasks', 'edit'),
      approve: canFeature('rnd', 'requirements', 'tasks', 'approve'), cancel: canFeature('rnd', 'requirements', 'tasks', 'cancel'),
    },
  }

  return (
    <div>
      <RndNav />

      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 16, marginBottom: 16, flexWrap: 'wrap' }}>
        <div data-tour="rnd-reqd-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4, flexWrap: 'wrap' }}>
            <span style={{ fontSize: 12, fontWeight: 600, color: '#FF7A45' }}>{intake?.rd_number || data.offer_number}</span>
            {/* Sends before 2026-10-30 carried a separate TOR number; newer ones are known by the R&D ID itself. */}
            {intake && data.offer_number && !data.offer_number.startsWith(intake.rd_number) && (<><span style={{ fontSize: 11, color: '#d6d3d1' }}>·</span><span style={{ fontSize: 11, fontWeight: 600, color: TEXT.muted }}>{data.offer_number}</span></>)}
            <span style={{ fontSize: 11, color: '#d6d3d1' }}>·</span>
            <span style={{ fontSize: 11, fontWeight: 600, color: TEXT.muted }}>{data.source === 'inquiry' ? 'Inquiry' : 'Tender'}{' '}
              <RecordLink href={can('crm', 'inquiries_tenders', 'view') ? safeHref('/dashboard/crm/inquiries', data, 'record_id', { type: data.source }) : null} style={{ color: TEXT.muted }} title={`Open the ${data.source} in CRM`}>{data.universal_id}</RecordLink>
            </span>
          </div>
          <h1 style={{ fontSize: 20, fontWeight: 700, color: TEXT.heading, margin: 0 }}>{data.title}</h1>
          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '4px 0 0' }}>
            {data.organization.name || 'Unknown customer'} · last sent {formatDateTime(data.last_sent_at)}
          </p>
        </div>
        {back}
      </div>

      {intake && (
        <RequirementReviewBar source={data.source} recordId={data.record_id} intake={intake} revisions={data.revisions} canReview={!!data.my_access.can_review} onChanged={() => load()} changes={data.movements[data.movements.length - 1]?.changes} />
      )}

      {currentReq && (() => {
        const badge = rndRequestBadge(currentReq)
        const team = currentReq.assigned_to_id == null
        // Team requests: whoever has the Respond right (head, or granted in Access).
        const mine = team ? canRespond : currentReq.assigned_to_id === user?.id
        // Days to the due date (negative = overdue), for the "due in / overdue" note.
        const today = new Date(); today.setHours(0, 0, 0, 0)
        const daysLeft = Math.round((new Date(currentReq.due_date + 'T00:00:00').getTime() - today.getTime()) / 86400000)
        const open = currentReq.status === 'open'
        const closed = currentReq.status === 'closed'
        // R&D asked BD for details: R&D's clock is paused until BD replies (never overdue meanwhile).
        const waitingBd = open && currentReq.waiting_on === 'bd'
        const pending = waitingBd ? openQuery(currentReq) : null
        const waitDays = daysSince(pending?.asked_at)
        const lastQ = (currentReq.queries || [])[(currentReq.queries || []).length - 1]
        const bdReplied = open && !waitingBd && lastQ?.answered_side === 'bd' ? lastQ : null
        const title = closed ? 'Closed by R&D — no response needed'
          : !open ? 'Response sent to CRM'
          : waitingBd ? 'Waiting for BD to send the details'
          : acceptFirst ? 'Waiting for R&D to accept this requirement'
          : mine ? 'CRM is waiting for your response'
          : team ? 'Waiting for the R&D head to respond'
          : `Waiting for ${currentReq.assigned_to || 'the assigned engineer'} to respond`
        const dueNote = !open || waitingBd ? null
          : daysLeft < 0 ? `${-daysLeft} day${daysLeft === -1 ? '' : 's'} overdue`
          : daysLeft === 0 ? 'due today'
          : `${daysLeft} day${daysLeft === 1 ? '' : 's'} left`
        return (
          <div data-tour="rnd-req-assignment" style={{
            display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 16, flexWrap: 'wrap',
            padding: '12px 16px', marginBottom: 16, borderRadius: 12, background: '#fff',
            border: '1px solid rgba(15,23,42,0.08)', borderLeft: `4px solid ${badge.hex}`, boxShadow: '0 2px 8px rgba(15,23,42,0.05)',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, minWidth: 0 }}>
              <span style={{ width: 36, height: 36, borderRadius: 10, flex: 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', background: `${badge.hex}14`, color: badge.hex }}>
                <SheetIcon name={open ? 'send' : 'check'} size={18} />
              </span>
              <div style={{ minWidth: 0 }}>
                <p style={{ margin: 0, fontSize: 14, fontWeight: 700, color: TEXT.heading }}>{title}</p>
                {waitingBd && (
                  <p style={{ margin: '2px 0 0', fontSize: 12.5, color: TEXT.muted }}>
                    R&amp;D asked on <strong style={{ color: TEXT.body }}>{formatDate(pending?.asked_at)}</strong> · waiting {waitDays} day{waitDays === 1 ? '' : 's'}
                    {pending?.remarks ? <> · &ldquo;{pending.remarks.length > 90 ? `${pending.remarks.slice(0, 90)}…` : pending.remarks}&rdquo;</> : null}
                  </p>
                )}
                <p style={{ margin: '2px 0 0', fontSize: 12.5, color: TEXT.muted }}>
                  {currentReq.requested_by ? <>Requested by <strong style={{ color: TEXT.body }}>{currentReq.requested_by}</strong> · </> : null}
                  {waitingBd
                    ? <>Due date <strong style={{ color: '#6d28d9' }}>paused</strong> until BD replies (was {formatDate(currentReq.due_date)})</>
                    : <>Due <strong style={{ color: TEXT.body }}>{formatDate(currentReq.due_date)}</strong></>}
                  {dueNote && <span style={{ color: daysLeft < 0 ? '#DC2626' : daysLeft <= 1 ? '#D97706' : TEXT.muted, fontWeight: daysLeft <= 1 ? 600 : 400 }}> ({dueNote})</span>}
                </p>
                {bdReplied && (
                  <p data-tour="rnd-reqd-bd-replied" style={{ margin: '2px 0 0', fontSize: 12.5, color: '#15803d' }}>
                    BD replied on <strong>{formatDate(bdReplied.answered_at)}</strong>{bdReplied.answer_channel ? <> by {QUERY_CHANNEL_LABEL[bdReplied.answer_channel] || bdReplied.answer_channel}</> : null}
                    {bdReplied.due_date_after ? <> · new due <strong>{formatDate(bdReplied.due_date_after)}</strong></> : null}
                  </p>
                )}
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
              <span style={pillStyle(badge.hex)}>{badge.label}</span>
              {closed && user?.role === 'admin' && (
                <button data-tour="rnd-reqd-reopen-btn" type="button" onClick={() => setReopenOpen(true)} style={secondaryBtnStyle}
                  title="Closed requests are locked — BD normally sends the requirement again. As an admin you can reopen it, with a reason.">
                  Reopen (admin)
                </button>
              )}
              {mine && open && see('crm_request') && (
                acceptFirst ? (
                  <button data-tour="rnd-reqd-respond-btn" type="button" disabled title={acceptFirst} style={{ ...primaryBtnStyle, opacity: 0.5, cursor: 'not-allowed' }}>
                    <SheetIcon name="send" size={15} />Respond to CRM
                  </button>
                ) : (
                  <RndRequestBlock
                    request={currentReq}
                    canRespond={canAnswerCrm}
                    onOpenDoc={() => {}}
                    onResponded={() => load()}
                    buttonOnly
                    renderButton={(openForm) => (
                      <button data-tour="rnd-reqd-respond-btn" type="button" onClick={openForm} style={primaryBtnStyle}>
                        <SheetIcon name="send" size={15} />Respond to CRM
                      </button>
                    )}
                  />
                )
              )}
              {mine && open && see('crm_request') && (
                <>
                  <button data-tour="rnd-reqd-close-btn" type="button" onClick={() => setCloseOpen(true)}
                    disabled={!!acceptFirst && !data.my_access.can_review}
                    title={acceptFirst && !data.my_access.can_review ? 'Only the R&D head can close a requirement before it is accepted.' : 'Close this requirement without a response — R&D has nothing to share.'}
                    style={{ ...secondaryBtnStyle, ...(acceptFirst && !data.my_access.can_review ? { opacity: 0.5, cursor: 'not-allowed' } : {}) }}>
                    <SheetIcon name="check" size={15} />Close without response
                  </button>
                  <RndRequestCloseSheet request={currentReq} open={closeOpen} onClose={() => setCloseOpen(false)} onClosed={() => { setCloseOpen(false); load() }} />
                </>
              )}
            </div>
          </div>
        )
      })()}

      {currentReq && (currentReq.queries || []).length > 0 && (
        <div data-tour="rnd-reqd-qa-thread" style={{ padding: '4px 16px 14px', marginBottom: 16, borderRadius: 12, background: '#fff', border: '1px solid rgba(15,23,42,0.08)', boxShadow: '0 2px 8px rgba(15,23,42,0.05)' }}>
          <p style={{ margin: '12px 0 0', fontSize: 13, fontWeight: 700, color: TEXT.heading }}>Questions to BD</p>
          {docError && <p style={{ margin: '6px 0 0', fontSize: 12.5, color: '#b91c1c' }}>{Array.isArray(docError) ? docError.join(' ') : docError}</p>}
          <RndRequestBlock
            request={currentReq}
            threadOnly
            onOpenDoc={async (doc) => {
              setDocError('')
              try { await rndApi.openWorkDocument(doc) } catch (err) { setDocError(extractErrorMessages(err, `Could not open "${doc.name}". It may have been deleted from the Documents tab or SharePoint.`)) }
            }}
          />
        </div>
      )}

      {data.edited_after_send && (
        <div data-tour="rnd-reqd-edited" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(234,88,12,0.08)', border: '1px solid rgba(234,88,12,0.25)', color: '#9a3412', fontSize: 12.5 }}>
          CRM has edited this requirement since it was last sent to R&amp;D. The Requirement tab shows the <strong>current</strong> CRM values.
          Ask the BD owner{data.bd_owner ? ` (${data.bd_owner})` : ''} to re-send if the changes affect the offer.
        </div>
      )}

      <div className="hide-scrollbar" style={{ display: 'flex', gap: 4, marginBottom: 16, padding: 4, borderRadius: 999, background: 'rgba(0,0,0,0.05)', overflowX: 'auto', width: 'fit-content', maxWidth: '100%' }}>
        {visibleTabs.map((t) => (
          // ui-audit-ignore-next-line custom-button — page tab bar (navigation between tabs, not an action button)
          <button
            key={t}
            onClick={() => setTab(t)}
            data-tour={`rnd-req-tab-${t}`}
            style={{
              padding: '9px 16px', border: 'none', borderRadius: 999, whiteSpace: 'nowrap',
              background: shownTab === t ? '#fff' : 'transparent', boxShadow: shownTab === t ? '0 2px 8px rgba(0,0,0,0.1)' : 'none',
              color: shownTab === t ? '#FF7A45' : '#78716c', fontWeight: 600, fontSize: 13, cursor: 'pointer',
            }}
          >
            {t}
          </button>
        ))}
      </div>

      {shownTab === 'Requirement' && (see('customer') || see('crm_info') || see('product_requirement')) && (
        // One card, every detail as label–value rows (same layout as R&D › Project › Overview).
        <DetailCard>
          {see('product_requirement') && <div data-tour="rnd-reqd-requirement">
            <DetailGroup title={data.source === 'inquiry' ? 'Product Requirement' : 'Tender Details'}>
              {data.requirement.length === 0
                ? <DetailRow label="Details">{null}</DetailRow>
                : data.requirement.map((f) => <DetailRow key={f.label} label={f.label}>{f.value}</DetailRow>)}
            </DetailGroup>
          </div>}
          {see('customer') && <div data-tour="rnd-reqd-customer">
            <DetailGroup title="Customer" last={!data.contact && !see('crm_info')}>
              <DetailRow label="Organization">{data.organization.name}</DetailRow>
              <DetailRow label="Type">{data.organization.type}</DetailRow>
              <DetailRow label="City / State">{[data.organization.city, data.organization.state].filter(Boolean).join(', ')}</DetailRow>
            </DetailGroup>
            {data.contact && (
              <DetailGroup title="Contact Person" last={!see('crm_info')}>
                <DetailRow label="Name">{data.contact.name}</DetailRow>
                <DetailRow label="Designation">{data.contact.designation}</DetailRow>
                <DetailRow label="Department">{data.contact.department}</DetailRow>
                <DetailRow label="Mobile">{data.contact.mobile}</DetailRow>
                <DetailRow label="Email">{data.contact.email}</DetailRow>
              </DetailGroup>
            )}
          </div>}
          {see('crm_info') && <div data-tour="rnd-reqd-crm">
            <DetailGroup title="From CRM" last={data.revisions.length === 0}>
              <DetailRow label="BD Owner">{data.bd_owner}</DetailRow>
              <DetailRow label="CRM Status">{data.crm_status}</DetailRow>
              <DetailRow label="Priority">{data.priority ? priorityLabel(data.priority) : null}</DetailRow>
              <DetailRow label="Last sent to R&D">{data.last_sent_at ? formatDateTime(data.last_sent_at) : null}</DetailRow>
            </DetailGroup>
          </div>}
          {data.revisions.length > 0 && <div data-tour="rnd-reqd-revision-list">
            <RequirementRevisionList source={data.source} recordId={data.record_id} revisions={data.revisions} />
          </div>}
        </DetailCard>
      )}

      {shownTab === 'Requirement' && (
        <RequirementLinkedProjects source={data.source} recordId={data.record_id} isHead={!!data.my_access.is_head} />
      )}

      <ReasonSheet
        open={reopenOpen && !!currentReq}
        title={`Reopen ${currentReq?.offer_number || 'this request'} (admin)?`}
        message="R&D closed it without a response. Reopening puts it back to waiting for R&D's response, and BD's requester is told. The reason is recorded in the audit log."
        label="Reason for admin override"
        placeholder="e.g. Closed by mistake — the customer needs a deviation study"
        requireValue
        danger={false}
        confirmLabel="Reopen"
        busyLabel="Reopening…"
        onCancel={() => setReopenOpen(false)}
        onConfirm={async (reason) => {
          if (!currentReq) return
          if (reason.length < 10) return 'Write the reason in at least 10 characters — it is recorded in the audit log.'
          await rndRecordActionsApi.adminReopenRequest(currentReq.id, reason)
          setReopenOpen(false)
          load()
        }}
      />

      {shownTab === 'Tasks' && user && (
        <div data-tour="rnd-req-tasks-tab">
          <RequirementTasksTab source={data.source} recordId={data.record_id} userId={user.id} access={data.my_access} gates={taskGates} createDisabledHint={acceptFirst || undefined} />
        </div>
      )}
      {shownTab === 'Technical Offers' && <RequirementTechnicalOffersTab source={data.source} recordId={data.record_id} access={data.my_access} acceptedHint={acceptFirst || undefined} />}
      {shownTab === 'Documents' && <RequirementDocumentsTab source={data.source} recordId={data.record_id} access={docAccess} />}
      {shownTab === 'Timeline' && (
        <RndProjectHistory
          key={`${data.source}-${data.record_id}-${intake?.status || ''}-${intake?.current_revision ?? 0}`}
          projectId={`${data.source}-${data.record_id}`}
          load={() => rndApi.requirementHistory(data.source, data.record_id)}
          tour="rnd-req-history"
          errorText="Could not load the timeline. Refresh the page; if it keeps failing, check you can still open this requirement."
        />
      )}

    </div>
  )
}
