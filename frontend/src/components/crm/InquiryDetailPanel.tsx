'use client'

import Select from '@/components/shared/Select'
import { useEffect, useMemo, useRef, useState, Fragment, ReactNode } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { useAuth } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import { activityChangeable, inquiryChangeable, tenderChangeable, quotationChangeable } from '@/components/crm/changeRights'
import { useVisibility } from '@/lib/visibility'
import { normalizePriority } from '@/lib/priority'
import { VisSection } from '@/lib/visibilityComponents'
import { sampleContact, sampleInquiries, sampleOrganizations } from '@/lib/crmPreviewSamples'
import { crmApi } from '@/lib/api'
import { recordVisit } from '@/lib/crmShortcuts'
import { formatDate, formatDateTime } from '@/lib/format'
import { Inquiry, Tender, Organization, OrgContact, QuotationItem, QuotationLineItem, CrmActivity, CrmDocument, CrmStageLogEntry, RndRequestAssignment, CrmQuotationProduct, CrmQuotationApplication, CrmQuotationLookup, RequirementMovement } from '@/types'
import type { CrmOfferV2, CrmRndRequirement } from '@/types/rndIntake'
import SearchableSelect from '@/components/erp/SearchableSelect'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { FormSheet, SheetSection, SheetIcon, Req, SHEET, sheetBtn, sheetInput, sheetLabel, SheetError } from '@/components/shared/FormSheet'
import CrmDocumentFolder, { DocumentSearch } from '@/components/crm/CrmDocumentFolder'
import DateField from '@/components/erp/DateField'
import InquiryForm from '@/components/crm/InquiryForm'
import ActivityForm from '@/components/crm/ActivityForm'
import RichTextEditor, { RichText, stripHtml } from '@/components/RichTextEditor'
import ActivityViewDialog from '@/components/crm/ActivityViewDialog'
import MomExportDialog from '@/components/crm/MomExportDialog'
import TechnicalOfferPickerDialog from '@/components/crm/TechnicalOfferPickerDialog'
import RndIntakeCard from '@/components/crm/RndIntakeCard'
import { RndWaitingBanner, latestRndRequest, openBdQuestion, sentToRndBefore, requirementLockedBySend } from '@/components/crm/RequirementMovementTab'
import RndReplySheet from '@/components/crm/RndReplySheet'
import ChangeRequirementSheet from '@/components/crm/ChangeRequirementSheet'
import BdTechnicalOffers from '@/components/crm/BdTechnicalOffers'
import ManagedDocumentPanel from '@/components/shared/ManagedDocumentPanel'
import QuotationStatusBar from '@/components/crm/QuotationStatusBar'
import LostReasonDialog, { LOST_STATUS } from '@/components/crm/LostReasonDialog'
import { inquiryStatusOptions, inquiryStatusColor, priorityOptions, priorityLabel, QUOTE_CONDITIONS, FOLLOW_UP_STATUSES } from '@/components/crm/constants'
import { inputStyle, primaryBtnStyle, secondaryBtnStyle, dangerBtnStyle, ActivityPhotos, RevisionSelector, SpecDetailRow, SpecRevision, ComboBox, handleEnterAsTab, smallDangerBtnStyle, smallSecondaryBtnStyle, AnchoredMenu } from '@/components/crm/ui'
import MessageDialog from '@/components/erp/MessageDialog'
import ReasonSheet from '@/components/shared/ReasonSheet'
import { crmRecordActionsApi } from '@/lib/crmRecordActionsApi'
import { extractErrorMessages } from '@/lib/validation'
import { refOf } from '@/lib/recordRef'
import { segmentBtnStyle, RowCount, Pill, pillStyle, DetailCard, DetailSummary, DetailGroup, DetailRow } from '@/components/shared/ui'

// ?tab=quotations (quotation approval link) opens the Quotations tab; ?tab=technical-offers the Technical Offers tab
// (an older ?tab=discussion link lands on Info — there is no Discussion any more).
const tabFromUrl = (): 'Info' | 'Quotations' | 'Technical Offers' => {
  const t = typeof window !== 'undefined' ? new URLSearchParams(window.location.search).get('tab') : null
  return t === 'quotations' ? 'Quotations' : t === 'technical-offers' ? 'Technical Offers' : 'Info'
}

const TABS = ['Info', 'Documents', 'Technical Offers', 'Quotations', 'Follow Ups', 'Timeline'] as const
// Role-wise visibility section of each sub-tab (core/features/crm.py); 'Info' always shows.
const TAB_SECTION: Partial<Record<typeof TABS[number], string>> = { 'Quotations': 'inq_detail_quotations', 'Technical Offers': 'inq_detail_technical_offers', 'Documents': 'inq_detail_documents', 'Follow Ups': 'inq_detail_followups', 'Timeline': 'inq_detail_timeline' }

export default function InquiryDetailPanel({ inquiryId, onDeleted }: { inquiryId: number; onDeleted?: () => void }) {
  const { user } = useAuth()
  const { can, canDelete, canFeature } = useCan()
  // Role-wise visibility (Organization › Role & Permissions › CRM › Inquiries & Tenders › Visibility › Inquiry page):
  // optional blocks and sub-tabs a role hides. In the Role editor's preview (vis.preview) the page draws a sample
  // inquiry, loads nothing and offers no action.
  const vis = useVisibility('crm:inquiries_tenders')
  // Inquiry › Quotations is its own feature (Organization › Roles › CRM › Inquiries & Tenders › features).
  const seeQuotations = canFeature('crm', 'inquiries_tenders', 'quotations', 'view') && (vis.preview || vis.showSection('inq_detail_quotations'))
  // The other sub-tabs / actions are features too (core/features/crm.py); visibility then hides a tab on screen.
  const seeTab = (t: typeof TABS[number]) => (vis.preview || !TAB_SECTION[t] || vis.showSection(TAB_SECTION[t]!)) && (t === 'Info'
    || (t === 'Quotations' && seeQuotations)
    || (t === 'Technical Offers' && canFeature('crm', 'inquiries_tenders', 'technical_offer', 'view'))
    || (t === 'Documents' && canFeature('crm', 'inquiries_tenders', 'documents', 'view'))
    || (t === 'Follow Ups' && canFeature('crm', 'inquiries_tenders', 'followups', 'view'))
    || (t === 'Timeline' && canFeature('crm', 'inquiries_tenders', 'timeline', 'view')))
  const canSendTor = canFeature('crm', 'inquiries_tenders', 'send_tor', 'create') && !vis.preview
  const router = useRouter()
  const searchParams = useSearchParams()
  const backParam = searchParams.get('back')
  const backHref = backParam && backParam.startsWith('/dashboard/') ? backParam : '/dashboard/crm/inquiries'

  const [inquiry, setInquiry] = useState<Inquiry | null>(vis.preview ? sampleInquiries[0] : null)
  const [org, setOrg] = useState<Organization | null>(vis.preview ? sampleOrganizations[0] : null)
  const [contact, setContact] = useState<OrgContact | null>(vis.preview ? sampleContact : null)
  const [loading, setLoading] = useState(!vis.preview)
  const [error, setError] = useState<string | string[]>('')
  const [tab, setTab] = useState<typeof TABS[number]>(tabFromUrl)
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)
  const [lostStatusPending, setLostStatusPending] = useState(false)
  const [changingLostReason, setChangingLostReason] = useState(false)
  // A status that closes the inquiry is confirmed first (one click on the dropdown used to save it at once).
  const [pendingStatus, setPendingStatus] = useState<string | null>(null)
  const [showAdminDelete, setShowAdminDelete] = useState(false)
  const [notice, setNotice] = useState('')
  const [editing, setEditing] = useState(false)
  const [revisions, setRevisions] = useState<SpecRevision[]>([])
  const [selectedRevId, setSelectedRevId] = useState<number | null>(null)
  const [sendingTOR, setSendingTOR] = useState(false)
  const [torError, setTorError] = useState<string | string[]>('')
  const [showTorPicker, setShowTorPicker] = useState(false)
  // R&D ID, revision and review state of the requirement sent to R&D (null = never sent / not visible to me).
  const [rnd, setRnd] = useState<CrmRndRequirement | null>(null)
  const loadRnd = () => crmApi.getRndRequirement('inquiry', inquiryId).then(setRnd).catch(() => setRnd(null))
  // Every send with its R&D request: shows whether R&D waits on BD, and whether the requirement was sent (locked in Edit).
  const [moves, setMoves] = useState<RequirementMovement[] | null>(null)
  const loadMoves = () => crmApi.getInquiryRequirementMovements(inquiryId).then(setMoves).catch(() => setMoves(null))
  const [showReply, setShowReply] = useState(false)
  const [showChange, setShowChange] = useState(false)

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await crmApi.getInquiry(inquiryId)
      setInquiry(data)
      recordVisit({ kind: 'inquiry', id: data.id, ref: refOf(data), title: data.universal_id, sub: data.product || data.current_stage })
      crmApi.getOrganization(data.org_id).then((o: Organization) => {
        setOrg(o)
        recordVisit({ kind: 'inquiry', id: data.id, ref: refOf(data), title: data.universal_id, sub: [o.name, data.product].filter(Boolean).join(' · ') })
      }).catch(() => {})
      if (data.org_contact_id) {
        crmApi.listOrgContacts(data.org_id).then((contacts: OrgContact[]) => {
          setContact(contacts.find((c) => c.id === data.org_contact_id) || null)
        }).catch(() => {})
      } else {
        setContact(null)
      }
      crmApi.getInquirySpecRevisions(inquiryId, true).then(setRevisions).catch(() => setRevisions([]))
      loadRnd()
      loadMoves()
    } catch (err) {
      setError(extractErrorMessages(err, 'Inquiry not found.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    // Deferred so the effect itself sets no state.
    if (inquiryId && !vis.preview) Promise.resolve().then(() => { setTab(tabFromUrl()); setEditing(false); load() })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [inquiryId])

  // Inquiries & Tenders › Edit tick AND the inquiry inside the role's CRM Edit scope (Role › Data access › Edit;
  // default = its creator, BD owner and sales engineer) — the backend's ensure_can_change.
  const changeable = inquiryChangeable(user, inquiry) && !vis.preview
  const canModify = changeable && can('crm', 'inquiries_tenders', 'edit')
  const canEditRecord = canModify
  const canDeleteRecord = !!inquiry && canDelete('crm', 'inquiries_tenders', inquiry.created_by_id ?? null) && !vis.preview
  const isAdmin = user?.role === 'admin'

  const patch = async (payload: Record<string, unknown>) => {
    if (!inquiry) return
    try {
      setInquiry(await crmApi.updateInquiry(inquiry.id, payload))
      crmApi.getInquirySpecRevisions(inquiry.id, true).then(setRevisions).catch(() => {})
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the change to this inquiry — reload the page and try again; if it keeps failing, check your connection.'))
    }
  }

  // Status/Priority are quick lead-info toggles, not a requirement change — keep
  // updated_at as it was so they don't re-arm the "Send Technical Requirement"
  // button (that button only cares about the requirement details changing).
  const patchLeadInfo = async (payload: Record<string, unknown>, savedText?: string) => {
    if (!inquiry) return
    try {
      const prevUpdatedAt = inquiry.updated_at
      const updated = await crmApi.updateInquiry(inquiry.id, payload)
      setInquiry({ ...updated, updated_at: prevUpdatedAt })
      if (savedText) { setNotice(savedText); setTimeout(() => setNotice(''), 3000) }
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not save the change to this inquiry — reload the page and try again; if it keeps failing, check your connection.'))
    }
  }

  const handleDelete = async () => {
    if (!inquiry) return
    try {
      await crmApi.deleteInquiry(inquiry.id)
      if (onDeleted) onDeleted()
      else router.push('/dashboard/crm/inquiries')
    } catch (err) {
      setError(extractErrorMessages(err, 'Failed to delete inquiry.'))
    }
  }

  // Enabled the first time, and again any time the inquiry is edited after the last
  // request was sent — greyed out otherwise so R&D isn't emailed duplicate requests
  // for an unchanged requirement.
  const torActive = !!inquiry && (
    !inquiry.technical_offer_sent_at ||
    (!!inquiry.updated_at && new Date(inquiry.updated_at) > new Date(inquiry.technical_offer_sent_at))
  )
  // R&D returned it: BD can send again as soon as it has fixed what R&D asked for, even before editing the record.
  const rndReturned = rnd?.status === 'returned'
  const canSendAgain = torActive || rndReturned

  // The PDF has no requirement details to print until these are filled — block
  // sending an effectively-empty document to R&D rather than emailing a blank one.
  const missingRequirementDetails = !!inquiry && (
    !inquiry.product ||
    !inquiry.product_spec
  )

  // Sent before (even if taken back): every new send says why. Sent and not taken back: Customer Requirement is
  // changed only through "Change requirement".
  const sentBefore = sentToRndBefore(moves, inquiry?.technical_offer_sent_at)
  const requirementLocked = requirementLockedBySend(moves, inquiry?.technical_offer_sent_at)
  const latestRequest = latestRndRequest(moves)
  const bdQuestion = openBdQuestion(latestRequest)
  const canChangeRequirement = canSendTor && canEditRecord && requirementLocked

  const openTorPicker = () => {
    if (missingRequirementDetails) {
      setTorError('Please fill Product and Customer Requirement (click Edit) before sending the Technical Requirement to R&D — otherwise R&D gets a document with no requirement details.')
      return
    }
    setTorError('')
    setShowTorPicker(true)
  }

  // After a reply / change: the record, the R&D card and the send history all move.
  const refreshRndArea = () => {
    crmApi.getInquiry(inquiryId).then(setInquiry).catch(() => {})
    crmApi.getInquirySpecRevisions(inquiryId, true).then(setRevisions).catch(() => {})
    loadRnd()
    loadMoves()
  }

  const sendTechnicalOfferRequest = async (documentIds: number[], assignment: RndRequestAssignment) => {
    if (!inquiry || !canSendAgain || missingRequirementDetails) return
    setSendingTOR(true)
    setTorError('')
    try {
      setInquiry(await crmApi.createInquiryTechnicalOfferRequest(inquiry.id, documentIds, assignment))
      setShowTorPicker(false)
      setTab('Info')
      loadRnd()
      loadMoves()
    } catch (err) {
      setTorError(extractErrorMessages(err, 'Failed to send Technical Requirement to R&D.'))
    } finally {
      setSendingTOR(false)
    }
  }

  if (loading) return <p style={{ fontSize: 13, color: '#78716c' }}>Loading…</p>
  if (error && !inquiry) return <p style={{ fontSize: 13, color: '#b91c1c' }}>{error}</p>
  if (!inquiry) return null

  return (
    <div>
      <VisSection vis={vis} k="inq_detail_header"><div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 16, marginBottom: 20, flexWrap: 'wrap' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4, flexWrap: 'wrap' }}>
            <span style={{ fontSize: 12, fontWeight: 600, color: '#FF7A45' }}>{inquiry.universal_id}</span>
            {inquiry.created_at && (
              <span style={{ fontSize: 11, fontWeight: 600, color: '#a8a29e' }}>{formatDate(inquiry.created_at)}</span>
            )}
            {/* Stage is shown by the stage bar below; priority sits in the Info tab. */}
            <Pill label={inquiry.status} hex={inquiryStatusColor(inquiry.status).text} title={`Status: ${inquiry.status}`} />
          </div>
          <h1 style={{ fontSize: 18, fontWeight: 700, color: '#1f1108', margin: 0 }}>{org?.name || 'Inquiry'}</h1>
        </div>
        {!editing && (
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 6 }}>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', justifyContent: 'flex-end', alignItems: 'center' }}>
              {!vis.preview && <button onClick={() => router.push(backHref)} type="button" data-tour="inq-back-btn" style={secondaryBtnStyle}>
                ← Back
              </button>}
              {/* Sending needs Inquiries & Tenders › Send Technical Requirement (TOR) to R&D › Create. */}
              {canSendTor && <button
                onClick={openTorPicker}
                disabled={!canSendAgain || sendingTOR}
                data-tour="inq-tor-btn"
                title={
                  !canSendAgain
                    ? `Already sent as ${inquiry.technical_offer_number} — to change what R&D has, use Change requirement.`
                    : missingRequirementDetails
                    ? 'Fill Product and Customer Requirement before sending — the document would otherwise be empty.'
                    : 'Sends R&D a Word document with the customer and its type and region, every product with its specification, and the project background.'
                }
                style={{ ...secondaryBtnStyle, opacity: !canSendAgain || sendingTOR ? 0.5 : 1, cursor: !canSendAgain || sendingTOR ? 'not-allowed' : 'pointer' }}
              >
                {sendingTOR ? 'Sending…' : 'Send Technical Requirement to R&D'}
              </button>}
              {canChangeRequirement && <button
                onClick={() => setShowChange(true)}
                data-tour="inq-change-req-btn"
                title="The Customer Requirement was sent to R&D, so it is changed here — R&D gets a new revision, or a typo is fixed before R&D accepts it."
                style={secondaryBtnStyle}
              >
                Change requirement
              </button>}
              {canEditRecord && <button onClick={() => { setEditing(true); setTab('Info') }} data-tour="inq-edit-btn" style={secondaryBtnStyle}>Edit</button>}
              {canDeleteRecord && <button onClick={() => setShowDeleteConfirm(true)} data-tour="inq-delete-btn" style={dangerBtnStyle}>Delete</button>}
              {isAdmin && !vis.preview && <button onClick={() => setShowAdminDelete(true)} data-tour="inq-admin-delete-btn" title="Delete although an old sales order refers to it — needs a reason, recorded in the audit log." style={dangerBtnStyle}>Delete (admin)</button>}
            </div>
            {inquiry.technical_offer_number && (
              <span style={{ fontSize: 11, color: '#78716c' }}>
                {torActive ? 'Previously sent as ' : 'Sent as '}<strong>{inquiry.technical_offer_number}</strong>
                {inquiry.technical_offer_sent_at && ` on ${formatDateTime(inquiry.technical_offer_sent_at)}`}
              </span>
            )}
          </div>
        )}
        {editing && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <Pill label="✎ Editing Inquiry" hex="#FF7A45" />
            <button onClick={() => setEditing(false)} type="button" style={secondaryBtnStyle}>Cancel</button>
          </div>
        )}
      </div></VisSection>

      <MessageDialog open={!!torError} variant="error" title="Send Technical Requirement Failed" message={torError} onClose={() => setTorError('')} />
      <MessageDialog open={!!error} variant="error" title="Inquiry Action Failed" message={error} onClose={() => setError('')} />

      {!editing && <VisSection vis={vis} k="inq_detail_rnd"><RndIntakeCard rnd={rnd} source="inquiry" record={inquiry} tourId="inq-rnd-status" canResend={canSendTor} sending={sendingTOR} onResend={openTorPicker} /></VisSection>}
      {!editing && !vis.preview && bdQuestion && latestRequest && (
        <VisSection vis={vis} k="inq_detail_rnd"><RndWaitingBanner question={bdQuestion} canReply={canSendTor} onReply={() => setShowReply(true)} tourId="inq-rnd-waiting" /></VisSection>
      )}

      <div className="hide-scrollbar" style={{ display: 'flex', alignItems: 'center', gap: 4, marginBottom: 20, overflowX: 'auto', overflowY: 'visible' }}>
        {TABS.filter((t) => seeTab(t)).map((t) => {
          const section = TAB_SECTION[t]
          const wrap = (node: ReactNode) => section ? <VisSection vis={vis} k={section}>{node}</VisSection> : node
          return (
          <Fragment key={t}>{wrap(
          <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, flexShrink: 0 }}>
            <button
              onClick={() => setTab(t)}
              data-tour={`inquiry-tab-${t}`}
              style={{ ...segmentBtnStyle(tab === t), transition: 'background .15s, color .15s' }}
            >
              {t}
              {t === 'Info' && tab === t && revisions.length > 0 && (
                <span title={`${revisions.length} revision(s) of the requirement`} style={{ ...pillStyle('#FF7A45'), fontSize: 10.5, padding: '1px 6px' }}>
                  {revisions.length}
                </span>
              )}
            </button>
            {t === 'Info' && tab === t && !editing && revisions.length > 0 && (
              <RevisionSelector revisions={revisions} selectedId={selectedRevId} onSelect={setSelectedRevId} tourId="inq-revision-selector" />
            )}
          </div>
          )}</Fragment>
          )
        })}
      </div>

      {(tab === 'Info' || !seeTab(tab)) && editing && (
        <InquiryForm
          initial={inquiry}
          lockRequirement={requirementLocked}
          submitLabel="Save Changes"
          onCancel={() => setEditing(false)}
          onSubmit={async (payload) => {
            await patch(payload)
            setEditing(false)
          }}
        />
      )}
      {notice && <div role="status" style={{ padding: '8px 14px', marginBottom: 12, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.2)', color: '#15803d', fontSize: 13 }}>{notice}</div>}
      {(tab === 'Info' || !seeTab(tab)) && !editing && (
        <InfoTab inquiry={inquiry} org={org} contact={contact} revisions={revisions} selectedRevId={selectedRevId} canModify={canEditRecord}
          onChangeLostReason={() => setChangingLostReason(true)}
          onChangeLeadInfo={(p) => {
            if (p.status === LOST_STATUS && !inquiry.lost_reason_code) setLostStatusPending(true)
            else if (typeof p.status === 'string' && INQ_CLOSING_STATUSES.includes(p.status)) setPendingStatus(p.status)
            else patchLeadInfo(p, p.priority ? `Priority saved: ${priorityLabel(String(p.priority))}.` : p.status ? `Status saved: ${p.status}.` : undefined)
          }} />
      )}
      {/* Role editor preview: the sub-tabs load their own records, so the preview only shows a note under them. */}
      {tab !== 'Info' && seeTab(tab) && vis.preview && <p style={{ fontSize: 13, color: '#78716c', padding: '14px 16px', borderRadius: 12, background: '#fff', border: '1px dashed rgba(0,0,0,0.12)', margin: 0 }}>Shown with the real records on the page; the preview only decides whether this tab is offered.</p>}
      {tab === 'Quotations' && seeQuotations && !vis.preview && <QuotationsTab parent={{ kind: 'inquiry', id: inquiry.id }} record={inquiry} org={org} contact={contact} />}
      {tab === 'Technical Offers' && seeTab('Technical Offers') && !vis.preview && <BdTechnicalOffers kind="inquiry" recordId={inquiry.id} />}
      {tab === 'Documents' && seeTab('Documents') && !vis.preview && <DocumentsTab inquiry={inquiry} canModify={changeable && canFeature('crm', 'inquiries_tenders', 'documents', 'create')} isAdmin={isAdmin} />}
      {tab === 'Follow Ups' && seeTab('Follow Ups') && !vis.preview && <ActivitiesTab inquiry={inquiry} org={org} />}
      {tab === 'Timeline' && seeTab('Timeline') && !vis.preview && <TimelineTab inquiryId={inquiry.id} />}

      <TechnicalOfferPickerDialog
        open={showTorPicker}
        relatedModule="inquiry"
        relatedId={inquiry.id}
        sending={sendingTOR}
        askReason={sentBefore}
        onSend={sendTechnicalOfferRequest}
        onCancel={() => setShowTorPicker(false)}
      />
      {showReply && latestRequest && bdQuestion && (
        <RndReplySheet
          request={latestRequest}
          question={bdQuestion}
          onClose={() => setShowReply(false)}
          onReplied={() => { setShowReply(false); refreshRndArea() }}
        />
      )}
      {showChange && (
        <ChangeRequirementSheet
          inquiry={inquiry}
          latestStatus={rnd?.status ?? null}
          onClose={() => setShowChange(false)}
          onChanged={() => { setShowChange(false); setTab('Info'); refreshRndArea() }}
        />
      )}

      <ConfirmDialog
        open={showDeleteConfirm}
        title="Delete this inquiry?"
        message={`Delete inquiry ${inquiry.universal_id}? This action cannot be undone.`}
        onConfirm={() => { setShowDeleteConfirm(false); handleDelete() }}
        onCancel={() => setShowDeleteConfirm(false)}
      />

      <LostReasonDialog
        open={lostStatusPending}
        onConfirm={(d) => { setLostStatusPending(false); patchLeadInfo({ status: LOST_STATUS, ...d }, 'Inquiry closed as not ordered.') }}
        onCancel={() => setLostStatusPending(false)}
      />
      <LostReasonDialog
        open={changingLostReason}
        title="Change lost reason"
        subtitle="Correct why this inquiry was lost. The status stays Closed - Not Ordered; the change is kept in the inquiry's history."
        confirmLabel="Save lost reason"
        initial={{ lost_reason_code: inquiry.lost_reason_code || '', lost_to_competitor: inquiry.lost_to_competitor || null, lost_remarks: inquiry.lost_remarks || null }}
        onConfirm={(d) => { setChangingLostReason(false); patchLeadInfo({ ...d }, 'Lost reason saved.') }}
        onCancel={() => setChangingLostReason(false)}
      />
      <ConfirmDialog
        open={!!pendingStatus}
        title="Close this inquiry?"
        message={`Set the status of ${inquiry.universal_id} to "${pendingStatus}"? This closes the inquiry in the pipeline. You can change the status back later if it was a mistake.`}
        confirmLabel="Change status"
        danger={false}
        onConfirm={() => { const s = pendingStatus; setPendingStatus(null); if (s) patchLeadInfo({ status: s }, `Status saved: ${s}.`) }}
        onCancel={() => setPendingStatus(null)}
      />
      <ReasonSheet
        open={showAdminDelete}
        title={`Delete ${inquiry.universal_id} (admin)`}
        subtitle="Admin override: deletes the inquiry although an old sales order refers to it. An inquiry that a project or R&D work still uses is never deleted."
        label="Reason for admin override"
        requireValue
        confirmLabel="Delete (admin)"
        hint="At least 10 characters. It is recorded in the audit log."
        onConfirm={async (reason) => {
          await crmRecordActionsApi.deleteInquiry(inquiry.id, reason)
          setShowAdminDelete(false)
          if (onDeleted) onDeleted()
          else router.push('/dashboard/crm/inquiries')
        }}
        onCancel={() => setShowAdminDelete(false)}
      />
    </div>
  )
}


// Statuses that close the inquiry: picked from the Info tab they ask for a confirm first.
const INQ_CLOSING_STATUSES = ['Closed - Ordered', 'Closed - Not Ordered']

const LOST_REASON_LABELS: Record<string, string> = {
  price: 'Price too high', technical: 'Technical / specification', delivery: 'Delivery period', budget_dropped: 'Budget dropped',
  competitor: 'Lost to competitor', no_response: 'No response', other: 'Other',
}

/** A role's allowed choices, plus the record's own current value so an existing record never shows a blank. */
const keepCurrent = (choices: string[], current?: string | null) => (current && !choices.includes(current) ? [...choices, current] : choices)

function InfoTab({ inquiry, org, contact, revisions, selectedRevId, canModify, onChangeLeadInfo, onChangeLostReason }: { inquiry: Inquiry; org: Organization | null; contact: OrgContact | null; revisions: SpecRevision[]; selectedRevId: number | null; canModify: boolean; onChangeLeadInfo: (payload: Record<string, unknown>) => void; onChangeLostReason?: () => void }) {
  const selectedRev = revisions.find((r) => r.id === selectedRevId) || null
  const changeFor = (field: string) => selectedRev?.changes.find((c) => c.field === field)
  const { canFeature } = useCan()
  const vis = useVisibility('crm:inquiries_tenders')
  const seeCustomer = canFeature('crm', 'inquiries_tenders', 'customer_contact', 'view')
  const seePrices = canFeature('crm', 'inquiries_tenders', 'prices', 'view')

  const lostReason = inquiry.lost_reason_code
    ? `${LOST_REASON_LABELS[inquiry.lost_reason_code] || inquiry.lost_reason_code}${inquiry.lost_to_competitor ? ` — ${inquiry.lost_to_competitor}` : ''}${inquiry.lost_remarks ? ` (${inquiry.lost_remarks})` : ''}`
    : null
  const join = (...v: (string | null | undefined)[]) => v.filter(Boolean).join(', ') || null
  const dot = <span style={{ color: '#cbd5e1' }}>·</span>

  // One card, same order as the inquiry form: what is asked for (summary), the
  // customer, the lead, then the product requirement.
  return (
    <div data-tour="inq-info-view">
      {selectedRev && (
        <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(244,113,59,0.06)', border: '1px solid rgba(244,113,59,0.18)' }}>
          <p style={{ fontSize: 11.5, fontWeight: 700, letterSpacing: '.03em', textTransform: 'uppercase', color: '#FF7A45', margin: '0 0 6px' }}>
            What changed in this revision
          </p>
          {selectedRev.changes.length === 0 ? (
            <p style={{ fontSize: 12.5, color: '#78716c', margin: 0 }}>No changes recorded for this revision.</p>
          ) : (
            <div
              style={{ fontSize: 12.5, color: '#57534e', display: 'flex', flexDirection: 'column', gap: 3 }}
              dangerouslySetInnerHTML={{ __html: specRevisionDetailHtml(selectedRev.changes) }}
            />
          )}
        </div>
      )}
      <DetailCard>
        <DetailSummary
          title={inquiry.product || 'Product not filled in yet'}
          text={<span data-tour="inq-info-current-status">{inquiry.current_status_note || <span style={{ color: '#64748b' }}>No current status written yet — use Edit to add where this inquiry stands.</span>}</span>}
          meta={<>
            <span>Inquiry of {inquiry.created_at ? formatDate(inquiry.created_at) : '—'}</span>
            {dot}<span>Lead source: <strong style={{ color: '#0f172a' }}>{inquiry.lead_source || '—'}</strong></span>
            {dot}<span>BD Owner: <strong style={{ color: '#0f172a' }}>{inquiry.bd_owner || '—'}</strong></span>
            {inquiry.created_by_name && <>{dot}<span>Created by {inquiry.created_by_name}</span></>}
          </>}
        />

        {seeCustomer && (
          <VisSection vis={vis} k="inq_detail_customer"><DetailGroup title="Customer">
            <DetailRow label="Client company">{org ? join(org.name, org.org_type) : null}</DetailRow>
            <DetailRow label="GST number">{org?.gst_number}</DetailRow>
            <DetailRow label="Address">{org ? join(org.address, org.city, org.state) : null}</DetailRow>
            <DetailRow label="Contact person">{contact ? join(contact.name, contact.designation, contact.department) : null}</DetailRow>
            <DetailRow label="Mobile">{contact ? join(contact.mobile, ...(contact.additional_mobiles || [])) : null}</DetailRow>
            <DetailRow label="Email">{contact ? join(contact.email, ...(contact.additional_emails || [])) : null}</DetailRow>
          </DetailGroup></VisSection>
        )}

        <VisSection vis={vis} k="inq_detail_lead"><DetailGroup title="Lead">
          <DetailRow label="Status">
            {canModify ? (
              <div style={{ maxWidth: 320 }}>
                <Select data-tour="inq-info-status" value={inquiry.status} onChange={(e) => onChangeLeadInfo({ status: e.target.value })} style={{ ...inputStyle, width: '100%' }}>
                  {keepCurrent(vis.options('inquiry_status', inquiryStatusOptions(inquiry.status, inquiry.status), (s) => s), inquiry.status).map((s) => <option key={s} value={s}>{s}</option>)}
                </Select>
              </div>
            ) : <Pill label={inquiry.status} hex={inquiryStatusColor(inquiry.status).text} />}
          </DetailRow>
          <DetailRow label="Customer requirement priority">
            {canModify ? (
              <div style={{ maxWidth: 320 }}>
                <Select data-tour="inq-info-priority" value={inquiry.priority} onChange={(e) => onChangeLeadInfo({ priority: e.target.value })} style={{ ...inputStyle, width: '100%' }}>
                  {keepCurrent(vis.options('inquiry_priority', priorityOptions(inquiry.priority), (p) => p), inquiry.priority ? normalizePriority(inquiry.priority) : null).map((p) => <option key={p} value={p}>{priorityLabel(p)}</option>)}
                </Select>
              </div>
            ) : (inquiry.priority ? priorityLabel(inquiry.priority) : null)}
          </DetailRow>
          {/* Older inquiries may still carry these (the form no longer asks for them). */}
          {seePrices && inquiry.expected_value != null && <DetailRow label="Expected value">₹{Number(inquiry.expected_value).toLocaleString('en-IN')}</DetailRow>}
          {inquiry.probability != null && <DetailRow label="Win probability">{inquiry.probability}%</DetailRow>}
          {inquiry.expected_order_date && <DetailRow label="Expected order">{formatDate(inquiry.expected_order_date)}</DetailRow>}
          {lostReason && <DetailRow label="Lost reason">
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
              {lostReason}
              {canModify && onChangeLostReason && <button type="button" onClick={onChangeLostReason} data-tour="inq-change-lost-reason-btn" style={smallSecondaryBtnStyle}>Change lost reason</button>}
            </span>
          </DetailRow>}
        </DetailGroup></VisSection>

        <VisSection vis={vis} k="inq_detail_product"><DetailGroup title="Product Requirement" last>
          <SpecDetailRow label="Product" value={inquiry.product} change={changeFor('product')} />
          <SpecDetailRow label="Customer requirement" value={inquiry.product_spec} change={changeFor('product_spec')} />
          {(inquiry.additional_items || []).map((it, i) => (
            <DetailRow key={it.id} label={`Additional product ${i + 1}`}>
              <strong style={{ fontWeight: 600 }}>{it.product || '—'}</strong>
              {it.product_spec && <span style={{ display: 'block', color: '#334155' }}>{it.product_spec}</span>}
            </DetailRow>
          ))}
          <SpecDetailRow label="Project details" value={inquiry.project_details} change={changeFor('project_details')} />
        </DetailGroup></VisSection>
      </DetailCard>
    </div>
  )
}

/** Dropdown value that turns a quotation line into a custom item: a typed name, this quotation only (no Product-master row). */
const CUSTOM = '__custom__'
const emptyLineItem = { custom: '', product_id: '', application_id: '', description: '', model_number: '', details: '', quantity: '', unit_price: '', gst_percent: '', subtotal: '', total: '' }

// A valid Delivery Time must carry a unit, not just a bare number — "7" is ambiguous,
// "7 days" isn't. Accepts day/week/month/hour in singular or plural, any case, with
// any words in between the number and the unit (e.g. "120 working days").

type QuotationItemErrors = { product?: string; application?: string; description?: string; quantity?: string; unit_price?: string; gst_percent?: string }
type QuotationFormErrors = {
  client_name?: string
  quotation_type?: string
  quote_date?: string
  items?: string
  itemErrors?: Record<number, QuotationItemErrors>
  delivery_time?: string
  valid_until?: string
  discount?: string
  quote_conditions?: string
  payment_terms?: string
  terms_html?: string
  price?: string
  lump_sum_gst_percent?: string
}

// Default quote validity: 30 days from the quote date (yyyy-mm-dd in, yyyy-mm-dd out).
const QUOTE_VALIDITY_DAYS = 30

// Terms & Conditions are one rich-text field since 2026-11-18 (Delivery Time included). An older
// quotation (or one made in the mobile app) has plain fields: they open in the editor as ONE
// numbered list of clauses, without made-up headings, numbers typed as text ("1.The prices…
// 2.One-year…", even on one line) becoming real list items. Same split as the server's
// _split_numbered_points: a decimal like "2.5 tonnes" is never cut.
const NUMBERED_POINT = /(?:^|\s)(?=\d{1,2}[.)](?:\s|\p{L}))/u
function clausesOf(text?: string | null): string[] {
  const t = (text || '').trim()
  if (!t) return []
  const parts = t.split(NUMBERED_POINT).map((p) => p.replace(/^\d{1,2}[.)]\s*/, '').trim()).filter(Boolean)
  if (parts.length > 1) return parts
  return t.split(/\r?\n/).map((l) => l.replace(/^\s*(?:[-•*]|\d{1,2}[.)])\s*/, '').trim()).filter(Boolean)
}
const clauseListHtml = (clauses: string[]) =>
  clauses.length ? `<ol>${clauses.map((c) => `<li>${escapeHtml(c)}</li>`).join('')}</ol>` : ''
function legacyTermsHtml(q: { payment_terms?: string | null; quote_conditions?: string | null; notes?: string | null; delivery_time?: string | null }): string {
  const payment = clausesOf(q.payment_terms)
  const notes = clausesOf(q.notes)
  const all = [...payment, ...notes].join(' ')
  const clauses: string[] = []
  const basis = (q.quote_conditions || '').trim()
  // "Standard T&C" only pointed at the company's standard terms - the clauses below are those terms now.
  if (basis && basis !== 'Standard T&C' && !all.toLowerCase().includes(basis.toLowerCase())) clauses.push(`Price basis: ${basis}`)
  clauses.push(...payment)
  const delivery = (q.delivery_time || '').trim()
  if (delivery && !/deliver/i.test(all)) clauses.push(`Delivery: ${delivery}`)
  clauses.push(...notes)
  return clauseListHtml(clauses)
}
const termsOf = (q: { terms_html?: string | null; payment_terms?: string | null; quote_conditions?: string | null; notes?: string | null; delivery_time?: string | null }) =>
  q.terms_html || legacyTermsHtml(q)
const addDaysIso = (iso: string, days: number) => {
  const d = new Date(`${iso}T00:00:00Z`)
  if (Number.isNaN(d.getTime())) return ''
  d.setUTCDate(d.getUTCDate() + days)
  return d.toISOString().slice(0, 10)
}

const fieldErrorTextStyle: React.CSSProperties = { fontSize: 11, color: '#ef4444', fontWeight: 600, margin: '4px 0 0' }
const errInputStyle = (hasError: boolean): React.CSSProperties => (hasError ? { borderColor: '#f87171' } : {})
const fmtAmount = (v: number | string | null | undefined) =>
  v === null || v === undefined || v === '' ? '—' : Number(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

/** Quotation prices are visible with Prices & margins, or to whoever creates /
 *  edits / approves quotations (same rule as crm/access.py sees_quotation_prices). */
export const seesQuotationPrices = (canFeature: ReturnType<typeof useCan>['canFeature']) =>
  canFeature('crm', 'inquiries_tenders', 'prices', 'view')
  || canFeature('crm', 'inquiries_tenders', 'quotations', 'create')
  || canFeature('crm', 'inquiries_tenders', 'quotations', 'edit')
  || canFeature('crm', 'inquiries_tenders', 'quotations', 'approve')

/** Labelled field in the sheet style (keeps the tour target on the wrapper). */
function SF({ label, tourId, children }: { label: ReactNode; tourId?: string; children: ReactNode }) {
  return (
    <div {...(tourId ? { 'data-tour': tourId } : {})}>
      <label style={sheetLabel}>{label}</label>
      {children}
    </div>
  )
}

/** The Quotations tab, shared by the inquiry and the tender detail (a tender's price bid is the same quotation document). */
export function QuotationsTab({ parent, record, org, contact }: { parent: { kind: 'inquiry' | 'tender'; id: number }; record: Inquiry | Tender; org: Organization | null; contact: OrgContact | null }) {
  const parentId = parent.id
  const parentWord = parent.kind === 'tender' ? 'tender' : 'inquiry'
  const { canFeature } = useCan()
  const { user: me } = useAuth()
  // Quotations › Create / Edit / Submit tick AND the inquiry / tender (or, for one quotation, also its creator) inside
  // the role's CRM Edit scope — the backend's can_change_quotation.
  const inquiryOpen = parent.kind === 'tender' ? tenderChangeable(me, record as Tender) : inquiryChangeable(me, record as Inquiry)
  const quotOpen = (q: QuotationItem) => quotationChangeable(me, q, record, parent.kind)
  const canModify = inquiryOpen && canFeature('crm', 'inquiries_tenders', 'quotations', 'edit')
  const canModifyQuot = (q: QuotationItem) => quotOpen(q) && canFeature('crm', 'inquiries_tenders', 'quotations', 'edit')
  const canCreateQuote = inquiryOpen && canFeature('crm', 'inquiries_tenders', 'quotations', 'create')
  const seeQuotePrices = seesQuotationPrices(canFeature)
  const [quotations, setQuotations] = useState<QuotationItem[]>([])
  const [showForm, setShowForm] = useState(false)
  // Revise opens the same full form, filled with this quotation; saving records a revision.
  const [revisingQuot, setRevisingQuot] = useState<QuotationItem | null>(null)
  const [revisionSource, setRevisionSource] = useState<QuotationItem | null>(null)
  const todayIso = new Date().toLocaleDateString('en-CA') // local date, not UTC
  // R&D's released Technical Offers for this inquiry / tender — the quotation quotes against one of them.
  const [technicalOffers, setTechnicalOffers] = useState<CrmOfferV2[]>([])
  const currentOffer = technicalOffers.find((o) => o.status === 'released')
  const emptyForm = {
    quotation_type: 'Domestic', gst_type: 'CGST_SGST', quote_date: todayIso, client_name: org?.name || '', client_contact_name: contact?.name || '',
    client_contact_email: contact?.email || '', client_contact_phone: contact?.mobile || '',
    technical_offer_id: currentOffer ? String(currentOffer.id) : '',
    valid_until: addDaysIso(todayIso, QUOTE_VALIDITY_DAYS), delivery_time: '', payment_terms: '', notes: '',
    discount: '', discount_type: 'percent', quote_conditions: '', quote_conditions_custom: '',
    terms_html: '',
    // 'lumpsum' = official Commercial Offer: items are a Particulars list, one Total Price + GST for the whole offer.
    pricing_mode: 'itemwise', price: '', lump_sum_gst_percent: '18',
  }
  const [form, setForm] = useState(emptyForm)
  const [items, setItems] = useState([{ ...emptyLineItem }])
  const [downloadingId, setDownloadingId] = useState<number | null>(null)
  const [pdfError, setPdfError] = useState<string | string[]>('')
  const [formError, setFormError] = useState<string | string[]>('')
  const [fieldErrors, setFieldErrors] = useState<QuotationFormErrors>({})
  const [attemptedSave, setAttemptedSave] = useState(false)
  const [productNotice, setProductNotice] = useState('')
  // Product master (active + in development): products, and applications / attachments (type 'application'): every quotation line is chosen from it.
  const [quotationProducts, setQuotationProducts] = useState<CrmQuotationProduct[]>([])
  const [quotationApplications, setQuotationApplications] = useState<CrmQuotationApplication[]>([])
  const [paymentTerms, setPaymentTerms] = useState<{ id: number; label: string; description?: string | null; is_default?: boolean }[]>([])
  // Admin override (2026-12-10): a finalised quotation can still be edited / any quotation deleted by an admin.
  const isAdminQ = me?.role === 'admin'
  const [adminEditFor, setAdminEditFor] = useState<QuotationItem | null>(null)
  const [overrideReason, setOverrideReason] = useState('')
  const [deletingQuot, setDeletingQuot] = useState<QuotationItem | null>(null)
  // CRM › Settings › Payment Terms › Set as default: a new quotation starts with that term's clauses.
  const defaultTerm = paymentTerms.find((t) => t.is_default)
  const defaultTermsHtml = () => (defaultTerm ? clauseListHtml(clausesOf(defaultTerm.description || defaultTerm.label)) : '')
  const [quotRevisions, setQuotRevisions] = useState<Record<number, SpecRevision[]>>({})
  const [selectedQuotRev, setSelectedQuotRev] = useState<Record<number, number | null>>({})
  const [saving, setSaving] = useState(false)
  const [tabError, setTabError] = useState<{ title: string; message: string | string[] } | null>(null)
  const load = () => {
    crmApi.listQuotations(parent).then((data: QuotationItem[]) => {
      setQuotations(data)
      data.filter((q) => q.revision_number > 0).forEach((q) => {
        crmApi.getQuotationRevisions(parent, q.id)
          .then((revs) => setQuotRevisions((m) => ({ ...m, [q.id]: revs })))
          .catch((err) => setTabError({ title: 'Cannot Load Revision History', message: extractErrorMessages(err, `Could not load the revision history of ${q.quot_number || 'this quotation'}. Refresh the page; if it persists, check your connection.`) }))
      })
    }).catch((err) => setTabError({ title: 'Cannot Load Quotations', message: extractErrorMessages(err, `Could not load the quotations for this ${parentWord}. Refresh the page; if it persists, check your connection.`) }))
  }
  // Status (draft → approval → sent → accepted / lost) is driven by QuotationStatusBar,
  // not by a free-text customer-response select.
  useEffect(() => { load() }, [parentId, parent.kind]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    crmApi.listQuotationProducts().then((d: CrmQuotationLookup) => { setQuotationProducts(d.products); setQuotationApplications(d.applications) })
      .catch((err) => setTabError({ title: 'Cannot Load Products', message: extractErrorMessages(err, 'Could not load the product list for quotation lines. Refresh the page; if it persists, ask an admin to check your CRM Quotations permission.') }))
    crmApi.listPaymentTerms().then(setPaymentTerms).catch(() => {})
  }, [])
  useEffect(() => {
    crmApi.listTechnicalOffers(parent.kind, parentId).then(setTechnicalOffers)
      .catch((err) => setTabError({ title: 'Cannot Load Technical Offers', message: extractErrorMessages(err, `Could not load R&D's Technical Offers for this ${parentWord}. Refresh the page; if it persists, check your connection.`) }))
  }, [parentId, parent.kind]) // eslint-disable-line react-hooks/exhaustive-deps
  const openTechnicalOfferPdf = async (offer: CrmOfferV2) => {
    const tab = window.open('', '_blank')
    try {
      const url = URL.createObjectURL(await crmApi.technicalOfferFile(parent.kind, parentId, offer.id))
      if (tab) tab.location.href = url
      else window.open(url, '_blank')
    } catch (err) {
      tab?.close()
      setTabError({ title: 'Cannot Open Technical Offer', message: extractErrorMessages(err, `Could not open ${offer.offer_number}.`) })
    }
  }

  // Picking a Product fills the description and model and prefills the price
  // the Product master's pricing conditions give this customer.
  const withPrice = (row: typeof emptyLineItem, price: number) => {
    const subtotal = (Number(row.quantity) || 0) * price
    const gst = form.quotation_type === 'Export' ? 0 : Number(row.gst_percent) || 0
    return { ...row, unit_price: String(price), subtotal: subtotal ? String(Number(subtotal.toFixed(2))) : '', total: subtotal ? String(Number((subtotal * (1 + gst / 100)).toFixed(2))) : '' }
  }
  const pickProductForRow = (idx: number, product: CrmQuotationProduct) => {
    // A different product drops the old product's price, so the new one's price fills in.
    setItems((rows) => rows.map((row, i) => i === idx ? {
      ...row,
      custom: '',
      product_id: String(product.id),
      description: product.name,
      model_number: product.model_number || '',
      ...(row.product_id !== String(product.id) ? { unit_price: '', subtotal: '', total: '' } : {}),
    } : row))
    if (form.pricing_mode === 'lumpsum' || !seeQuotePrices) return
    crmApi.quotationProductPrice(parent, product.id).then((r) => {
      if (r.price == null) {
        setProductNotice(`${product.name} has no price for this customer in the Product master — type the Price/unit, or add a price under CRM › Products › ${product.name} › Pricing.`)
        return
      }
      setItems((rows) => rows.map((row, i) => (i === idx && row.product_id === String(product.id) && !row.unit_price) ? withPrice(row, r.price as number) : row))
    }).catch(() => {})
  }

  // Reuse terms (2026-11-18): an earlier quotation's whole Terms & Conditions, or a saved payment term.
  // An empty editor takes the text as it is; otherwise it is added at the end, ready to edit.
  const termsSources = useMemo(() => [
    ...quotations
      .filter((q) => q.id !== revisingQuot?.id && stripHtml(termsOf(q)).trim())
      .map((q) => ({ key: `q:${q.id}`, html: termsOf(q), group: 'Earlier quotations', label: `${q.quot_number || `Quotation #${q.id}`} · ${q.client_name || '—'}`, description: stripHtml(termsOf(q)).slice(0, 110) })),
    ...paymentTerms
      .filter((t) => (t.description || t.label || '').trim())
      .map((t) => ({ key: `t:${t.id}`, html: clauseListHtml(clausesOf(t.description || t.label)), group: 'Saved payment terms', label: t.label, description: t.description && t.description !== t.label ? t.description.slice(0, 110) : undefined })),
  ], [quotations, paymentTerms, revisingQuot])
  // Reuse REPLACES the editor's text (appending stacked two quotations' terms, 2026-11-18); a non-empty
  // editor asks first.
  const [reusePending, setReusePending] = useState<{ html: string; label: string } | null>(null)
  const reuseTerms = (key: string) => {
    const src = termsSources.find((s) => s.key === key)
    if (!src) return
    if (stripHtml(form.terms_html).trim()) setReusePending({ html: src.html, label: src.label })
    else setForm((f) => ({ ...f, terms_html: src.html }))
  }

  useEffect(() => {
    if (showForm) return
    // Deferred so the effect itself sets no state.
    Promise.resolve().then(() => setForm((f) => ({
      ...f,
      client_name: f.client_name || org?.name || '',
      client_contact_name: f.client_contact_name || contact?.name || '',
      client_contact_email: f.client_contact_email || contact?.email || '',
      client_contact_phone: f.client_contact_phone || contact?.mobile || '',
    })))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [org, contact])

  const downloadPdf = async (q: QuotationItem) => {
    setDownloadingId(q.id)
    setPdfError('')
    try {
      const blob = await crmApi.downloadQuotationPdf(parent, q.id)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `${q.quot_number || `Quotation-${q.id}`}.pdf`
      link.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setPdfError(extractErrorMessages(err, 'PDF generation failed.'))
    } finally {
      setDownloadingId(null)
    }
  }

  const cancelForm = () => {
    setProductNotice('')
    setForm(emptyForm)
    setItems([{ ...emptyLineItem }])
    setFormError('')
    setFieldErrors({})
    setAttemptedSave(false)
    setShowForm(false)
    setRevisingQuot(null)
    setRevisionSource(null)
    setPastQuery('')
    setOverrideReason('')
  }

  const deleteQuot = async (q: QuotationItem) => {
    setDeletingQuot(null)
    try {
      await crmRecordActionsApi.deleteQuotation(parent, q.id)
      load()
    } catch (err) {
      setTabError({ title: 'Quotation Not Deleted', message: extractErrorMessages(err, `Could not delete ${q.quot_number || 'this quotation'}. Refresh the page and try again.`) })
    }
  }

  // The commercial part of a quotation (pricing, items' terms) — shared by Revise and "Fill from a past quotation".
  const commercialFieldsOf = (q: QuotationItem) => {
    const conditions = q.quote_conditions || ''
    const known = !conditions || (QUOTE_CONDITIONS as readonly string[]).includes(conditions)
    return {
      quotation_type: q.quotation_type || 'Domestic', gst_type: q.gst_type || 'CGST_SGST',
      delivery_time: q.delivery_time || '', payment_terms: q.payment_terms || '', notes: q.notes || '',
      discount: q.discount != null ? String(q.discount) : '', discount_type: q.discount_type || 'percent',
      quote_conditions: known ? conditions : 'Other/Custom', quote_conditions_custom: known ? '' : conditions,
      terms_html: termsOf(q),
      pricing_mode: q.pricing_mode || 'itemwise', price: q.price != null ? String(q.price) : '',
      lump_sum_gst_percent: q.lump_sum_gst_percent != null ? String(q.lump_sum_gst_percent) : '18',
    }
  }
  const itemsOf = (q: QuotationItem) => {
    const str = (v?: number | null) => (v != null ? String(v) : '')
    return q.items.length ? q.items.map((it) => ({
      custom: !it.product_id && it.description ? '1' : '',
      product_id: it.product_id ? String(it.product_id) : '', application_id: it.application_id ? String(it.application_id) : '',
      description: it.description || '', model_number: it.model_number || '', details: it.details || '',
      quantity: str(it.quantity), unit_price: str(it.unit_price), gst_percent: str(it.gst_percent), subtotal: str(it.subtotal), total: str(it.total),
    })) : [{ ...emptyLineItem }]
  }

  // "Fill from a past quotation": copies items, prices and terms of an earlier quotation OF THIS INQUIRY / TENDER
  // (owner, 2026-10-27: only this record's quotations, never another record's). Customer, Technical
  // Offer and dates stay this record's own.
  const [pastQuery, setPastQuery] = useState('')
  const showPastPicker = showForm && !revisingQuot && quotations.length > 0
  const pastQuotes = useMemo(() => {
    const q = pastQuery.trim().toLowerCase()
    return q ? quotations.filter((x) => [x.quot_number, ...x.items.map((it) => it.description)].filter(Boolean).join(' ').toLowerCase().includes(q)) : quotations
  }, [quotations, pastQuery])
  const fillFromPast = (q: QuotationItem) => {
    setForm((f) => ({ ...f, ...commercialFieldsOf(q) }))
    setItems(itemsOf(q))
    setPastQuery('')
    setFieldErrors({})
    setAttemptedSave(false)
    setProductNotice(`Filled from ${q.quot_number || 'the selected quotation'} (${q.client_name || 'customer'}): line items, prices and terms. Check and edit them before saving.`)
  }
  const pastQuoteLabel = (q: QuotationItem) => {
    const names = q.items.map((it) => it.description).filter(Boolean).join(', ')
    return `${q.quot_number || `Quotation #${q.id}`} · ${q.client_name || '—'}${names ? ` — ${names}` : ''}`
  }
  const pastQuoteSub = (q: QuotationItem) => {
    const sym = q.quotation_type === 'Export' ? '$' : '₹'
    const total = q.pricing_mode === 'lumpsum'
      ? (q.price != null ? q.price * (1 + (q.quotation_type === 'Export' ? 0 : (q.lump_sum_gst_percent || 0)) / 100) : null)
      : q.items.reduce((s, it) => s + (it.total || 0), 0)
    return [q.quote_date ? formatDate(q.quote_date) : null, `${q.items.length} item${q.items.length === 1 ? '' : 's'}`,
      seeQuotePrices && total ? `${sym}${fmtAmount(total)}` : null, q.status].filter(Boolean).join(' · ')
  }

  // asNew: a new quotation pre-filled from q (items + terms, fresh dates) - saved through the create flow.
  const startRevise = (q: QuotationItem, asNew = false) => {
    setForm({
      ...commercialFieldsOf(q),
      quote_date: asNew ? todayIso : (q.quote_date || todayIso),
      client_name: q.client_name || '', client_contact_name: q.client_contact_name || '',
      client_contact_email: q.client_contact_email || '', client_contact_phone: q.client_contact_phone || '',
      technical_offer_id: q.technical_offer_id ? String(q.technical_offer_id) : '',
      valid_until: asNew ? addDaysIso(todayIso, QUOTE_VALIDITY_DAYS) : (q.valid_until || ''),
    })
    setItems(itemsOf(q))
    setFormError('')
    setFieldErrors({})
    setAttemptedSave(false)
    setRevisingQuot(asNew ? null : q)
    setRevisionSource(asNew ? q : null)
    setShowForm(true)
  }

  const addItemRow = () => setItems((rows) => [...rows, { ...emptyLineItem }])
  const removeItemRow = (idx: number) => setItems((rows) => rows.filter((_, i) => i !== idx))
  const updateItemRow = (idx: number, field: keyof typeof emptyLineItem, value: string) =>
    setItems((rows) => rows.map((row, i) => {
      if (i !== idx) return row
      const updated = { ...row, [field]: value }
      if (field === 'quantity' || field === 'unit_price' || field === 'gst_percent') {
        const qty = Number(updated.quantity) || 0
        const price = Number(updated.unit_price) || 0
        const gst = form.quotation_type === 'Export' ? 0 : Number(updated.gst_percent) || 0
        const subtotal = qty * price
        const total = subtotal + subtotal * (gst / 100)
        updated.subtotal = subtotal ? String(Number(subtotal.toFixed(2))) : ''
        updated.total = subtotal ? String(Number(total.toFixed(2))) : ''
      }
      return updated
    }))
  const isLumpSum = form.pricing_mode === 'lumpsum'
  const isExport = form.quotation_type === 'Export'
  const currencySymbol = isExport ? '$' : '₹'
  const lumpSumTotal = (Number(form.price) || 0) * (1 + (form.quotation_type === 'Export' ? 0 : Number(form.lump_sum_gst_percent) || 0) / 100)
  const itemsTotal = isLumpSum ? lumpSumTotal : items.reduce((sum, it) => sum + (Number(it.total) || 0), 0)
  const discountAmount = form.discount && !isLumpSum
    ? (form.discount_type === 'percent' ? itemsTotal * (Number(form.discount) / 100) : Number(form.discount))
    : 0
  const grandTotal = itemsTotal - discountAmount

  useEffect(() => {
    // Deferred so the effect itself sets no state.
    Promise.resolve().then(() => setItems((rows) => rows.map((row) => {
      const qty = Number(row.quantity) || 0
      const price = Number(row.unit_price) || 0
      const gst = form.quotation_type === 'Export' ? 0 : Number(row.gst_percent) || 0
      const subtotal = qty * price
      const total = subtotal + subtotal * (gst / 100)
      return { ...row, subtotal: subtotal ? String(Number(subtotal.toFixed(2))) : row.subtotal, total: subtotal ? String(Number(total.toFixed(2))) : row.total }
    })))
  }, [form.quotation_type])

  // Only rows the user actually touched are validated/sent — a blank extra row from
  // "+ Add Line Item" that was never filled in is silently dropped, not an error.
  const isItemRowEmpty = (it: typeof emptyLineItem) =>
    !it.product_id && !it.application_id && !it.description.trim() && !it.model_number.trim() && !it.details.trim() && !it.quantity && !it.unit_price && !it.gst_percent

  const validate = (): QuotationFormErrors => {
    const errs: QuotationFormErrors = {}
    if (!form.client_name.trim()) errs.client_name = 'Customer/Client is required.'
    if (!form.quotation_type) errs.quotation_type = 'Quotation Type is required.'
    if (!form.quote_date) errs.quote_date = 'Date of Quote is required.'

    const itemErrors: Record<number, QuotationItemErrors> = {}
    let anyFilledItem = false
    items.forEach((it, idx) => {
      if (isItemRowEmpty(it)) return
      anyFilledItem = true
      const rowErrs: QuotationItemErrors = {}
      if (!it.product_id && !it.description.trim()) rowErrs.product = 'Pick the product from the list, or type the item name (a name not in the list is used for this quotation only).'
      if (it.quantity && Number(it.quantity) <= 0) rowErrs.quantity = 'Quantity must be more than 0 — enter a positive number or leave it blank.'
      if (!isLumpSum && it.unit_price && Number(it.unit_price) < 0) rowErrs.unit_price = 'Price/Unit cannot be negative — enter 0 or more, or leave it blank.'
      if (!isLumpSum && !isExport && it.gst_percent && (Number(it.gst_percent) < 0 || Number(it.gst_percent) > 100)) rowErrs.gst_percent = 'GST % must be between 0 and 100 — fix it or leave it blank.'
      if (Object.keys(rowErrs).length) itemErrors[idx] = rowErrs
    })
    if (!anyFilledItem) errs.items = 'Add at least one line item.'
    else if (Object.keys(itemErrors).length) errs.itemErrors = itemErrors

    if (isLumpSum) {
      if (!form.price || !(Number(form.price) > 0)) errs.price = 'Total Price is required for a lump-sum offer — enter the price for the whole offer, or switch Pricing to Item-wise.'
      if (!isExport && form.lump_sum_gst_percent !== '' && (Number(form.lump_sum_gst_percent) < 0 || Number(form.lump_sum_gst_percent) > 100)) errs.lump_sum_gst_percent = 'GST % must be between 0 and 100.'
    }


    if (!form.valid_until) errs.valid_until = 'Quote Validity Date is required.'
    else if (form.quote_date && form.valid_until < form.quote_date) {
      errs.valid_until = `Quote Validity Date (${form.valid_until}) is before the Date of Quote (${form.quote_date}). Set it on or after the quote date.`
    }

    if (form.discount !== '' && !isLumpSum) {
      const d = Number(form.discount)
      if (Number.isNaN(d) || d < 0) errs.discount = 'Discount cannot be negative. Enter 0 or more, or leave it blank.'
      else if (form.discount_type === 'percent' && d > 100) errs.discount = `Discount is ${d}% — a percent discount cannot exceed 100%. Enter 100 or less, or switch the type to a flat amount.`
      else if (form.discount_type === 'flat' && d > itemsTotal) errs.discount = `Flat discount (${d}) is more than the line items total (${itemsTotal.toFixed(2)}). Reduce the discount.`
    }

    // One rich-text Terms & Conditions field replaces Quote Conditions / Payment Terms / Notes (2026-11-18).
    if (!stripHtml(form.terms_html).trim()) errs.terms_html = 'Terms & Conditions is required — write or paste the terms of this quotation (price basis, payment, delivery, warranty…).'

    return errs
  }

  // Once the user has tried to save once, keep re-validating live so field errors
  // clear themselves as soon as the user fixes them, instead of only at next submit.
  useEffect(() => {
    if (attemptedSave) Promise.resolve().then(() => setFieldErrors(validate()))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form, items, attemptedSave])

  const save = async (e: React.FormEvent) => {
    e.preventDefault()
    if (saving) return  // a double-click must not create two quotations
    setFormError('')
    setAttemptedSave(true)
    const errs = validate()
    setFieldErrors(errs)
    if (Object.keys(errs).length > 0) {
      setFormError('Please fix the highlighted fields before saving the quotation.')
      return
    }
    const validItems = items.filter((it) => !isItemRowEmpty(it))
    const { quote_conditions_custom: _legacyCustom, ...rest } = form
    void _legacyCustom
    const payload: Record<string, unknown> = {
      ...rest,
      technical_offer_id: form.technical_offer_id ? Number(form.technical_offer_id) : undefined,
      discount: form.discount && !isLumpSum ? Number(form.discount) : undefined,
      discount_type: form.discount && !isLumpSum ? form.discount_type : undefined,
      price: isLumpSum ? Number(form.price) : undefined,
      lump_sum_gst_percent: isLumpSum && !isExport && form.lump_sum_gst_percent !== '' ? Number(form.lump_sum_gst_percent) : undefined,
      // The editor's text is the quotation's terms; the three older fields are cleared so the
      // document never prints both (they stay readable on quotations saved before 2026-11-18).
      terms_html: form.terms_html,
      delivery_time: null,  // written in the Terms & Conditions now (owner, 2026-11-18)
      quote_conditions: null, payment_terms: null, notes: null,
      items: validItems
        .map((it) => ({
          product_id: it.product_id ? Number(it.product_id) : undefined,
          application_id: it.application_id ? Number(it.application_id) : undefined,
          description: it.description || undefined,
          model_number: it.model_number || undefined,
          details: it.details.trim() || undefined,
          quantity: it.quantity ? Number(it.quantity) : undefined,
          unit_price: !isLumpSum && it.unit_price ? Number(it.unit_price) : undefined,
          gst_percent: isLumpSum || form.quotation_type === 'Export' || !it.gst_percent ? undefined : Number(it.gst_percent),
          subtotal: it.subtotal ? Number(it.subtotal) : undefined,
          total: it.total ? Number(it.total) : undefined,
        })),
    }
    // Date fields (and any other optional field left blank) must be omitted, not sent as ''
    // — the backend expects a real date or nothing, and an empty string fails validation.
    Object.keys(payload).forEach((k) => {
      if (payload[k] === '') delete payload[k]
    })
    if (revisingQuot) {
      // A revision sends every field: one left blank is cleared (null), not kept as it was.
      for (const k of ['technical_offer_id', 'client_contact_name', 'client_contact_email', 'client_contact_phone', 'discount', 'discount_type',
        'price', 'lump_sum_gst_percent', 'quote_conditions', 'notes']) {
        if (payload[k] === undefined) payload[k] = null
      }
      delete payload.customer_response
      delete payload.submitted_date
      if (overrideReason) payload.override_reason = overrideReason
    }
    setSaving(true)
    try {
      if (revisingQuot) await crmApi.updateQuotation(parent, revisingQuot.id, payload)
      else await crmApi.createQuotation(parent, payload)
    } catch (err) {
      setFormError(extractErrorMessages(err, 'Failed to save quotation.'))
      return
    } finally {
      setSaving(false)
    }
    cancelForm()
    load()
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {(canCreateQuote || canModify || quotations.some(canModifyQuot)) && (
        <div>
          {canCreateQuote && <button onClick={() => { setFormError(''); setForm({ ...emptyForm, terms_html: defaultTermsHtml() }); setItems([{ ...emptyLineItem }]); setRevisingQuot(null); setRevisionSource(null); setShowForm(true) }} data-tour="quotation-create-btn" style={primaryBtnStyle}>+ Create Quote</button>}
          {/* Create and Revise both open the form as a popup (FormSheet is portalled to body —
              the glass cards' backdrop-filter would clip a fixed overlay), so the saved
              quotation card is never shown side by side with an inline edit copy. */}
          {showForm && (
            <FormSheet tour="quot-form" icon={revisingQuot ? 'edit' : 'rupee'} onClose={cancelForm} busy={saving}
              title={revisingQuot ? `Edit ${revisingQuot.quot_number || 'Quotation'}` : revisionSource ? 'New Quotation (revision)' : 'New Quotation'}
              subtitle={revisingQuot
                ? `Saving updates this quotation as revision r${revisingQuot.revision_number + 1}; earlier versions stay available in its revision list.`
                : revisionSource
                  ? `Pre-filled from ${revisionSource.quot_number || 'the selected quotation'} (items and terms). Dates are reset; saving creates a new draft quotation that needs approval — ${revisionSource.quot_number || 'the original'} stays as it is.`
                  : `Price offer to ${org?.name || 'the customer'} for ${parentWord} ${record.universal_id}.`}
              footer={<>
                <button type="button" onClick={cancelForm} disabled={saving} data-tour="quot-cancel-btn" style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
                <button type="submit" form="quotation-form" data-tour="quot-save" disabled={saving} style={sheetBtn('primary', SHEET.BLUE, saving)}>
                  <SheetIcon name={revisingQuot ? 'check' : 'plus'} size={16} />{saving ? 'Saving…' : revisingQuot ? 'Save Changes' : 'Save Quotation'}
                </button>
              </>}>
            <form id="quotation-form" onSubmit={save} onKeyDown={handleEnterAsTab} style={{ padding: '20px 24px' }}>
              <SheetError error={formError} />
              {productNotice && (
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 14px', marginBottom: 14, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.2)', color: '#15803d', fontSize: 13 }}>
                  <span style={{ flex: 1 }}>{productNotice}</span>
                  <button type="button" aria-label="Dismiss" onClick={() => setProductNotice('')} style={sheetBtn('ghost', '#15803d')}><SheetIcon name="x" size={14} /></button>
                </div>
              )}
              {showPastPicker && (
                <SheetSection icon="history" title="Fill from a past quotation (optional)">
                  <div data-tour="quot-fill-from-past">
                    <ComboBox
                      value={pastQuery}
                      onChange={setPastQuery}
                      onPick={(o) => { const q = pastQuotes.find((p) => String(p.id) === o.key); if (q) fillFromPast(q) }}
                      options={pastQuotes.map((q) => ({ key: String(q.id), label: pastQuoteLabel(q), sublabel: pastQuoteSub(q) }))}
                      placeholder={`This ${parentWord}'s quotations — search by quotation no. or item, pick one to copy its items, prices and terms`}
                    />
                    <p style={{ fontSize: 12, color: '#78716c', margin: '6px 0 0' }}>Customer, Technical Offer and dates stay as they are for this {parentWord}; everything copied can be edited before saving.</p>
                  </div>
                </SheetSection>
              )}
              <SheetSection icon="doc" title="Quotation">
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12 }}>
                <SF label={<>Quotation Type <Req /></>} tourId="quot-type">
                  <Select value={form.quotation_type} onChange={(e) => setForm((f) => ({ ...f, quotation_type: e.target.value }))} style={{ ...sheetInput, ...errInputStyle(!!fieldErrors.quotation_type) }}>
                    <option value="Domestic">Domestic (INR)</option>
                    <option value="Export">Export (USD)</option>
                  </Select>
                  {fieldErrors.quotation_type && <p style={fieldErrorTextStyle}>{fieldErrors.quotation_type}</p>}
                </SF>
                {!isExport && (
                  <SF label="GST Type" tourId="quot-gst-type">
                    <Select value={form.gst_type} onChange={(e) => setForm((f) => ({ ...f, gst_type: e.target.value }))} style={sheetInput}>
                      <option value="CGST_SGST">CGST + SGST (Intra-state)</option>
                      <option value="IGST">IGST (Inter-state)</option>
                    </Select>
                  </SF>
                )}
                <SF label="Pricing" tourId="quot-pricing-mode">
                  <Select value={form.pricing_mode} onChange={(e) => setForm((f) => ({ ...f, pricing_mode: e.target.value }))} style={sheetInput}>
                    <option value="itemwise">Item-wise (price per line)</option>
                    <option value="lumpsum">Lump sum (one total price)</option>
                  </Select>
                </SF>
                <SF label={<>Date of Quote <Req /></>} tourId="quot-date">
                  <DateField value={form.quote_date} onChange={(v) => setForm((f) => ({
                    ...f,
                    quote_date: v,
                    // Keep the 30-day default in step with the quote date unless the user set their own validity.
                    valid_until: !f.valid_until || f.valid_until === addDaysIso(f.quote_date, QUOTE_VALIDITY_DAYS) ? addDaysIso(v, QUOTE_VALIDITY_DAYS) : f.valid_until,
                  }))} style={errInputStyle(!!fieldErrors.quote_date)} />
                  {fieldErrors.quote_date && <p style={fieldErrorTextStyle}>{fieldErrors.quote_date}</p>}
                </SF>
                <div style={{ gridColumn: 'span 2' }}>
                  <SF label="Technical Offer" tourId="quot-tor-number">
                    {technicalOffers.length === 0 ? (
                      <p style={{ fontSize: 12.5, color: '#78716c', margin: '10px 0 0' }}>No Technical Offer yet — R&amp;D uploads theirs and the R&amp;D head releases it to the BD team, or upload your own in this {parentWord}&apos;s Technical Offers tab.</p>
                    ) : (
                      <Select value={form.technical_offer_id} onChange={(e) => setForm((f) => ({ ...f, technical_offer_id: e.target.value }))} style={sheetInput}>
                        <option value="">— No technical offer —</option>
                        {technicalOffers.map((o) => (
                          <option key={o.id} value={String(o.id)}>{o.offer_number} · {o.title}{o.origin === 'bd' ? ' — Uploaded by BD, not reviewed by R&D' : ''}{o.status === 'superseded' ? ' (superseded)' : ''}</option>
                        ))}
                      </Select>
                    )}
                  </SF>
                  {(() => {
                    const picked = technicalOffers.find((o) => String(o.id) === form.technical_offer_id)
                    return picked && (
                      <p data-tour="quot-tor-date" style={{ fontSize: 12, color: '#57534e', margin: '6px 0 0' }}>
                        Technical Offer Date: <strong>{formatDate(picked.offer_date)}</strong>
                        {picked.status === 'superseded' && <span style={{ color: '#b45309' }}> · a newer revision exists</span>}
                        {picked.based_on_earlier_revision && <span style={{ color: '#b45309' }}> · based on an earlier requirement revision</span>}
                        {' · '}<a href="#" onClick={(e) => { e.preventDefault(); openTechnicalOfferPdf(picked) }} style={{ color: '#2563eb', textDecoration: 'none', fontWeight: 600 }}>Open file</a>
                        {picked.origin === 'bd' && <span style={{ display: 'block', marginTop: 4, color: '#7C3AED', fontWeight: 600 }}>{picked.label || 'Uploaded by BD, not reviewed by R&D'}</span>}
                        <span style={{ display: 'block', marginTop: 6, padding: '6px 10px', borderRadius: 8, background: '#EFF6FF', border: '1px solid #BFDBFE', color: '#1E40AF' }}>
                          {/\.pdf$/i.test(picked.file_name || '')
                            ? `Technical Offer ${picked.offer_number} is a PDF, so it is attached separately — it is not merged into the Word quotation.`
                            : `The quotation document will have Technical Offer ${picked.offer_number} first, then the commercial quotation on the next page, in one Word file (editable in Word).`}
                        </span>
                      </p>
                    )
                  })()}
                </div>
              </div>
              </SheetSection>

              <SheetSection icon="building" title="Customer">
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12 }}>
                <SF label={<>Customer/Client <Req /></>} tourId="quot-client-name">
                  <input value={form.client_name} onChange={(e) => setForm((f) => ({ ...f, client_name: e.target.value }))} placeholder="e.g. Northern Railway HQ" style={{ ...sheetInput, ...errInputStyle(!!fieldErrors.client_name) }} />
                  {fieldErrors.client_name && <p style={fieldErrorTextStyle}>{fieldErrors.client_name}</p>}
                </SF>
                <SF label="Contact Person Name" tourId="quot-contact-name"><input value={form.client_contact_name} onChange={(e) => setForm((f) => ({ ...f, client_contact_name: e.target.value }))} placeholder="e.g. Rajesh Kumar" style={sheetInput} /></SF>
                <SF label="Contact Email" tourId="quot-contact-email"><input type="email" value={form.client_contact_email} onChange={(e) => setForm((f) => ({ ...f, client_contact_email: e.target.value }))} placeholder="e.g. name@company.com" style={sheetInput} /></SF>
                <SF label="Contact Phone" tourId="quot-contact-phone"><input value={form.client_contact_phone} onChange={(e) => setForm((f) => ({ ...f, client_contact_phone: e.target.value }))} placeholder="e.g. +91 98765 43210" style={sheetInput} /></SF>
              </div>
              </SheetSection>

              <SheetSection icon="list" title="Line Items" extra={<Req />}>
              <div data-tour="quot-line-items">
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: items.length > 4 ? 340 : undefined, overflowY: items.length > 4 ? 'auto' : undefined, paddingRight: items.length > 4 ? 6 : undefined }}>
                  {items.map((row, idx) => {
                    const rowErr = fieldErrors.itemErrors?.[idx]
                    return (
                    <div key={idx}>
                      <div style={{ display: 'grid', gridTemplateColumns: isLumpSum ? '1.8fr 0.9fr 0.7fr auto' : isExport ? '1.8fr 0.9fr 0.7fr 0.9fr 0.9fr auto' : '1.8fr 0.9fr 0.7fr 0.9fr 0.7fr 0.9fr auto', gap: 6, alignItems: 'center' }}>
                        <div {...(idx === 0 ? { 'data-tour': 'quot-item-name' } : {})}>
                          {/* Applications / attachments are quoted as their own line (owner, 2026-10-28). */}
                          <SearchableSelect
                            // Typed name not in the list = custom item, this quotation only (owner, 2026-11-12).
                            value={row.custom ? CUSTOM : row.product_id}
                            onChange={(v) => {
                              if (v === CUSTOM) return
                              const p = [...quotationProducts, ...quotationApplications].find((pr) => String(pr.id) === v); if (p) pickProductForRow(idx, p)
                            }}
                            options={[
                              ...(row.custom && row.description.trim() ? [{ value: CUSTOM, label: row.description }] : []),
                              ...[...quotationProducts, ...quotationApplications].map((p) => ({ value: String(p.id), label: `${p.name}${p.model_number ? ` · ${p.model_number}` : ''}`, group: p.product_type === 'service' ? 'Paid services' : p.product_type === 'application' ? 'Applications / attachments' : 'Products' })),
                            ]}
                            placeholder="Product — pick or type a name"
                            triggerStyle={errInputStyle(!!rowErr?.product)}
                            // Whatever is typed stays as the line's name (custom item) unless a product is picked.
                            onKeepTyped={(text) => setItems((rows) => rows.map((r, i) => i !== idx ? r : !text.trim()
                              ? (r.custom ? { ...r, custom: '', description: '' } : r)
                              : r.product_id ? { ...r, custom: '1', product_id: '', description: text, model_number: '', unit_price: '', subtotal: '', total: '' }
                              : { ...r, custom: '1', description: text }))}
                          />
                        </div>
                        <input {...(idx === 0 ? { 'data-tour': 'quot-item-model' } : {})} value={row.model_number} onChange={(e) => updateItemRow(idx, 'model_number', e.target.value)} placeholder="Model No." title="Model No. (from the product)" style={sheetInput} />
                        <input {...(idx === 0 ? { 'data-tour': 'quot-item-qty' } : {})} type="number" value={row.quantity} onChange={(e) => updateItemRow(idx, 'quantity', e.target.value)} placeholder="Qty" style={{ ...sheetInput, ...errInputStyle(!!rowErr?.quantity) }} />
                        {!isLumpSum && <>
                        <input {...(idx === 0 ? { 'data-tour': 'quot-item-price' } : {})} type="number" value={row.unit_price} onChange={(e) => updateItemRow(idx, 'unit_price', e.target.value)} placeholder={`Price/unit (${currencySymbol})`} style={{ ...sheetInput, ...errInputStyle(!!rowErr?.unit_price) }} />
                        {!isExport && <input {...(idx === 0 ? { 'data-tour': 'quot-item-gst' } : {})} type="number" value={row.gst_percent} onChange={(e) => updateItemRow(idx, 'gst_percent', e.target.value)} placeholder="GST %" style={{ ...sheetInput, ...errInputStyle(!!rowErr?.gst_percent) }} />}
                        {/* The line's amount WITH tax (owner, 2026-11-18): Qty × Price/unit + GST; Export has no GST. */}
                        <input {...(idx === 0 ? { 'data-tour': 'quot-item-subtotal' } : {})} type="number" value={row.total || row.subtotal} readOnly
                          placeholder={isExport ? 'Total' : 'Total incl. GST'} aria-label={isExport ? 'Line total' : 'Line total including GST'}
                          title={isExport ? 'Qty × Price/unit' : `Qty × Price/unit + GST${row.subtotal ? ` (before GST: ${currencySymbol}${Number(row.subtotal).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })})` : ''}`}
                          style={{ ...sheetInput, background: 'rgba(0,0,0,0.04)', color: '#57534e' }} />
                        </>}
                        <button type="button" onClick={() => removeItemRow(idx)} aria-label="Remove line item" style={sheetBtn('ghost', '#DC2626')}><SheetIcon name="trash" size={16} /></button>
                      </div>
                      <textarea
                        {...(idx === 0 ? { 'data-tour': 'quot-item-details' } : {})}
                        value={row.details}
                        onChange={(e) => updateItemRow(idx, 'details', e.target.value)}
                        rows={row.details.includes('\n') ? 3 : 1}
                        placeholder="Details (optional) — printed under the item, one per line, e.g. Total 1 year warranty"
                        style={{ ...sheetInput, marginTop: 4, fontSize: 12, resize: 'vertical', minHeight: 32 }}
                      />
                      {rowErr && (
                        <p style={fieldErrorTextStyle}>
                          {[rowErr.product, rowErr.application, rowErr.description, rowErr.quantity, rowErr.unit_price, rowErr.gst_percent].filter(Boolean).join(' ')}
                        </p>
                      )}
                    </div>
                    )
                  })}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginTop: 8, flexWrap: 'wrap' }}>
                  <button type="button" onClick={addItemRow} style={sheetBtn('secondary', SHEET.INK)}><SheetIcon name="plus" size={15} />Add Line Item</button>
                </div>
                {fieldErrors.items && <p style={fieldErrorTextStyle}>{fieldErrors.items}</p>}
                {isLumpSum && (
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12, marginTop: 12 }}>
                    <SF label={<>Total Price ({currencySymbol}) <Req /></>} tourId="quot-lump-sum-price">
                      <input type="number" min={0} value={form.price} onChange={(e) => setForm((f) => ({ ...f, price: e.target.value }))} placeholder="Price for the whole offer, before GST" style={{ ...sheetInput, ...errInputStyle(!!fieldErrors.price) }} />
                      {fieldErrors.price && <p style={fieldErrorTextStyle}>{fieldErrors.price}</p>}
                    </SF>
                    {!isExport && (
                      <SF label="GST %" tourId="quot-lump-sum-gst">
                        <input type="number" min={0} max={100} value={form.lump_sum_gst_percent} onChange={(e) => setForm((f) => ({ ...f, lump_sum_gst_percent: e.target.value }))} placeholder="e.g. 18" style={{ ...sheetInput, ...errInputStyle(!!fieldErrors.lump_sum_gst_percent) }} />
                        {fieldErrors.lump_sum_gst_percent && <p style={fieldErrorTextStyle}>{fieldErrors.lump_sum_gst_percent}</p>}
                      </SF>
                    )}
                  </div>
                )}
                {discountAmount > 0 && (
                  <p style={{ marginTop: 10, fontSize: 12.5, color: '#57534e', textAlign: 'right' }}>
                    Discount ({form.discount_type === 'percent' ? `${form.discount}%` : `${currencySymbol}${form.discount}`}): -{currencySymbol}{discountAmount.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </p>
                )}
                <p style={{ marginTop: discountAmount > 0 ? 2 : 10, fontSize: 13.5, fontWeight: 700, color: '#1f1108', textAlign: 'right' }}>
                  Grand Total: {currencySymbol}{grandTotal.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </p>
              </div>
              </SheetSection>

              <SheetSection icon="doc" title="Terms">
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12 }}>
                <SF label={<>Quote Validity Date <Req /></>} tourId="quot-valid-until">
                  <DateField value={form.valid_until} onChange={(v) => setForm((f) => ({ ...f, valid_until: v }))} style={errInputStyle(!!fieldErrors.valid_until)} />
                  {fieldErrors.valid_until && <p style={fieldErrorTextStyle}>{fieldErrors.valid_until}</p>}
                </SF>
                {!isLumpSum && <SF label="Discount" tourId="quot-discount">
                  <div style={{ display: 'flex', gap: 6 }}>
                    <input type="number" min={0} value={form.discount} onChange={(e) => setForm((f) => ({ ...f, discount: e.target.value }))} placeholder="0" style={{ ...sheetInput, ...errInputStyle(!!fieldErrors.discount) }} />
                    <Select value={form.discount_type} onChange={(e) => setForm((f) => ({ ...f, discount_type: e.target.value }))} style={{ ...sheetInput, width: 90, flex: '0 0 90px' }}>
                      <option value="percent">%</option>
                      <option value="flat">{isExport ? 'USD' : 'INR'}</option>
                    </Select>
                  </div>
                  {fieldErrors.discount && <p style={fieldErrorTextStyle}>{fieldErrors.discount}</p>}
                </SF>}
              </div>
              {/* One rich-text editor for all terms (2026-11-18): written or pasted in the user's own format,
                  reused from an earlier quotation or a saved payment term, saved whole with the quotation. */}
              <SF label={<>Terms &amp; Conditions <Req /></>} tourId="quot-terms">
                {termsSources.length > 0 && (
                  <div style={{ marginBottom: 6 }} data-tour="quot-terms-reuse">
                    <SearchableSelect
                      value=""
                      onChange={reuseTerms}
                      ariaLabel="Reuse terms"
                      placeholder="Reuse terms from an earlier quotation or a saved payment term…"
                      options={termsSources.map((s) => ({ value: s.key, label: s.label, description: s.description, group: s.group }))}
                    />
                  </div>
                )}
                <div style={{ borderRadius: 10, ...(fieldErrors.terms_html ? { boxShadow: '0 0 0 1px #DC2626' } : {}) }}>
                  <RichTextEditor
                    value={form.terms_html}
                    onChange={(v) => setForm((f) => ({ ...f, terms_html: v }))}
                    placeholder={'Write or paste the terms in your own format, e.g.\n1. Price basis: Ex-works Faridabad\n2. Payment: 30% advance, 70% before dispatch\n3. Warranty: 12 months from commissioning'}
                    minHeight={220}
                    tourId="quot-terms-editor"
                  />
                </div>
                <p style={{ fontSize: 12, color: '#78716c', margin: '6px 0 0' }}>
                  Numbered clauses, bullet points, bold text and paragraphs print on the {isLumpSum ? 'Commercial Offer' : 'quotation'} exactly as written here.
                </p>
                {fieldErrors.terms_html && <p style={fieldErrorTextStyle}>{fieldErrors.terms_html}</p>}
                <ConfirmDialog
                  open={!!reusePending}
                  title="Replace the Terms & Conditions?"
                  message={`The terms written in the editor will be replaced with the terms of ${reusePending?.label || 'the selected source'}. You can edit them after.`}
                  confirmLabel="Replace"
                  danger={false}
                  onConfirm={() => { const h = reusePending?.html || ''; setReusePending(null); setForm((f) => ({ ...f, terms_html: h })) }}
                  onCancel={() => setReusePending(null)}
                />
              </SF>
              </div>
              </SheetSection>
            </form>
            </FormSheet>
          )}
        </div>
      )}
      {quotations.length === 0 ? (
        <p style={{ fontSize: 13, color: '#a8a29e' }}>No quotations yet.</p>
      ) : (
        quotations.map((q, qIdx) => (
          <div key={q.id} data-tour={qIdx === 0 ? 'quot-card' : undefined} style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, padding: '12px 16px', borderRadius: 12, background: 'rgba(255,255,255,.16)', backdropFilter: 'blur(28px)', WebkitBackdropFilter: 'blur(28px)', border: '1px solid rgba(255,255,255,.24)', boxShadow: '0 12px 32px rgba(15,23,42,0.16), 0 2px 6px rgba(15,23,42,.08), inset 0 1px 0 rgba(255,255,255,.35)' }}>
            <div style={{ flex: 1, minWidth: 240 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginBottom: 2 }}>
                <p style={{ fontSize: 13, fontWeight: 600, color: '#1f1108', margin: 0 }}>
                  {q.quot_number} · {q.quotation_type}
                </p>
                {(quotRevisions[q.id]?.length || 0) > 0 && (
                  <RevisionSelector
                    revisions={quotRevisions[q.id]}
                    selectedId={selectedQuotRev[q.id] ?? null}
                    onSelect={(id) => setSelectedQuotRev((m) => ({ ...m, [q.id]: id }))}
                  />
                )}
              </div>
              {selectedQuotRev[q.id] != null && (() => {
                const rev = quotRevisions[q.id]?.find((r) => r.id === selectedQuotRev[q.id])
                if (!rev) return null
                return (
                  <div style={{ marginBottom: 6, padding: '6px 10px', borderRadius: 8, background: 'rgba(255,122,69,0.06)', border: '1px dashed rgba(255,122,69,0.3)' }}>
                    {rev.changes.map((c, i) => (
                      <p key={i} style={{ fontSize: 12, margin: i === 0 ? 0 : '2px 0 0', whiteSpace: 'pre-line' }}>
                        <strong>{quotationRevisionFieldLabel(c.field)}:</strong>{' '}
                        <span style={{ color: '#b91c1c', textDecoration: 'line-through' }}>{revValue(c.field, c.old)}</span>
                        {' → '}
                        <span style={{ color: '#166534', fontWeight: 600 }}>{revValue(c.field, c.new)}</span>
                      </p>
                    ))}
                  </div>
                )
              })()}
              <p style={{ fontSize: 12.5, color: '#57534e', margin: 0, display: 'flex', alignItems: 'center', gap: 4, flexWrap: 'wrap' }}>
                {q.client_name || '—'} · {q.delivery_time || '—'}
                {q.valid_until && ` · Valid till: ${formatDate(q.valid_until)}`}{q.submitted_date && ` · Submitted: ${formatDate(q.submitted_date)}`}
                {seeQuotePrices && q.discount != null && ` · Discount: ${q.discount_type === 'flat' ? (q.quotation_type === 'Export' ? 'USD ' : 'INR ') : ''}${q.discount}${q.discount_type === 'flat' ? '' : '%'}`}
              </p>
              <QuotationStatusBar parent={parent} quot={q} canModify={canModifyQuot(q)} canSubmit={quotOpen(q) && canFeature('crm', 'inquiries_tenders', 'quotations', 'submit')} canWork={canFeature('crm', 'inquiries_tenders', 'quotations', 'edit')} onChanged={load} tour={qIdx === 0} />
              {q.quote_conditions && <p style={{ fontSize: 12, color: '#57534e', margin: '2px 0 0' }}>Conditions: {q.quote_conditions}</p>}
              {q.client_contact_name && (
                <p style={{ fontSize: 12, color: '#57534e', margin: '2px 0 0' }}>
                  Contact: {q.client_contact_name}{q.client_contact_email && ` · ${q.client_contact_email}`}{q.client_contact_phone && ` · ${q.client_contact_phone}`}
                </p>
              )}
              {q.pricing_mode === 'lumpsum' && (
                <div style={{ marginTop: 8, fontSize: 12 }}>
                  <ol style={{ margin: 0, paddingLeft: 18, color: '#1f1108' }}>
                    {q.items.map((it: QuotationLineItem) => (
                      <li key={it.id}>{it.description || '—'}{it.model_number && ` · Model - ${it.model_number}`}{it.quantity != null && ` · Qty ${it.quantity}`}{it.details && <div style={{ color: '#78716c', whiteSpace: 'pre-line' }}>{it.details}</div>}</li>
                    ))}
                  </ol>
                  {seeQuotePrices && <p style={{ margin: '6px 0 0', fontWeight: 600, color: '#1f1108' }}>
                    Total Price: {q.quotation_type === 'Export' ? '$' : '₹'}{fmtAmount(q.price)}{q.quotation_type !== 'Export' && q.lump_sum_gst_percent != null && ` + ${q.lump_sum_gst_percent}% GST`}
                  </p>}
                </div>
              )}
              {q.pricing_mode !== 'lumpsum' && q.items.length > 0 && (
                <div style={{ marginTop: 8, overflowX: 'auto' }}>
                  <table style={{ borderCollapse: 'collapse', fontSize: 12 }}>
                    <thead>
                      <tr style={{ color: '#78716c' }}>
                        <th style={{ textAlign: 'left', padding: '2px 10px 2px 0' }}>Description <RowCount count={q.items.length} /></th>
                        <th style={{ textAlign: 'left', padding: '2px 10px' }}>Model No.</th>
                        <th style={{ textAlign: 'right', padding: '2px 10px' }}>Qty</th>
                        {seeQuotePrices && <th style={{ textAlign: 'right', padding: '2px 10px' }}>Price/Unit</th>}
                        {q.quotation_type !== 'Export' && <th style={{ textAlign: 'right', padding: '2px 10px' }}>GST %</th>}
                        {seeQuotePrices && <th style={{ textAlign: 'right', padding: '2px 10px' }}>Subtotal</th>}
                        {seeQuotePrices && <th style={{ textAlign: 'right', padding: '2px 0 2px 10px' }}>Total</th>}
                      </tr>
                    </thead>
                    <tbody>
                      {q.items.map((it: QuotationLineItem) => (
                        <tr key={it.id}>
                          <td style={{ padding: '2px 10px 2px 0' }}>{it.description || '—'}{it.details && <div style={{ color: '#78716c', whiteSpace: 'pre-line' }}>{it.details}</div>}</td>
                          <td style={{ padding: '2px 10px' }}>{it.model_number || '—'}</td>
                          <td style={{ textAlign: 'right', padding: '2px 10px' }}>{it.quantity ?? '—'}</td>
                          {seeQuotePrices && <td style={{ textAlign: 'right', padding: '2px 10px' }}>{fmtAmount(it.unit_price)}</td>}
                          {q.quotation_type !== 'Export' && <td style={{ textAlign: 'right', padding: '2px 10px' }}>{it.gst_percent ?? '—'}</td>}
                          {seeQuotePrices && <td style={{ textAlign: 'right', padding: '2px 10px' }}>{fmtAmount(it.subtotal)}</td>}
                          {seeQuotePrices && <td style={{ textAlign: 'right', padding: '2px 0 2px 10px' }}>{fmtAmount(it.total)}</td>}
                        </tr>
                      ))}
                    </tbody>
                    {seeQuotePrices && <tfoot>
                      {(() => {
                        const qItemsTotal = q.items.reduce((sum, it) => sum + (Number(it.total) || 0), 0)
                        const qDiscount = q.discount ? (q.discount_type === 'flat' ? Number(q.discount) : qItemsTotal * (Number(q.discount) / 100)) : 0
                        const span = q.quotation_type !== 'Export' ? 6 : 5
                        return (
                          <>
                            {qDiscount > 0 && (
                              <tr>
                                <td colSpan={span} style={{ textAlign: 'right', padding: '4px 10px 0 0', color: '#57534e' }}>Discount{q.discount_type === 'flat' ? '' : ` (${q.discount}%)`}</td>
                                <td style={{ textAlign: 'right', padding: '4px 0 0 10px', color: '#57534e' }}>-{fmtAmount(qDiscount)}</td>
                              </tr>
                            )}
                            <tr>
                              <td colSpan={span} style={{ textAlign: 'right', padding: '4px 10px 0 0', fontWeight: 600, color: '#1f1108' }}>Grand Total</td>
                              <td style={{ textAlign: 'right', padding: '4px 0 0 10px', fontWeight: 600, color: '#1f1108' }}>{fmtAmount(qItemsTotal - qDiscount)}</td>
                            </tr>
                          </>
                        )
                      })()}
                    </tfoot>}
                  </table>
                </div>
              )}
              {q.terms_html ? (
                <details style={{ marginTop: 6 }}>
                  <summary style={{ fontSize: 12, fontWeight: 600, color: '#57534e', cursor: 'pointer' }}>Terms &amp; Conditions</summary>
                  <RichText html={q.terms_html} style={{ fontSize: 12, color: '#44403c', marginTop: 4 }} />
                </details>
              ) : <>
                {q.payment_terms && <p style={{ fontSize: 12, color: '#57534e', margin: '4px 0 0' }}>Payment: {q.payment_terms}</p>}
                {q.notes && <p style={{ fontSize: 12, color: '#57534e', margin: '2px 0 0' }}>{q.notes}</p>}
              </>}
              {seeQuotePrices && <ManagedDocumentPanel entityType="crm_quotation" entityId={q.id} revision={q.revision_number} canModify={canModifyQuot(q) && ['draft', 'submitted'].includes(q.status || 'draft')}recordLabel="quotation" downloadName={q.quot_number || `Quotation-${q.id}`} />}
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6, flexShrink: 0 }}>
              {canFeature('crm', 'inquiries_tenders', 'quotations', 'print') && seeQuotePrices && <button onClick={() => downloadPdf(q)} disabled={downloadingId === q.id} data-tour={qIdx === 0 ? 'quot-download-pdf-btn' : undefined} style={{ ...smallSecondaryBtnStyle, opacity: downloadingId === q.id ? 0.7 : 1 }}>
                {downloadingId === q.id ? 'Generating…' : 'Download PDF'}
              </button>}
              {/* Finalised (approved and later) quotations are locked for everyone — a new offer is + Create Quote. */}
              {canCreateQuote && q.status !== 'draft' && (
                <button onClick={() => startRevise(q, true)} data-tour={qIdx === 0 ? 'quot-new-revision-btn' : undefined} style={{ ...smallSecondaryBtnStyle }}>
                  Create revision from this quotation
                </button>
              )}
              {/* Edit only while draft: a quotation awaiting approval must be withdrawn first (status bar), else the save is refused. */}
              {canModifyQuot(q) && (q.status || 'draft') === 'draft' && (
                <button onClick={() => startRevise(q)} data-tour={qIdx === 0 ? 'quot-revise-btn' : undefined} style={{ ...smallSecondaryBtnStyle }}>
                  Edit
                </button>
              )}
              {isAdminQ && !['draft', 'submitted'].includes(q.status || 'draft') && (
                <button onClick={() => setAdminEditFor(q)} data-tour={qIdx === 0 ? 'quot-admin-edit-btn' : undefined} title="Edit this finalised quotation anyway — needs a reason; saving makes it a draft revision that needs approval again." style={{ ...smallSecondaryBtnStyle }}>
                  Edit (admin)
                </button>
              )}
              {/* Quotations are legal offers: only an admin deletes one (the server also refuses one an order was raised from). */}
              {isAdminQ && canFeature('crm', 'inquiries_tenders', 'quotations', 'delete') && (
                <button onClick={() => setDeletingQuot(q)} data-tour={qIdx === 0 ? 'quot-delete-btn' : undefined} style={{ ...smallDangerBtnStyle }}>
                  Delete
                </button>
              )}
            </div>
          </div>
        ))
      )}
      <ConfirmDialog
        open={!!deletingQuot}
        title={`Delete ${deletingQuot?.quot_number || 'this quotation'}?`}
        message={`Quotation ${deletingQuot?.quot_number || ''} and its revision history are removed; its number is never re-used. A quotation an order was raised from can't be deleted. This cannot be undone.`}
        onConfirm={() => deletingQuot && deleteQuot(deletingQuot)}
        onCancel={() => setDeletingQuot(null)}
      />
      <ReasonSheet
        open={!!adminEditFor}
        title={`Edit ${adminEditFor?.quot_number || 'quotation'} (admin)`}
        subtitle={`Admin override: ${adminEditFor?.quot_number || 'this quotation'} is finalised (${adminEditFor?.status || ''}). Saving the edit makes it a new draft revision that needs approval again before it is sent.`}
        label="Reason for admin override"
        requireValue
        danger={false}
        confirmLabel="Continue to edit"
        hint="At least 10 characters. It is recorded in the audit log when you save."
        onConfirm={(reason) => {
          if (reason.length < 10) return 'Write at least 10 characters — why this finalised quotation must change.'
          const q = adminEditFor
          setAdminEditFor(null)
          if (q) { startRevise(q); setOverrideReason(reason) }
        }}
        onCancel={() => setAdminEditFor(null)}
      />
      <MessageDialog open={!!pdfError} variant="error" title="Download Failed" message={pdfError} onClose={() => setPdfError('')} />
      <MessageDialog open={!!tabError} variant="error" title={tabError?.title || 'Quotation Action Failed'} message={tabError?.message || ''} onClose={() => setTabError(null)} />
    </div>
  )
}

const QUOTATION_REVISION_FIELD_LABELS: Record<string, string> = {
  quotation_type: 'Quotation Type', gst_type: 'GST Type', quote_date: 'Date of Quote', technical_offer_id: 'Technical Offer',
  client_name: 'Customer/Client', client_contact_name: 'Contact Person', client_contact_email: 'Contact Email', client_contact_phone: 'Contact Phone',
  valid_until: 'Quote Validity', pricing_mode: 'Pricing', price: 'Total Price', lump_sum_gst_percent: 'GST % (lump sum)',
  delivery_time: 'Delivery Time', payment_terms: 'Payment Terms', discount: 'Discount', discount_type: 'Discount Type',
  quote_conditions: 'Quote Conditions', notes: 'Notes', terms_html: 'Terms & Conditions', items: 'Line Items',
}

// Rich-text terms show as their plain text in the change history, not as HTML.
function revValue(field: string, v: unknown): string {
  const s = v == null ? '' : field === 'terms_html' ? stripHtml(String(v)) : String(v)
  return s.trim() === '' ? '(empty)' : s
}

function quotationRevisionFieldLabel(field: string): string {
  // Revisions saved before full revision recorded per-line price changes as item_<id>_unit_price.
  if (field.startsWith('item_') && field.endsWith('_unit_price')) return 'Price'
  return QUOTATION_REVISION_FIELD_LABELS[field] || field
}

function DocumentsTab({ inquiry, canModify }: { inquiry: Inquiry; canModify: boolean; isAdmin: boolean }) {
  const [documents, setDocuments] = useState<CrmDocument[]>([])
  const [quotations, setQuotations] = useState<QuotationItem[]>([])
  const [error, setError] = useState<string | string[]>('')
  const [loadError, setLoadError] = useState<string | string[]>('')
  const [docSearch, setDocSearch] = useState('')

  const load = () => crmApi.listDocuments({ related_module: 'inquiry', related_id: inquiry.id })
    .then(setDocuments)
    .catch((err) => setLoadError(extractErrorMessages(err, 'Could not load the documents of this inquiry. Reload the page; if it persists, check that you still have CRM access.')))
  useEffect(() => { load() }, [inquiry.id]) // eslint-disable-line react-hooks/exhaustive-deps
  // Quotations are generated documents: listed under Internal Documents and
  // opened as their current PDF of record (Word edits included), never a stale copy.
  const { canFeature: canFeatureDocs } = useCan()
  // Their PDF is the priced offer: needs Quotations › Print and quotation prices.
  const seeQuotationDocs = canFeatureDocs('crm', 'inquiries_tenders', 'quotations', 'view')
    && canFeatureDocs('crm', 'inquiries_tenders', 'quotations', 'print') && seesQuotationPrices(canFeatureDocs)
  useEffect(() => {
    if (!seeQuotationDocs) return
    crmApi.listQuotations(inquiry.id)
      .then(setQuotations)
      .catch((err) => setLoadError(extractErrorMessages(err, 'Could not load the quotations of this inquiry for Internal Documents. Reload the page.')))
  }, [inquiry.id, seeQuotationDocs])

  const openQuotationPdf = async (q: QuotationItem) => {
    const tab = window.open('', '_blank')
    try {
      const blob = await crmApi.downloadQuotationPdf(inquiry.id, q.id)
      const url = URL.createObjectURL(blob)
      if (tab) tab.location.href = url
      else window.location.assign(url)
    } catch (err) {
      tab?.close()
      setError(extractErrorMessages(err, `Could not open quotation ${q.quot_number || q.id}. You need Inquiries & Tenders › Quotations › Print (and Prices & margins) to open quotation PDFs.`))
    }
  }

  const clientDocs = documents.filter((d) => d.folder_type === 'client')
  // Sent TOR PDFs are filed as internal; R&D's reply files and the files R&D shared with BD are listed with them.
  const internalDocs = documents.filter((d) => d.folder_type === 'internal' || d.doc_category === 'rnd_response' || !!d.shared_with_bd_at)

  const related = { module: 'inquiry' as const, id: inquiry.id, universalId: inquiry.universal_id, orgId: inquiry.org_id }

  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'flex-start', gap: 16 }}>
      <MessageDialog open={!!error} variant="error" title="Document Error" message={error} onClose={() => setError('')} />
      <MessageDialog open={!!loadError} variant="error" title="Cannot Load Documents" message={loadError} onClose={() => setLoadError('')} />
      <DocumentSearch value={docSearch} onChange={setDocSearch} />
      <CrmDocumentFolder tourId="inq-docs-client" title="Client Documents" folderType="client" docs={clientDocs} related={related} canModify={canModify} onUploaded={load} setError={setError} query={docSearch} sentToRnd={!!inquiry.technical_offer_sent_at} />
      <CrmDocumentFolder tourId="inq-docs-internal" title="Internal Documents" folderType="internal" docs={internalDocs} related={related} canModify={canModify} onUploaded={load} setError={setError} query={docSearch} sentToRnd={!!inquiry.technical_offer_sent_at}
        generated={(seeQuotationDocs ? quotations : []).map((q) => ({
          key: `quotation-${q.id}`,
          name: `${q.quot_number || `Quotation-${q.id}`}.pdf`,
          category: `Quotation${q.revision_number ? ` · rev ${q.revision_number}` : ''} · generated`,
          createdAt: q.created_at,
          open: () => openQuotationPdf(q),
        }))}
      />
    </div>
  )
}

function ActivitiesTab({ inquiry, org }: { inquiry: Inquiry; org: Organization | null }) {
  const { user } = useAuth()
  const { canFeature } = useCan()
  const [activities, setActivities] = useState<CrmActivity[]>([])
  const [showForm, setShowForm] = useState(false)
  const [editingActivity, setEditingActivity] = useState<CrmActivity | null>(null)
  const [viewingActivity, setViewingActivity] = useState<CrmActivity | null>(null)
  const [deletingActivity, setDeletingActivity] = useState<CrmActivity | null>(null)
  const [exportingMomId, setExportingMomId] = useState<number | null>(null)
  const [momError, setMomError] = useState<string | string[]>('')
  const [loadError, setLoadError] = useState<string | string[]>('')
  const [showMomExport, setShowMomExport] = useState(false)

  const load = () => crmApi.listActivities({ related_module: 'inquiry', related_id: inquiry.id })
    .then(setActivities)
    .catch((err) => setLoadError(extractErrorMessages(err, 'Could not load the follow-ups of this inquiry. Reload the page; if it persists, check that you still have CRM access.')))
  useEffect(() => { load() }, [inquiry.id]) // eslint-disable-line react-hooks/exhaustive-deps

  const exportMom = async (a: CrmActivity) => {
    setExportingMomId(a.id)
    setMomError('')
    try {
      const blob = await crmApi.exportActivityMom(a.id)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      const orgSlug = (org?.name || 'Activity').replace(/\s+/g, '_').replace(/\//g, '-')
      const dateSlug = (a.created_at || '').slice(0, 10).replace(/-/g, '') || 'undated'
      link.download = `MOM_${orgSlug}_${dateSlug}.docx`
      link.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setMomError(extractErrorMessages(err, 'MoM export failed.'))
    } finally {
      setExportingMomId(null)
    }
  }

  const startEdit = (a: CrmActivity) => {
    setEditingActivity(a)
    setShowForm(true)
  }

  const cancelForm = () => {
    setEditingActivity(null)
    setShowForm(false)
  }

  // Editing a follow-up (and its status): Follow-ups › Edit tick + the follow-up inside the CRM Edit scope
  // (default = its creator and the person it is assigned to).
  const canEditActivity = (a: CrmActivity) => canFeature('crm', 'inquiries_tenders', 'followups', 'edit') && activityChangeable(user, a)
  const changeStatus = (a: CrmActivity, status: string) => crmApi.updateActivity(a.id, { status }).then(load)
  // Closing a follow-up is confirmed first (it used to save on one click); Open / Hold save at once.
  const [closingActivity, setClosingActivity] = useState<CrmActivity | null>(null)
  const pickStatus = (a: CrmActivity, status: string) => (status === 'Closed' ? setClosingActivity(a) : changeStatus(a, status))

  const handleDelete = async () => {
    if (!deletingActivity) return
    await crmApi.deleteActivity(deletingActivity.id)
    setDeletingActivity(null)
    load()
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
        {canFeature('crm', 'inquiries_tenders', 'followups', 'create') && <button onClick={() => { setEditingActivity(null); setShowForm(true) }} data-tour="activity-add-btn" style={primaryBtnStyle}>+ Add Follow Up</button>}
        {canFeature('crm', 'inquiries_tenders', 'followups', 'print') && <button onClick={() => setShowMomExport(true)} data-tour="activity-export-meeting-mom-btn" style={secondaryBtnStyle}>Export Meeting MOM</button>}
      </div>
      <MessageDialog open={!!momError} variant="error" title="Cannot Save Follow Up" message={momError} onClose={() => setMomError('')} />
      <MessageDialog open={!!loadError} variant="error" title="Cannot Load Follow Ups" message={loadError} onClose={() => setLoadError('')} />
      <MomExportDialog
        open={showMomExport}
        onClose={() => setShowMomExport(false)}
        orgId={inquiry.org_id}
        orgName={org?.name}
        activities={activities}
        onExportDocx={(payload) => crmApi.exportInquiryMom(inquiry.id, payload)}
        onExportPdf={(payload) => crmApi.exportInquiryMomPdf(inquiry.id, payload)}
      />
      {showForm && (
        <ActivityForm
          initial={editingActivity || { org_id: inquiry.org_id, related_module: 'inquiry', related_id: inquiry.id, universal_id: inquiry.universal_id }}
          submitLabel={editingActivity ? 'Save Changes' : 'Add Follow Up'}
          onCancel={cancelForm}
          onSubmit={async (payload, photos) => {
            const saved = editingActivity
              ? await crmApi.updateActivity(editingActivity.id, payload)
              : await crmApi.createActivity(payload)
            if (photos.length) await crmApi.uploadActivityAttachments(saved.id, photos)
            cancelForm()
            load()
          }}
        />
      )}
      {activities.length === 0 ? (
        <p style={{ fontSize: 13, color: '#a8a29e' }}>No follow-ups logged.</p>
      ) : (
        activities.map((a, idx) => (
          <div key={a.id} data-tour={idx === 0 ? 'inq-followups-list' : undefined} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 16px', borderRadius: 12, background: 'rgba(255,255,255,.16)', backdropFilter: 'blur(28px)', WebkitBackdropFilter: 'blur(28px)', border: '1px solid rgba(255,255,255,.24)', boxShadow: '0 12px 32px rgba(15,23,42,0.16), 0 2px 6px rgba(15,23,42,.08), inset 0 1px 0 rgba(255,255,255,.35)' }}>
            <div>
              <p style={{ fontSize: 13, fontWeight: 600, color: '#1f1108', margin: '0 0 2px' }}>
                {a.activity_type || 'Activity'} {a.assigned_to && <span title={`Contact Person: ${a.assigned_to}`} style={{ fontWeight: 500, color: '#78716c' }}>· {a.assigned_to}</span>}
                {a.created_at && <span title={`Created: ${new Date(a.created_at).toLocaleString('en-GB')}`} style={{ fontWeight: 500, color: '#a8a29e' }}> · {new Date(a.created_at).toLocaleString('en-GB')}</span>}
              </p>
              {(a.contact_details || []).length > 0 && (
                <p style={{ fontSize: 11.5, color: '#78716c', margin: '0 0 4px' }}>
                  {a.contact_details!.map((c, i) => (
                    <span key={i}>
                      {i > 0 && ' · '}
                      {c.name}{c.designation && ` (${c.designation})`}{c.mobile && ` · ${c.mobile}`}{c.email && ` · ${c.email}`}
                    </span>
                  ))}
                </p>
              )}
              {a.mom_items?.length ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginTop: 4 }}>
                  {a.mom_items.map((item, i) => (
                    <div key={i} style={{ fontSize: 12, color: '#57534e' }}>
                      <span style={{ fontWeight: 600, color: '#a8a29e' }}>{i + 1}.</span> {item.observation || '—'}
                      {item.action_plan && <span> · Action Plan: {item.action_plan}</span>}
                      <span> · Responsibility: {item.responsibility || '—'}</span>
                      <span> · Target: {item.target_date ? formatDate(item.target_date) : '—'}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <>
                  {a.remarks ? <RichText html={a.remarks} style={{ fontSize: 12, color: '#57534e' }} /> : <p style={{ fontSize: 12, color: '#57534e', margin: 0 }}>—</p>}
                  <p style={{ fontSize: 11.5, color: '#a8a29e', margin: '2px 0 0' }}>Due: {a.next_followup || 'To Be Decided'}</p>
                  {a.action_plan && (
                    <div style={{ marginTop: 2 }}>
                      <span style={{ fontSize: 12, color: '#78716c', fontWeight: 600 }}>Action Plan: </span>
                      <RichText html={a.action_plan} style={{ fontSize: 12, color: '#78716c', display: 'inline' }} />
                    </div>
                  )}
                </>
              )}
              <ActivityPhotos attachments={a.attachments} />
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <button onClick={() => setViewingActivity(a)} data-tour={idx === 0 ? 'activity-row-view-btn' : undefined} style={{ ...smallSecondaryBtnStyle }}>View</button>
              {canEditActivity(a) && <button onClick={() => startEdit(a)} data-tour={idx === 0 ? 'activity-row-edit-btn' : undefined} style={{ ...smallSecondaryBtnStyle }}>Edit</button>}
              {canEditActivity(a) && <ChangeStatusButton currentStatus={a.status || FOLLOW_UP_STATUSES[0]} statuses={FOLLOW_UP_STATUSES} onSelect={(s) => pickStatus(a, s)} tourId={idx === 0 ? 'inq-followup-change-status-btn' : undefined} />}
              {canFeature('crm', 'inquiries_tenders', 'followups', 'print') && <button disabled={exportingMomId === a.id} onClick={() => exportMom(a)} data-tour={idx === 0 ? 'activity-row-export-mom-btn' : undefined} style={{ ...smallSecondaryBtnStyle, opacity: exportingMomId === a.id ? 0.7 : 1 }}>
                {exportingMomId === a.id ? 'Exporting…' : 'Export MoM'}
              </button>}
              {canFeature('crm', 'inquiries_tenders', 'followups', 'delete') && !!user && (user.role === 'admin' || a.created_by_id == null || a.created_by_id === user.id) && (
                <button onClick={() => setDeletingActivity(a)} data-tour={idx === 0 ? 'activity-row-delete-btn' : undefined} style={{ ...smallDangerBtnStyle }}>Delete</button>
              )}
            </div>
          </div>
        ))
      )}

      <ActivityViewDialog activity={viewingActivity} onClose={() => setViewingActivity(null)} />

      <ConfirmDialog
        open={!!deletingActivity}
        title="Delete this follow-up?"
        message="Delete this follow-up entry? This action cannot be undone."
        onConfirm={handleDelete}
        onCancel={() => setDeletingActivity(null)}
      />
      <ConfirmDialog
        open={!!closingActivity}
        title="Close this follow-up?"
        message={`Mark the follow-up "${closingActivity?.subject || closingActivity?.activity_type || ''}" as Closed? It leaves the open follow-up lists; you can set it back to Open later.`}
        confirmLabel="Close follow-up"
        danger={false}
        onConfirm={() => { const a = closingActivity; setClosingActivity(null); if (a) changeStatus(a, 'Closed') }}
        onCancel={() => setClosingActivity(null)}
      />
    </div>
  )
}

function ChangeStatusButton({ currentStatus, statuses, onSelect, tourId }: { currentStatus: string; statuses: string[]; onSelect: (s: string) => void; tourId?: string }) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const menuRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const onClick = (e: MouseEvent) => {
      const t = e.target as Node
      if (ref.current && !ref.current.contains(t) && !menuRef.current?.contains(t)) setOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [open])

  return (
    <div ref={ref} data-tour={tourId} style={{ position: 'relative' }}>
      <button type="button" onClick={() => setOpen((v) => !v)} style={{ ...smallSecondaryBtnStyle }}>Change Status</button>
      <AnchoredMenu anchorRef={ref} menuRef={menuRef} open={open}>
          {statuses.map((s) => {
            const active = s === currentStatus
            return (
              <div
                key={s}
                onClick={active ? undefined : () => { onSelect(s); setOpen(false) }}
                style={{ padding: '8px 12px', borderRadius: 8, fontSize: 12.5, fontWeight: active ? 700 : 500, color: active ? '#FF7A45' : '#1f1108', cursor: active ? 'default' : 'pointer', background: active ? 'rgba(255,122,69,0.1)' : 'transparent' }}
                onMouseEnter={(e) => { if (!active) e.currentTarget.style.background = 'rgba(0,0,0,0.04)' }}
                onMouseLeave={(e) => { e.currentTarget.style.background = active ? 'rgba(255,122,69,0.1)' : 'transparent' }}
              >
                {s}
              </div>
            )
          })}
      </AnchoredMenu>
    </div>
  )
}

type TimelineEntry = {
  key: string
  kind: 'created' | 'updated' | 'deleted' | 'stage' | 'followup' | 'quotation' | 'info' | 'email' | 'email_failed' | 'rnd_query'
  title: string
  detail?: string
  by?: string
  date: string | null
}

const TIMELINE_KIND_STYLE: Record<TimelineEntry['kind'], { bg: string; text: string; label: string }> = {
  created: { bg: 'rgba(34,197,94,0.12)', text: '#16a34a', label: 'Created' },
  updated: { bg: 'rgba(37,99,235,0.1)', text: '#1d4ed8', label: 'Updated' },
  deleted: { bg: 'rgba(220,38,38,0.1)', text: '#b91c1c', label: 'Deleted' },
  stage: { bg: 'rgba(139,92,246,0.12)', text: '#7c3aed', label: 'Stage' },
  followup: { bg: 'rgba(249,115,22,0.12)', text: '#c2410c', label: 'Follow Up' },
  quotation: { bg: 'rgba(234,179,8,0.14)', text: '#a16207', label: 'Quotation' },
  info: { bg: 'rgba(99,102,241,0.12)', text: '#4338ca', label: 'Info Update' },
  email: { bg: 'rgba(13,148,136,0.12)', text: '#0f766e', label: 'Email Sent' },
  email_failed: { bg: 'rgba(220,38,38,0.1)', text: '#b91c1c', label: 'Email Failed' },
  rnd_query: { bg: 'rgba(124,58,237,0.12)', text: '#6d28d9', label: 'R&D Query' },
}

function auditActionKind(action: string): TimelineEntry['kind'] {
  if (action === 'rnd_asked_details') return 'rnd_query'
  if (action === 'created') return 'created'
  if (action === 'deleted') return 'deleted'
  if (action.endsWith('_sent')) return 'email'
  if (action.endsWith('_failed')) return 'email_failed'
  return 'updated'
}

function escapeHtml(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

/**
 * Renders a spec revision's field-level changes as "old → new" lines for the Timeline detail.
 * When only one field changed, its label is already the entry's title, so it's dropped here
 * to avoid repeating it twice; with multiple fields each line is prefixed with its label.
 */
function specRevisionDetailHtml(changes: { field: string; old: unknown; new: unknown }[]): string {
  const single = changes.length === 1
  return changes.map((c) => {
    const label = AUDIT_FIELD_LABELS[c.field] || c.field
    const oldText = c.old == null || String(c.old).trim() === '' ? '(empty)' : String(c.old)
    const newText = c.new == null || String(c.new).trim() === '' ? '(empty)' : String(c.new)
    const prefix = single ? '' : `<strong>${escapeHtml(label)}:</strong> `
    return `<div>${prefix}<span style="color:#b91c1c;text-decoration:line-through;">${escapeHtml(oldText)}</span> → <span style="color:#166534;font-weight:600;">${escapeHtml(newText)}</span></div>`
  }).join('')
}

const AUDIT_FIELD_LABELS: Record<string, string> = {
  product_category: 'Category', product: 'Product', quantity: 'Quantity',
  required_delivery_date: 'Required Delivery Date', delivery_location: 'Delivery Location',
  inspection_req: 'Inspection Requirement', warranty_req: 'Warranty Requirement', product_spec: 'Customer Requirement',
  requirement_desc: 'Requirement Summary', project_details: 'Project Details',
  railway_zone: 'Railway Zone', division: 'Division', lead_source: 'Lead Source', bd_owner: 'BD Owner',
  sales_engineer: 'Sales Engineer', status: 'Status', current_stage: 'Stage', current_status_note: 'Current Status', budget: 'Budget',
  expected_value: 'Expected Value', probability: 'Probability', expected_order_date: 'Expected Order Date',
  priority: 'Customer Requirement Priority', next_followup_date: 'Follow-up Date', followup_priority: 'Follow-up Priority',
  followup_assigned_to: 'Follow-up Assigned To', followup_remarks: 'Follow-up Remarks',
  org_id: 'Customer Organization', org_contact_id: 'Contact',
}

/**
 * Audit summaries were historically stored as free text, e.g. "Name updated: field1, field2."
 * The name is shown separately in the meta line, and the "Updated" badge already says what
 * happened — so this cleans the title down to just the field list, with field names labeled.
 */
function cleanAuditTitle(summary: string | null, actor: string | null | undefined): string | null {
  if (!summary) return summary
  let s = summary
  if (actor && s.startsWith(actor)) s = s.slice(actor.length).replace(/^\s+/, '')
  s = s.replace(/^updated:\s*/i, '').replace(/\.\s*$/, '')
  s = s.replace(/\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b/gi, (token) => AUDIT_FIELD_LABELS[token.toLowerCase()] || token)
  if (!s) return summary
  return s.charAt(0).toUpperCase() + s.slice(1)
}

// "Name (R&D) asked for more details on R1: question" → "Asked for more details on R1: question" (name is in the meta line).
function rndQueryTitle(summary: string | null, actor: string | null | undefined): string {
  let s = summary || 'R&D asked for more details'
  if (actor && s.startsWith(actor)) s = s.slice(actor.length).replace(/^\s*\(R&D\)\s*/, '')
  return s.charAt(0).toUpperCase() + s.slice(1)
}

function TimelineTab({ inquiryId }: { inquiryId: number }) {
  const { canFeature: canFeatureTl } = useCan()
  const seeQuotationsTl = canFeatureTl('crm', 'inquiries_tenders', 'quotations', 'view')
  const seeFollowupsTl = canFeatureTl('crm', 'inquiries_tenders', 'followups', 'view')
  const [entries, setEntries] = useState<TimelineEntry[] | null>(null)

  useEffect(() => {
    Promise.all([
      crmApi.getInquiryAudit(inquiryId),
      crmApi.listInquiryStages(inquiryId),
      seeFollowupsTl ? crmApi.listActivities({ related_module: 'inquiry', related_id: inquiryId }) : Promise.resolve([]),
      seeQuotationsTl ? crmApi.listQuotations(inquiryId) : Promise.resolve([]),
      crmApi.getInquirySpecRevisions(inquiryId),
    ]).then(([audit, stages, activities, quotations, specRevisions]) => {
      const merged: TimelineEntry[] = [
        // Generic "updated" audit rows carry no diff detail — every real edit now produces
        // a proper Info Update entry (below) instead, so a bare "Updated: field" row with
        // nothing else to show is just noise. Only created/deleted are worth keeping here.
        ...audit
          .filter((a: { action: string }) => a.action !== 'updated')
          .map((a: { id: number; action: string; summary: string | null; performed_by: string; performed_at: string | null }) => ({
            key: `audit-${a.id}`,
            kind: auditActionKind(a.action),
            // R&D's question is shown as written (no field-name relabelling of its text).
            title: a.action === 'rnd_asked_details' ? rndQueryTitle(a.summary, a.performed_by) : cleanAuditTitle(a.summary, a.performed_by) || `Inquiry ${a.action}`,
            by: a.performed_by,
            date: a.performed_at,
          })),
        ...specRevisions.map((r: SpecRevision) => ({
          key: `spec-${r.id}`,
          kind: 'info' as const,
          title: r.changes.map((c) => AUDIT_FIELD_LABELS[c.field] || c.field).join(', '),
          detail: specRevisionDetailHtml(r.changes),
          by: r.performed_by,
          date: r.performed_at,
        })),
        // "Inquiry created" is a pseudo-stage written at creation time, not a real
        // INQ_STAGES workflow stage — the audit "created" entry above already covers
        // that event, so showing it again here as a stage move is just a duplicate.
        ...stages
          .filter((s: CrmStageLogEntry) => s.stage !== 'Inquiry created')
          .map((s: CrmStageLogEntry) => ({
            key: `stage-${s.id}`,
            kind: 'stage' as const,
            title: `Moved to stage: ${s.stage}`,
            detail: s.notes,
            by: s.entered_by_name,
            date: s.created_at || null,
          })),
        ...activities.map((a: CrmActivity) => ({
          key: `followup-${a.id}`,
          kind: 'followup' as const,
          title: a.subject || a.contact_names?.join(', ') || a.activity_type || 'Follow Up',
          detail: a.remarks,
          by: a.created_by_name,
          date: a.activity_date || a.created_at || null,
        })),
        ...quotations.map((q: QuotationItem) => ({
          key: `quotation-${q.id}`,
          kind: 'quotation' as const,
          title: `Quotation ${q.quot_number || `Rev ${q.revision_number}`} generated`,
          // q.price is blanked by the server for a user without quotation prices.
          detail: q.price != null ? `₹${q.price.toLocaleString('en-IN')}${q.delivery_time ? ` · Delivery: ${q.delivery_time}` : ''}` : undefined,
          date: q.submitted_date || q.created_at || null,
        })),
      ]
      merged.sort((a, b) => new Date(b.date || 0).getTime() - new Date(a.date || 0).getTime())
      setEntries(merged)
    })
  }, [inquiryId, seeQuotationsTl, seeFollowupsTl])

  if (entries === null) return <p style={{ fontSize: 13, color: '#78716c' }}>Loading…</p>
  if (entries.length === 0) return <p style={{ fontSize: 13, color: '#a8a29e' }}>No timeline history yet.</p>

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {entries.map((e, idx) => (
        <div key={e.key} data-tour={idx === 0 ? 'inq-timeline-list' : undefined} style={{ padding: '12px 16px', borderRadius: 12, background: 'rgba(255,255,255,.16)', backdropFilter: 'blur(28px)', WebkitBackdropFilter: 'blur(28px)', border: '1px solid rgba(255,255,255,.24)', boxShadow: '0 12px 32px rgba(15,23,42,0.16), 0 2px 6px rgba(15,23,42,.08), inset 0 1px 0 rgba(255,255,255,.35)' }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 2, flexWrap: 'wrap' }}>
              <span style={{ fontSize: 10.5, fontWeight: 600, padding: '2px 7px', borderRadius: 6, background: TIMELINE_KIND_STYLE[e.kind].bg, color: TIMELINE_KIND_STYLE[e.kind].text }}>
                {TIMELINE_KIND_STYLE[e.kind].label}
              </span>
              <p style={{ fontSize: 13, fontWeight: 600, color: '#1f1108', margin: 0 }}>{e.title}</p>
            </div>
            <p style={{ fontSize: 11.5, color: '#a8a29e', margin: 0, whiteSpace: 'nowrap', flexShrink: 0 }}>
              {e.by || 'System'} · {formatDateTime(e.date)}
            </p>
          </div>
          {e.detail && <RichText html={e.detail} style={{ fontSize: 12, color: '#57534e', margin: '2px 0' }} />}
        </div>
      ))}
    </div>
  )
}
