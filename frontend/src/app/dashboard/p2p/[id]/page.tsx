'use client'

import { useEffect, useRef, useState, Fragment } from 'react'
import { useParams, useRouter, useSearchParams } from 'next/navigation'
import { useAuth } from '@/hooks/useAuth'
import { useCan } from '@/lib/permissions'
import FileViewDownload from '@/components/shared/FileViewDownload'

import { p2pApi, rfqApi, purchaseOrdersApi, storeApi, approvalsApi, poDeskApi } from '@/lib/api'
import { formatDate, formatDateTime } from '@/lib/format'
import { P2PRequest, RFQ, P2PPurchaseOrder, P2PRequestItemStockCheck, StoreItem, TrackerApproval, TrackerPo } from '@/types'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { itemOptionDetail } from '@/lib/itemOptions'
import Select from '@/components/shared/Select'
import { TEXT, GLASS, SHADOWS, BORDER } from '@/lib/theme'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import MessageDialog from '@/components/erp/MessageDialog'
import { extractErrorMessages } from '@/lib/validation'
import { userPoRoles, p2pRoleLabel } from '@/lib/p2pRoles'
import { secondaryBtnStyle, primaryBtnStyle, dangerBtnStyle, smallPrimaryBtnStyle, smallSecondaryBtnStyle, RowCount, inputStyle as sharedInputStyle, Pill, DetailCard, DetailSummary, DetailGroup, DetailRow, thStyle, numThStyle, tdStyle, numTdStyle, chipBtnStyle } from '@/components/shared/ui'
import P2PNav from '@/components/p2p/P2PNav'
import ApprovalPanel from '@/components/shared/ApprovalPanel'
import ServiceEntriesPanel from '@/components/p2p/ServiceEntriesPanel'
import ChangeDeliveryDialog from '@/components/p2p/ChangeDeliveryDialog'
import PoVendorActions from '@/components/p2p/PoVendorActions'
import AnchoredPopover from '@/components/shared/AnchoredPopover'
import OpenListButton from '@/components/shared/OpenListButton'
import UploadPODialog from '@/components/p2p/UploadPODialog'
import DiscardPoDraftDialog, { DiscardPoDraftTarget } from '@/components/p2p/DiscardPoDraftDialog'
import PrTracker from '@/components/p2p/PrTracker'
import QuickAddItemDialog from '@/components/store/QuickAddItemDialog'
import ApprovalStages from '@/components/shared/ApprovalStages'
import RecordLink, { RECORD_BASE } from '@/components/p2p/RecordLink'
import { useVisibility } from '@/lib/visibility'
import { VisSection, VisTd, VisTh } from '@/lib/visibilityComponents'
import { sampleHistory, sampleRequisition } from '@/lib/p2pPreviewSamples'
import { useRecordId, recordHref, recordPath, refOf } from '@/lib/recordRef'
import { OrderProjectChip } from '@/components/sales/ProjectUnitPicker'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import { FormSheet, SheetIcon, SheetIconName, Optional, Req, SHEET, sheetBtn, sheetInput, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { purposeLabel } from '@/lib/p2pPurpose'
import { PROJECT_HEAD_PURPOSES } from '@/components/p2p/ProjectHeadPicker'
import PoNo, { poLabel } from '@/components/p2p/PoNo'

// A pending line on a PR not yet approved says why, not "Awaiting Decision" (owner, 2026-12-03).
const PRE_APPROVAL_FULFILLMENT: Record<string, string> = {
  draft: 'Not submitted yet', submitted: 'Awaiting PR approval', returned: 'Returned to requester', rejected: 'PR rejected', cancelled: 'PR cancelled',
}
const FULFILLMENT_LABELS: Record<string, string> = {
  pending: 'Awaiting Decision', stock_issued: 'Issued from Stock', sent_to_procurement: 'In Procurement',
}
// Colour of a line's stage after approval (server: line_progress.tracker_label).
const PROGRESS_HEX: Record<string, string> = {
  awaiting_stock_decision: '#f59e0b', issued_from_stock: '#22c55e', to_quote: '#3b82f6', quoting: '#3b82f6', awarded: '#6366f1',
  po_in_approval: '#8b5cf6', with_vendor: '#0ea5e9', partly_received: '#14b8a6', received: '#16a34a', short_closed: '#64748b',
}
const FULFILLMENT_HEX: Record<string, string> = {
  pending: '#f59e0b', stock_issued: '#22c55e', sent_to_procurement: '#3b82f6',
}

const STATUS_LABELS: Record<string, string> = {
  submitted: 'Submitted', approved: 'Approved',
  vendor_quotations: 'RFQ / Quotations', technical_evaluation: 'Technical Evaluation',
  commercial_evaluation: 'Commercial Evaluation', vendor_selected: 'Vendor Selected', po_drafted: 'PO Draft',
  po_raised: 'PO Raised', po_approved: 'PO Approved',
  partially_received: 'Partially Received', received: 'Received',
  closed: 'Closed', rejected: 'Rejected', cancelled: 'Cancelled', returned: 'Returned for changes', draft: 'Draft',
}
const STATUS_HEX: Record<string, string> = {
  submitted: '#3b82f6', approved: '#22c55e',
  vendor_quotations: '#6366f1', technical_evaluation: '#8b5cf6', commercial_evaluation: '#a855f7',
  vendor_selected: '#0ea5e9', po_drafted: '#64748b',
  po_raised: '#f59e0b', po_approved: '#22c55e',
  partially_received: '#d97706', received: '#16a34a', closed: '#22c55e',
  rejected: '#dc2626', cancelled: '#94a3b8', returned: '#7c3aed', draft: '#64748b',
}
// Statuses a requisition can still be cancelled from (backend
// cancel_p2p_request refuses po_raised — the PO must be rejected — and
// receipts; po_approved is Purchase-only, see canCancel).
const CANCELLABLE_STATUSES = ['submitted', 'returned', 'approved', 'vendor_quotations', 'technical_evaluation', 'commercial_evaluation', 'vendor_selected', 'po_drafted']

// Extra fields the single-PR GET carries beyond the shared P2PRequest type:
// the latest PO with its lines (approvers usually can't call the Purchase
// Orders API) and per-role approval state on the PO Approval panel.
type PoPanelEntry = {
  role: string; role_label: string; people: { id: number; name?: string | null }[]
  approved_at?: string | null; approved_by_name?: string | null; comment?: string | null
}
type P2PRequestDetail = Omit<P2PRequest, 'po_approval_panel'> & {
  purchase_order?: P2PPurchaseOrder | null
  po_approval_panel?: PoPanelEntry[]
}
type AuditEntry = { id: number; action: string; summary?: string | null; performed_by: string; performed_at?: string | null; document_name?: string | null }

// Purchase orders of this requisition waiting for approval, each with its own approval request
// (the single-PR GET carries them in engine_approval.pending_po_ids).
type EngineWithPendingPos = { po_id?: number | null; pending_po_ids?: number[] } | null | undefined
function pendingPoIdsOf(pr: { engine_approval?: unknown }): number[] {
  const e = pr.engine_approval as EngineWithPendingPos
  if (!e) return []
  return e.pending_po_ids?.length ? e.pending_po_ids : e.po_id ? [e.po_id] : []
}
// Requisition statuses at which procurement (RFQ, awards, PO upload) is open.
const PROCUREMENT_OPEN = ['approved', 'vendor_quotations', 'technical_evaluation', 'commercial_evaluation', 'vendor_selected', 'po_drafted', 'po_raised', 'po_approved', 'partially_received']

const money = (v?: number | null) => (v == null ? '—' : `₹ ${v.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`)

// A submitted PR where some (but not all) assigned approvers have signed off
// gets its own purple "Partially Approved" display — distinct from the
// blue "Submitted" (nobody's approved yet) and green "Approved" (all done).
function displayStatus(pr: P2PRequest): { label: string; hex: string } {
  if (pr.status === 'submitted') {
    const assignedCount = pr.approvals?.length
      || [pr.approver_id, pr.project_head_id, pr.plant_head_id].filter((v) => v != null).length
    const pendingCount = pr.pending_approval_roles?.length ?? assignedCount
    if (assignedCount > 0 && pendingCount > 0 && pendingCount < assignedCount) {
      return { label: 'Partially Approved', hex: '#8b5cf6' }
    }
  }
  return { label: STATUS_LABELS[pr.status] || pr.status, hex: STATUS_HEX[pr.status] || '#64748b' }
}


type DetailTab = 'details' | 'procurement' | 'history'

// History tab (owner, 2026-12-01): grouped by day, time on each line, the person in bold, the requisition's own
// number dropped (the page is that requisition), and the engine's "cancelled the approval" line hidden when the same
// person's "withdrew it from approval" was logged at the same moment (one step, not two).
function historyDays(history: AuditEntry[], prNumber: string) {
  const esc = prNumber.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const tidy = (s: string) => s
    .replace(new RegExp(`\\s*\\(${esc}\\)`, 'g'), '')
    .replace(new RegExp(`\\s+(of|for|on)\\s+${esc}\\b`, 'g'), '')
    .replace(new RegExp(`\\b(P2P request|requisition)\\s+${esc}\\b`, 'gi'), 'the requisition')
    .replace(new RegExp(`\\b${esc}\\b`, 'g'), 'the requisition')
    .replace(/\s+\./g, '.').replace(/\.\./g, '.').replace(/\.\s+(instead|Comment)\b/g, (_m, w: string) => (w === 'instead' ? ' instead' : '. Comment')).trim()
  const withdrawn = new Set(history.filter((h) => /withdrew it from approval/i.test(h.summary || '')).map((h) => `${h.performed_at}|${h.performed_by}`))
  // A return is logged twice (approval engine with its stage + the requisition's own line): keep the one with the stage.
  const returnedAtStage = new Set(history.filter((h) => /returned for changes .* at stage/i.test(h.summary || '')).map((h) => `${h.performed_at}|${h.performed_by}`))
  const days: { date: string; time: (h: AuditEntry) => string; rows: { h: AuditEntry; actor: string; text: string; detail: string }[] }[] = []
  const time = (h: AuditEntry) => (h.performed_at ? new Date(h.performed_at).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }) : '')
  for (const h of history) {
    const raw = h.summary || `${h.performed_by}: ${h.action.replace(/_/g, ' ')}`
    if (/cancelled the approval/i.test(raw) && withdrawn.has(`${h.performed_at}|${h.performed_by}`)) continue
    if (h.action === 'returned' && returnedAtStage.has(`${h.performed_at}|${h.performed_by}`)) continue
    let text = tidy(raw)
    let actor = ''
    if (h.performed_by && text.startsWith(`${h.performed_by} `)) { actor = h.performed_by; text = text.slice(h.performed_by.length + 1) }
    else if (h.performed_by && text.startsWith(`${h.performed_by}: `)) { actor = h.performed_by; text = text.slice(h.performed_by.length + 2) }
    if (!actor) text = text.charAt(0).toUpperCase() + text.slice(1)
    // Plainer wording (owner, 2026-12-02): no "for <the same person>", and an RFQ start names the RFQ only
    // (its lines are already in "took the line ..." or in the RFQ itself).
    if (actor) text = text.replace(new RegExp(`\\s+for ${actor.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?=[\\s:.,]|$)`, 'g'), '')
    text = text
      .replace(/^took '([^']+)' \(no buyer yet\)\s+while raising an RFQ\.?$/i, "took the line '$1' (it had no purchaser)")
      .replace(/^started RFQ '([^']+)'(:.*)?$/i, 'started RFQ $1')
    // A failed email: one short sentence; the mail server's wording goes behind "Details".
    let detail = ''
    if (/nobody could be mailed|Mail error|failed:/i.test(text)) {
      const cut = text.indexOf(': ')
      detail = cut > 0 ? text.slice(cut + 2) : text
      text = `${(cut > 0 ? text.slice(0, cut) : text).replace(/^mailed\b/, 'tried to email')} - the email did not go (mail setup problem). The work itself was saved.`
    }
    const date = h.performed_at ? formatDate(h.performed_at) : 'Date not recorded'
    const last = days[days.length - 1]
    const row = { h, actor, text, detail }
    // The same person uploading files several times in the same minute reads as one entry.
    const prev = last && last.date === date ? last.rows[last.rows.length - 1] : null
    const files = /^uploaded (\d+) file\(s\) to the requisition\.?$/i
    if (prev && files.test(prev.text) && files.test(text) && prev.actor === actor && time(prev.h) === time(h)) {
      const n = Number(prev.text.match(files)?.[1] || 0) + Number(text.match(files)?.[1] || 0)
      prev.text = `uploaded ${n} file(s) to the requisition.`
      continue
    }
    if (last && last.date === date) last.rows.push(row)
    else days.push({ date, time, rows: [row] })
  }
  return days
}

type HistoryRow = { h: AuditEntry; actor: string; text: string; detail: string; date: string; time: string; parts?: string[] }
type FlowStep = { key: string; title: string; rows: HistoryRow[]; when: string; problem: boolean }
const FLOW_STEPS: { key: string; title: string }[] = [
  { key: 'raised', title: 'Requisition raised' }, { key: 'approval', title: 'Requisition approval' }, { key: 'stock', title: 'Store stock check' },
  { key: 'rfq', title: 'RFQ and vendor quotes' }, { key: 'accounts', title: 'Sent to Accounts for PO' }, { key: 'po', title: 'PO and its approval' },
  { key: 'grn', title: 'Goods received' }, { key: 'closed', title: 'Closed' },
]
/** Which stage of the flow an entry belongs to, from its wording (first match wins). */
function flowStepOf(text: string): string {
  if (/PR approval email|approved the requisition|final approval|returned the requisition|returned (it )?for changes|rejected the requisition|withdrew it from approval|cancelled the approval/i.test(text)) return 'approval'
  if (/\bGRN\b|goods (were )?received|Move to GRN|moved .* to GRN/i.test(text)) return 'grn'
  if (/to Accounts|mailed Accounts|email Accounts|papers of new vendor/i.test(text)) return 'accounts'
  if (/\bPO\b|Tally PO|now po /i.test(text)) return 'po'
  if (/stock check|issued from stock|store[- ]stock/i.test(text)) return 'stock'
  if (/\bRFQ\b|quote|awarded|vendor quotations|^took the line/i.test(text)) return 'rfq'
  if (/\bclosed\b|short-closed|cancelled the requisition/i.test(text)) return 'closed'
  return 'raised'
}
function historyFlow(history: AuditEntry[], prNumber: string): FlowStep[] {
  const rows: HistoryRow[] = []
  for (const d of historyDays(history, prNumber)) for (const r of d.rows) rows.push({ ...r, date: d.date, time: d.time(r.h) })
  rows.reverse()  // oldest first inside each step
  // After a return, the requester's edit / resubmission / new files belong to the approval round, right under the
  // return (owner, 2026-12-03) - not back under "Requisition raised".
  let returned = false
  const stepOf = new Map<HistoryRow, string>()
  for (const r of rows) {
    let k = flowStepOf(r.text)
    if (/returned (it )?for changes|returned the requisition/i.test(r.text)) returned = true
    else if (returned && k === 'raised') k = 'approval'
    stepOf.set(r, k)
  }
  return FLOW_STEPS.map((st) => {
    // One person doing several things in the same minute reads as one sentence (owner, 2026-12-02):
    // "raised the requisition, submitted it for approval and uploaded 3 file(s)". A row with a PO PDF stays on its own.
    const mine: HistoryRow[] = []
    for (const r of rows.filter((x) => stepOf.get(x) === st.key)) {
      const prev = mine[mine.length - 1]
      if (prev && r.actor && prev.actor === r.actor && prev.date === r.date && prev.time === r.time && !prev.h.document_name && !r.h.document_name) {
        const parts = [...(prev.parts || [prev.text]), r.text]
        const clean = parts.map((t) => t.replace(/\.\s*$/, '').replace(/^submitted the requisition for approval$/i, 'submitted it for approval'))
        mine[mine.length - 1] = { ...prev, parts, text: `${clean.slice(0, -1).join(', ')} and ${clean[clean.length - 1]}.`, detail: [prev.detail, r.detail].filter(Boolean).join(' ') }
      } else mine.push(r)
    }
    const first = mine[0]?.date
    const lastD = mine[mine.length - 1]?.date
    return { ...st, rows: mine, when: first ? (first === lastD ? first : `${first} - ${lastD}`) : '',
      problem: mine.some((r) => r.detail) || /rejected|returned/i.test(mine[mine.length - 1]?.text || '') }
  })
}

// Item Details columns a role may hide (Role editor > Visibility > Requisition page): header label -> column key.
const LINE_COLUMNS: Record<string, string> = { Make: 'make', 'Part Code': 'part_code', UOM: 'uom', Buyer: 'buyer', 'Ship To': 'ship_to', Stock: 'in_stock' }

const sectionStyle: React.CSSProperties = {
  borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
  border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: 20, marginBottom: 20,
}
const inputStyle: React.CSSProperties = sharedInputStyle
const labelStyle: React.CSSProperties = { fontSize: 12, fontWeight: 600, color: TEXT.secondary, marginBottom: 6, display: 'block' }
const primaryBtn = primaryBtnStyle
const STOCK_LABELS: Record<string, string> = { in_stock: 'In Stock', partial: 'Partial', not_in_stock: 'Not in Stock', no_match: 'Not linked to Item Master' }
const STOCK_HEX: Record<string, string> = { in_stock: '#16a34a', partial: '#f59e0b', not_in_stock: '#dc2626', no_match: '#94a3b8' }

const sheetErr: React.CSSProperties = { padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)', color: '#b91c1c', fontSize: 13 }
type PromptKind = 'cancel' | 'reject' | 'approve' | 'approve-po' | 'short-close' | 'issue'

const dangerBtn = dangerBtnStyle

const PRIORITY_LABELS: Record<string, string> = { low: 'Low', medium: 'Medium', high: 'High' }
const PRIORITY_HEX: Record<string, string> = { low: '#64748b', medium: '#d97706', high: '#dc2626' }
const PO_STATUS_LABELS: Record<string, string> = {
  draft: 'Draft', issued: 'Issued', acknowledged: 'Acknowledged by vendor', partially_fulfilled: 'Partially received', fulfilled: 'Fully received', cancelled: 'Cancelled',
}
const PO_STATUS_HEX: Record<string, string> = {
  draft: '#64748b', issued: '#3b82f6', acknowledged: '#0ea5e9', partially_fulfilled: '#d97706', fulfilled: '#16a34a', cancelled: '#94a3b8',
}
// One approver's state on the approval grids — a Pill instead of a hand-made badge.
const PILL_HEX = { Approved: '#16a34a', Pending: '#64748b', Rejected: '#dc2626', Cancelled: '#64748b' } as const

export default function MyP2PRequestDetailPage() {
  // Deliberately NOT useRequireApp('p2p'): PR approvers are picked from the
  // whole user directory and usually lack the p2p app — being named on the
  // PR is their access. The backend still 403s anyone not entitled to it.
  const { user, isLoading } = useAuth()
  const isAuthorized = !!user
  const params = useParams()
  const router = useRouter()
  const searchParams = useSearchParams()
  const fromApproval = searchParams.get('from') === 'approval'
  const fromPoApproval = searchParams.get('from') === 'po-approval'
  // Role editor "Preview & choose" (lib/visibility.ts): the page draws a made-up requisition, loads and saves nothing.
  const vis = useVisibility('p2p:purchase_requisitions')
  const { id: resolvedPrId, error: linkError } = useRecordId(vis.preview ? null : (params.id as string))
  const prId = resolvedPrId ?? 0
  // PO Tracking / PO notifications open ONE purchase order of a split requisition: ?po=<signed ref>.
  const { id: wantedPoId } = useRecordId(searchParams.get('po'))

  const [pr, setPr] = useState<P2PRequestDetail | null>(vis.preview ? (sampleRequisition as unknown as P2PRequestDetail) : null)
  const [loading, setLoading] = useState(!vis.preview)
  // Item Details has 13 columns; the ones a role hides are not drawn, so full-width rows span only what shows.
  const lineColCount = 13 - Object.values(LINE_COLUMNS).filter((c) => !vis.preview && !vis.showColumn('detail_lines', c)).length
  const [error, setError] = useState<string | string[]>('')
  const [busy, setBusy] = useState(false)

  const [promptAction, setPromptAction] = useState<'' | PromptKind>('')
  const [promptText, setPromptText] = useState('')
  const [sheetError, setSheetError] = useState('')

  // Every RFQ of this requisition: each buyer raises their own (2026-10-31).
  const [rfqs, setRfqs] = useState<RFQ[]>([])
  // Per PO: its approval stages from the requester tracker (names and status, no amounts) - shown to people who can't open the PO approval itself.
  const [trackerApprovals, setTrackerApprovals] = useState<Record<number, TrackerApproval>>({})
  // Every live PO of the requisition as the tracker shows it - for viewers who can't read the PO list (the requester).
  const [trackerPoList, setTrackerPoList] = useState<TrackerPo[]>([])
  // POs of this requisition waiting for this user's own decision (their approval inbox) - tagged "Needs your action".
  const [myPoActions, setMyPoActions] = useState<number[]>([])
  const [redatePo, setRedatePo] = useState<{ po_id: number; po_number: string; tally_po_number?: string | null; expected_delivery: string | null } | null>(null)
  const [trackerKey, setTrackerKey] = useState(0)
  // Lines still waiting for an RFQ (tracker state to_quote); null = tracker not read. 0 hides Raise RFQ (owner, 2026-12-01).
  const [linesToQuote, setLinesToQuote] = useState<number | null>(null)
  const [loadedPo, setPo] = useState<P2PPurchaseOrder | null>(null)
  // Every live PO of this requisition (a split requisition has several) — `po` is the one shown:
  // the one picked here, else the one the link names (?po=), else the newest.
  const [allPos, setAllPos] = useState<P2PPurchaseOrder[]>([])
  const [confirmMoveGrn, setConfirmMoveGrn] = useState<number | null>(null)
  const [pickedPoId, setPickedPoId] = useState<number | null>(null)
  // Picked PO, else the one named in the link, else one waiting for this user's approval, else the default.
  const po = allPos.find((x) => x.id === (pickedPoId ?? wantedPoId)) ?? allPos.find((x) => myPoActions.includes(x.id)) ?? loadedPo

  const [stockCheckLoading, setStockCheckLoading] = useState<Record<number, boolean>>({})
  const [stockCheckErrors, setStockCheckErrors] = useState<Record<number, string>>({})
  const [stockCheckResults, setStockCheckResults] = useState<Record<number, P2PRequestItemStockCheck>>({})
  const stockCheckFetched = useRef<Set<number>>(new Set())
  const [issueQtyByItem, setIssueQtyByItem] = useState<Record<number, string>>({})
  const [issueLocByItem, setIssueLocByItem] = useState<Record<number, string>>({})
  const [confirmProcurementItemId, setConfirmProcurementItemId] = useState<number | null>(null)
  const [confirmClose, setConfirmClose] = useState(false)
  const [confirmDiscard, setConfirmDiscard] = useState(false)
  const [uploadRfq, setUploadRfq] = useState<RFQ | null>(null)
  // Draft PO being discarded (reason asked in a popup) and the notice shown after it.
  const [discardPoTarget, setDiscardPoTarget] = useState<DiscardPoDraftTarget | null>(null)
  const [poNotice, setPoNotice] = useState('')
  // The requisition's timeline; an uploaded Tally PO keeps its own PDF on its entry.
  // From a PR approval link the approver lands on Details first (owner, 2026-12-02); a PO approval link opens Procurement.
  const [lineDelivery, setLineDelivery] = useState<Record<number, { po: string; date: string; late: number }[]>>({})
  const [tabPick, setTabPick] = useState<DetailTab>(() => (searchParams.get('from') === 'po-approval' || searchParams.get('po') ? 'procurement' : 'details'))
  const [historyOpen, setHistoryOpen] = useState<string[]>([])  // History flow steps opened to show every entry
  const [history, setHistory] = useState<AuditEntry[]>(vis.preview ? (sampleHistory as AuditEntry[]) : [])

  // Purchase Desk is a requisition DATA-SCOPE right only (owner, 2026-11-14): it never gates a button —
  // each button follows its own tab / feature tick, and the server checks the data scope on top.
  const worksEveryPr = user?.role === 'admin' || !!user?.apps?.includes('purchase')
  const { can, canFeature } = useCan()
  // Working a PR (edit / cancel / close / stock decisions) needs 'Edit' on
  // Purchase Requisitions; named approvers act through routing with View only.
  const canEditPr = can('p2p', 'purchase_requisitions', 'edit')
  // Purchase Requisitions features (role editor). PO approvers who open the
  // PR through Purchase Orders › View alone aren't governed by them, and see
  // prices per the Purchase Orders tab's switch (as the backend does).
  const viaPrTab = can('p2p', 'purchase_requisitions', 'view')
  const prFeature = (feature: string, action: 'view' | 'create' | 'edit' | 'delete') =>
    !viaPrTab || canFeature('p2p', 'purchase_requisitions', feature, action)
  const seePrices = viaPrTab ? canFeature('p2p', 'purchase_requisitions', 'prices', 'view') : canFeature('p2p', 'purchase_orders', 'prices', 'view')
  const seePoBlock = prFeature('purchase_order', 'view')
  const seeAttachments = prFeature('attachments', 'view')
  const seeStockCheck = prFeature('fulfilment', 'view')
  const seeHistory = prFeature('history', 'view')
  const seePoDocument = canFeature('p2p', 'purchase_orders', 'po_document', 'view')
  // Issuing from store stock is the Store Manager's job (admins too); the
  // Purchase team sees the stock result and decides what to procure.
  const canIssueStock = (user?.role === 'admin' || (pr?.approvals || []).some((a) => a.role === 'store_manager' && a.approver_id === user?.id))
    && prFeature('fulfilment', 'create')
  const [issuePrompt, setIssuePrompt] = useState<{ itemId: number; locationId: number; qty: number } | null>(null)
  // Older PO lines (raised before lines were picked from the Item Master)
  // are linked once to their item here, before goods can be received.
  const [linkingLineId, setLinkingLineId] = useState<number | null>(null)
  // New Item Master item from the Link dialog (owner, 2026-12-03): purchasers / store with Create on Store › Items.
  const [quickAddFor, setQuickAddFor] = useState<number | null>(null)
  const [linkChoice, setLinkChoice] = useState('')
  const [linkItems, setLinkItems] = useState<StoreItem[]>([])
  const startLink = (lineId: number) => {
    setLinkingLineId(lineId)
    setLinkChoice('')
    setSheetError('')
    if (!linkItems.length) {
      storeApi.listItems({ status: 'active' }).then(setLinkItems)
        .catch((err) => setError(extractErrorMessages(err, 'Could not load the Item Master list.')))
    }
  }

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const data: P2PRequestDetail = await p2pApi.get(prId)
      // Stock may have moved since the last look (e.g. a line was just
      // issued) — drop cached checks so remaining pending lines re-check.
      stockCheckFetched.current = new Set()
      setStockCheckResults({})
      setStockCheckErrors({})
      setPr(data)

      const [rfqList, poList, audit, track] = await Promise.all([
        rfqApi.list({ p2p_request_id: data.id }).catch(() => []),
        purchaseOrdersApi.list({ p2p_request_id: data.id }).catch(() => []),
        seeHistory ? p2pApi.getAuditTrail(data.id).catch(() => []) : Promise.resolve([]),
        data.status === 'draft' ? Promise.resolve(null) : p2pApi.tracker(data.id).catch(() => null),
      ])
      // Delivery date of each line's POs, with the late days, for the Items tab (owner, 2026-12-01).
      const dl: Record<number, { po: string; date: string; late: number }[]> = {}
      for (const ln of track?.lines || []) {
        dl[ln.pr_item_id] = ln.pos.filter((x) => x.expected_delivery).map((x) => ({ po: poLabel(x.po_number, x.tally_po_number), date: x.expected_delivery as string, late: x.late_days || 0 }))
      }
      setLineDelivery(dl)
      const ta: Record<number, TrackerApproval> = {}
      for (const ln of track?.lines || []) for (const x of ln.pos) if (x.approval) ta[x.po_id] = x.approval
      setTrackerApprovals(ta)
      approvalsApi.inbox()
        .then((rows) => setMyPoActions(rows.filter((r) => r.entity_type === 'p2p_purchase_order').map((r) => r.entity_id)))
        .catch(() => setMyPoActions([]))
      const tp = new Map<number, TrackerPo>()
      for (const ln of track?.lines || []) for (const x of ln.pos) if (x.stage !== 'cancelled' && !tp.has(x.po_id)) tp.set(x.po_id, x)
      setTrackerPoList([...tp.values()].sort((a, b) => a.po_number.localeCompare(b.po_number, undefined, { numeric: true })))
      setLinesToQuote(track ? track.lines.filter((ln) => ln.state === 'to_quote').length : null)
      setRfqs([...(rfqList as RFQ[])].sort((a, b) => a.rfq_number.localeCompare(b.rfq_number, undefined, { numeric: true }) || a.id - b.id))
      setTrackerKey((k) => k + 1)
      setHistory([...(audit as AuditEntry[])].reverse())
      // Approvers without the Purchase app get a 403 on the PO list — fall
      // back to the PO the PR itself carries so they see what they sign.
      const live = (poList as P2PPurchaseOrder[]).filter((x) => x.status !== 'cancelled')
      setAllPos(live)
      // The PO the viewer decides comes first (server picks it); else the newest live PO.
      setPo(data.purchase_order || live[0] || (poList as P2PPurchaseOrder[])[0] || null)
    } catch (err) {
      setError(extractErrorMessages(err, 'Purchase requisition not found, or you do not have access to it.').join(' '))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isAuthorized && prId) load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthorized, prId])




  const runAction = async (fn: () => Promise<unknown>) => {
    setBusy(true)
    setError('')
    try {
      await fn()
      await load()
    } catch (err) {
      setError(extractErrorMessages(err, 'Action failed.'))
    } finally {
      setBusy(false)
    }
  }

  // Every action that needs a comment / reason opens one popup; a failure
  // stays inside it (real reason shown) so the typed text isn't lost.
  const openPrompt = (kind: PromptKind) => { setPromptText(''); setSheetError(''); setPromptAction(kind) }
  const approve = () => openPrompt('approve')
  const reject = () => openPrompt('reject')
  const closePrompt = () => { if (!busy) { setPromptAction(''); setIssuePrompt(null) } }

  const runInSheet = async (fn: () => Promise<unknown>, fallback: string, onDone: () => void) => {
    setBusy(true)
    setSheetError('')
    try {
      await fn()
      onDone()
      await load()
    } catch (err) {
      setSheetError(extractErrorMessages(err, fallback).join(' '))
    } finally {
      setBusy(false)
    }
  }

  const promptActionDo = (value: string) => {
    const action = promptAction
    const done = () => { setPromptAction(''); setIssuePrompt(null) }
    if (action === 'cancel') runInSheet(() => p2pApi.cancel(prId, value || undefined), 'Could not cancel the requisition.', done)
    // Several POs of one requisition can wait for approval at once; the decision names the PO it is about.
    const poArg = pr && pr.status === 'po_raised' && po && pendingPoIdsOf(pr).includes(po.id) ? po.id : undefined
    if (action === 'reject') runInSheet(() => p2pApi.reject(prId, value || undefined, poArg), 'Could not reject.', done)
    if (action === 'approve') runInSheet(() => p2pApi.approve(prId, value || undefined), 'Could not approve the requisition.', done)
    if (action === 'approve-po') runInSheet(() => p2pApi.approvePO(prId, value || undefined, poArg), 'Could not approve the PO.', done)
    if (action === 'short-close') runInSheet(() => p2pApi.close(prId, value), 'Could not short-close the requisition.', done)
    if (action === 'issue' && issuePrompt) {
      const p = issuePrompt
      runInSheet(() => p2pApi.issueItemFromStock(prId, p.itemId, { location_id: p.locationId, quantity: p.qty > 0 ? p.qty : undefined, comment: value }), 'Could not issue from stock.', done)
    }
  }

  const resubmit = () => runAction(() => p2pApi.resubmit(prId))
  const discardDraft = async () => {
    setConfirmDiscard(false)
    setBusy(true)
    setError('')
    try {
      await p2pApi.discardDraft(prId)
      router.push('/dashboard/p2p')
    } catch (err) {
      setError(extractErrorMessages(err, 'Could not discard the draft.'))
      setBusy(false)
    }
  }

  // The stock check runs automatically for every still-undecided line the
  // buyer can act on — availability is visible immediately, with no
  // per-line "Check Stock" button to click.
  useEffect(() => {
    if (!pr || !user) return
    const canManage = seeStockCheck && pr.status !== 'submitted' && pr.status !== 'rejected' && pr.status !== 'cancelled'
    if (!canManage) return
    for (const it of pr.items) {
      if (it.fulfillment_status !== 'pending' || stockCheckFetched.current.has(it.id)) continue
      stockCheckFetched.current.add(it.id)
      setStockCheckLoading((prev) => ({ ...prev, [it.id]: true }))
      p2pApi.checkItemStock(prId, it.id)
        .then((result) => {
          setStockCheckResults((prev) => ({ ...prev, [it.id]: result }))
          setIssueQtyByItem((prev) => ({ ...prev, [it.id]: String(result.requested_qty) }))
        })
        .catch((err) => {
          setStockCheckErrors((prev) => ({ ...prev, [it.id]: extractErrorMessages(err, 'Stock check failed.').join(' ') }))
        })
        .finally(() => setStockCheckLoading((prev) => ({ ...prev, [it.id]: false })))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pr, user])

  const sendToProcurement = (itemId: number) => runAction(async () => {
    await p2pApi.sendItemToProcurement(prId, itemId)
    setConfirmProcurementItemId(null)
  })



  if (isLoading || !isAuthorized) return null
  if (linkError && !vis.preview) return (<div><P2PNav /><InvalidRecordLink message={linkError} listHref="/dashboard/p2p" listLabel="Back to purchase requisitions" /></div>)
  if (loading) return <p style={{ fontSize: 13, color: TEXT.secondary }}>Loading…</p>
  if (error && !pr) return <p style={{ fontSize: 13, color: '#b91c1c' }}>{error}</p>
  if (!pr) return <p style={{ fontSize: 13, color: '#b91c1c' }}>Not found.</p>

  const status = displayStatus(pr)
  const statusColor = status.hex
  const isAdmin = user?.role === 'admin'
  // Manager-matrix PRs carry their approver slots in `approvals`; PRs from
  // before the matrix still use the legacy head columns.
  const approvalRoles = pr.approvals?.length
    ? pr.approvals.map((a) => ({ role: a.role, label: a.role_label || p2pRoleLabel(a.role), id: a.approver_id, name: a.approver_name, approvedAt: a.approved_at, comment: a.comment }))
    : [
        { role: 'department_head', label: 'Department Head', id: pr.approver_id, name: pr.approver_name, approvedAt: pr.department_head_approved_at, comment: pr.department_head_comment },
        { role: 'project_head', label: 'Project Head', id: pr.project_head_id, name: pr.project_head_name, approvedAt: pr.project_head_approved_at, comment: pr.project_head_comment },
        { role: 'plant_head', label: 'Plant Head', id: pr.plant_head_id, name: pr.plant_head_name, approvedAt: pr.plant_head_approved_at, comment: pr.plant_head_comment },
      ]
  // Legacy PO chain rows (all three must sign). Matrix PRs render the
  // any-one-approves panel instead — see the PO Approval section below.
  const poApprovalRoles = [
    { role: 'purchase_head', label: 'Purchase Head', name: pr.purchase_head_approved_by_name, approvedAt: pr.purchase_head_approved_at, comment: pr.purchase_head_comment },
    { role: 'director', label: 'Senior manager', name: pr.director_approved_by_name, approvedAt: pr.director_approved_at, comment: pr.director_comment },
    { role: 'partner', label: 'Director', name: pr.partner_approved_by_name, approvedAt: pr.partner_approved_at, comment: pr.partner_comment },
  ]
  const isMatrixPr = !!pr.project_type
  // The PO Approval panel only appears once the PR has reached the RFQ
  // stage (2026-09-30) — before that it's pure noise on a requisition that
  // may yet be fulfilled entirely from store stock and never need a PO.
  const poRaised = pr.status === 'po_raised' || pr.status === 'po_approved' || !!pr.po_number
  const showPoApproval = rfqs.length > 0 || poRaised
  // A rejection is shown on the rejecting role's own row — same shape as an
  // approval (pill + quoted note) — rather than as a separate banner.
  const rejectedByRole = pr.status === 'rejected' ? pr.rejected_by_role : null
  const rowPill = (role: string, approvedAt?: string | null) =>
    rejectedByRole === role
      ? { text: 'Rejected', bg: 'rgba(220,38,38,0.1)', color: '#dc2626' }
      : approvedAt
      ? { text: 'Approved', bg: 'rgba(34,197,94,0.12)', color: '#16a34a' }
      : { text: 'Pending', bg: 'rgba(148,163,184,0.15)', color: '#64748b' }
  // Rejections by an admin or the purchase team at large belong to no role
  // row above, and a cancellation records no role at all — both get their own
  // cell at the end of the Approval grid instead, in that same shape.
  const roleRows = [...approvalRoles.map((r) => r.role), 'purchase_head', 'director', 'partner']
  const terminalNote = pr.status === 'cancelled'
    ? { label: 'Cancelled', bg: 'rgba(148,163,184,0.15)', color: '#64748b', reason: pr.cancelled_reason, name: undefined }
    : pr.status === 'rejected' && !roleRows.includes(rejectedByRole || '')
    ? { label: 'Rejected', bg: 'rgba(220,38,38,0.1)', color: '#dc2626', reason: pr.rejected_reason, name: pr.rejected_by_name }
    : null

  const hasAssignedHeads = approvalRoles.some((r) => r.id != null)
  const myPendingRole = approvalRoles.find((r) => r.id != null && r.id === user?.id && !r.approvedAt)
  // No named approvers (legacy PR): the matrix Approve / Reject grant applies; named approvers need only View.
  const canApproveOrReject = pr.status === 'submitted' && (hasAssignedHeads ? !!myPendingRole : can('p2p', 'purchase_requisitions', 'approve'))
  const canRejectAccess = pr.status === 'submitted' && (hasAssignedHeads ? approvalRoles.some((r) => r.id != null && r.id === user?.id) : can('p2p', 'purchase_requisitions', 'reject'))
  // Approvals through the central approval engine (Organization › Approval
  // Workflows) are decided in the Approval panels below; the buttons in the
  // header stay only for requisitions / POs still on the old approval path.
  const engine = pr.engine_approval || null
  const prViaEngine = !!engine?.pr_request_id
  // Distinct buyers of the lines (one requisition can carry lines for several buyers, 2026-10-27).
  const lineBuyers = Array.from(new Set(pr.items.map((it) => it.buyer_name || pr.assigned_buyer_name).filter((n): n is string => !!n)))
  const poViaEngine = !!engine?.po_id
  const canApproveReject = fromApproval && canApproveOrReject && !prViaEngine
  const canRejectStill = fromApproval && canRejectAccess && !prViaEngine
  // Which of this PR's PO-approval roles the viewer holds (matrix or legacy).
  const myPoRoles = userPoRoles(user, pr).filter((r) => (pr.pending_po_approval_roles || []).includes(r))
  const canApprovePo = fromPoApproval && pr.status === 'po_raised' && myPoRoles.length > 0 && !poViaEngine
  // Say why Approve PO is missing instead of silently hiding it.
  const poApproveBlockedReason = poViaEngine || !fromPoApproval || pr.status !== 'po_raised' || canApprovePo ? null
    : userPoRoles(user, pr).length === 0 ? 'Only the PO approvers picked on this requisition, or a Senior manager, can approve this PO.'
    : 'You have already acted on this PO, or it is no longer pending your approval.'
  const canRejectPo = fromPoApproval && pr.status === 'po_raised' && userPoRoles(user, pr).length > 0 && !poViaEngine
  // Once a PR is approved, the buyer can check store stock per item and
  // decide item-by-item whether to issue it from stock or send it to
  // procurement — not available once the request has been rejected/cancelled
  // (nothing left to decide) or before it's even approved (submitted).
  const canManageStock = seeStockCheck && ((canEditPr && prFeature('fulfilment', 'edit')) || canIssueStock) && !['draft', 'submitted', 'returned', 'rejected', 'cancelled', 'closed'].includes(pr.status)
  // Someone else's requisition: the requester, the Purchase desk, or a holder of Edit on Purchase Requisitions
  // (the server also checks it is inside their data access).
  const worksThisPr = pr.requested_by_id === user?.id || worksEveryPr || canEditPr
  // An approved PO already sits with the vendor: calling it off (with a reason) also cancels the PO,
  // so it needs Cancel on Purchase Orders as well.
  const cancelAfterPoApproval = pr.status === 'po_approved'
  const canCancel = can('p2p', 'purchase_requisitions', 'cancel') && (cancelAfterPoApproval
    ? can('p2p', 'purchase_orders', 'cancel')
    : worksThisPr && CANCELLABLE_STATUSES.includes(pr.status))
  // Partially received = short-close: the vendor won't supply the balance.
  const isShortClose = pr.status === 'partially_received'
  // Sent back by an approver (or withdrawn): the requester resubmits it.
  const canResubmit = pr.status === 'returned' && can('p2p', 'purchase_requisitions', 'submit') && worksThisPr
  // A draft is private to its requester: they submit it, edit it or throw it away.
  const isDraft = pr.status === 'draft'
  const isMyDraft = isDraft && pr.requested_by_id === user?.id
  // Full edit of header + lines. The person who raised it edits a draft, a returned one, or a submitted one until the
  // first approver acts (owner 2026-11-28); the server decides (can_edit / edit_block_reason).
  const isMine = pr.requested_by_id === user?.id
  const editableByMe = isDraft || (isMine && (pr.status === 'submitted' || pr.status === 'returned'))
  const canEditContent = editableByMe && !!pr.can_edit
  // Saying why editing is locked helps while the requester could still expect to edit.
  const editLockNote = !pr.can_edit && pr.edit_block_reason && editableByMe
    ? pr.edit_block_reason : null
  const canClose = canEditPr && prFeature('close', 'edit') && (pr.status === 'received' || isShortClose)
  // Purchase's quick header edit — same lock as the full edit (no changes once an RFQ is raised).
  // An approver who came from an approval queue usually lacks the p2p app,
  // so Back must return to that queue, not the p2p-gated main list.
  // Sub-tabs (owner, 2026-12-01): one section at a time instead of one long page. A tab with nothing in it is not shown.
  const detailTabs: [DetailTab, string][] = ([
    ['details', 'Details'],
    ...(!isDraft ? [['procurement', 'Procurement']] : []),
    // No Attachments tab (owner, 2026-12-02): line files sit in Item Details, requisition files in Details.
    ...(seeHistory && history.length > 0 ? [['history', 'History']] : []),
  ] as [DetailTab, string][])
  const tab: DetailTab = detailTabs.some(([k]) => k === tabPick) ? tabPick : 'details'
  const setTab = setTabPick
  const backHref = fromApproval ? '/dashboard/p2p/approval' : fromPoApproval ? '/dashboard/p2p/po-approval' : '/dashboard/p2p'
  const poLines = po?.items || []
  const canLinkPoLines = !!po && can('p2p', 'purchase_orders', 'edit') && canFeature('p2p', 'purchase_orders', 'link_item', 'edit') && !['fulfilled', 'cancelled'].includes(po.status)
  const saveLink = (lineId: number) => {
    if (!po) return
    if (!linkChoice) { setSheetError('Pick the Item Master item this PO line is.'); return }
    runInSheet(() => purchaseOrdersApi.linkItem(po.id, lineId, Number(linkChoice)), 'Could not link the line to the Item Master.', () => setLinkingLineId(null))
  }
  // POs are made in Tally (2026-10-30): once the quotations are in, the buyer uploads the Tally PO here.
  // Several buyers work one requisition: each uploads POs on their own RFQ (the Purchase head on any).
  // The server has the last word (403 names the owner); this only hides what would be refused.
  const procurementOpen = PROCUREMENT_OPEN.includes(pr.status)
  const allLines = isAdmin || canFeature('p2p', 'purchase_requisitions', 'all_lines', 'edit')
  const canUploadPoRole = procurementOpen
    && can('p2p', 'purchase_orders', 'create') && can('p2p', 'purchase_orders', 'submit')
    && canFeature('p2p', 'purchase_orders', 'po_document', 'create')
  // An RFQ with a stage (2026-11-26) hands its vendors to Accounts (Send to Accounts on the RFQ): Accounts upload the PO in Purchase Orders, not the buyer.
  const canUploadOnRfq = (r: RFQ) => canUploadPoRole && r.status === 'locked' && r.stage == null && (allLines || r.buyer_id == null || r.buyer_id === user?.id)
  const canRaiseRfq = procurementOpen && can('p2p', 'rfq', 'create')
    && pr.items.some((it) => it.fulfillment_status === 'sent_to_procurement') && linesToQuote !== 0
  const canOpenRfq = can('p2p', 'rfq', 'view')
  // An RFQ's quotes, comparison and files open for its own buyer (else whoever started it) and the Purchase head;
  // for anyone else the server answers 403, so those buttons and files are not shown (number, status, lines only).
  const rfqIsMine = (r: RFQ) => allLines || (r.buyer_id ?? r.created_by_id) == null || (r.buyer_id ?? r.created_by_id) === user?.id
  // Every buyer (Create on R.F.Q.) SEES all RFQs like the Purchase head (2026-11-18); working them stays rfqIsMine.
  // A buyer = Purchase Desk + R.F.Q › Create (a module wildcard never grants the desk) - same rule as po_split.is_purchaser.
  const seeAllRfqs = allLines || (can('p2p', 'purchase_desk', 'view') && can('p2p', 'rfq', 'create')) || canFeature('p2p', 'purchase_requisitions', 'all_lines', 'view')
  const rfqReadable = (r: RFQ) => seeAllRfqs || rfqIsMine(r)
  const mayOpenRfq = (r: RFQ) => canOpenRfq && rfqReadable(r)
  // Discard a draft PO: the RFQ's own buyer or the Purchase head, with Edit on Purchase Orders (the server checks again).
  const draftPoRfq = po && po.status === 'draft' && po.rfq_id ? rfqs.find((x) => x.id === po.rfq_id) || null : null
  const canDiscardPo = !!draftPoRfq && can('p2p', 'purchase_orders', 'edit') && rfqIsMine(draftPoRfq) && procurementOpen
  // Edit a draft PO (e.g. returned for changes) and send it for approval again - same people, Submit on Purchase Orders.
  // A PO Accounts uploaded (store_release_required / waiting_on) is sent for approval by the buyer from Add terms pages, never from here.
  const draftPoFromAccounts = !!po && (!!po.store_release_required || !!po.waiting_on)
  const canSendDraftPo = !!draftPoRfq && !draftPoFromAccounts && can('p2p', 'purchase_orders', 'submit') && rfqIsMine(draftPoRfq) && procurementOpen
  const poLinesTotal = po?.total_value ??(poLines.length ? poLines.reduce((sum, l) => sum + (l.line_total || 0), 0) : pr.po_value ?? null)

  const promptMeta: Record<PromptKind, { icon: SheetIconName; color: string; title: string; label: string; placeholder: string; hint?: string; submit: string; busy: string; required: boolean }> = {
    approve: { icon: 'check', color: '#16a34a', title: 'Approve this Purchase Requisition?', label: 'Comment', placeholder: 'e.g. Needed for the Q3 build — quantities checked', hint: 'Your comment is recorded on the approval trail.', submit: 'Approve', busy: 'Approving…', required: true },
    'approve-po': { icon: 'check', color: '#16a34a', title: 'Approve this PO?', label: 'Comment', placeholder: 'e.g. Rates checked against the last PO — OK', hint: 'Your comment is recorded on the approval trail.', submit: 'Approve PO', busy: 'Approving…', required: true },
    reject: { icon: 'x', color: '#dc2626', title: 'Reject this Purchase Requisition?', label: 'Reason for rejecting', placeholder: 'Why it is rejected — the requester sees this', submit: 'Reject', busy: 'Rejecting…', required: false },
    cancel: { icon: 'x', color: '#dc2626', title: 'Cancel this Purchase Requisition?', label: 'Reason for cancelling', placeholder: 'Why it is no longer needed',
      hint: cancelAfterPoApproval ? 'The PO is already approved and with the vendor. Cancelling also cancels the PO — tell the vendor. The reason is recorded on the PO and the requisition history.' : undefined,
      submit: 'Cancel Requisition', busy: 'Cancelling…', required: cancelAfterPoApproval },
    'short-close': { icon: 'flag', color: '#d97706', title: 'Short-close this Requisition?', label: 'Reason', placeholder: "e.g. vendor can't supply the balance",
      hint: "Only part of the order has been received. Short-closing writes off the balance: no more goods can be received against this PO, and the requisition can't be reopened.", submit: 'Short-close', busy: 'Closing…', required: true },
    issue: { icon: 'box', color: SHEET.BLUE, title: 'Issue from Store Stock?', label: 'Comment', placeholder: 'e.g. handed to whom / where',
      hint: 'Stock is deducted from the selected store. Your comment is recorded on the material issue and the requisition history.', submit: 'Issue', busy: 'Issuing…', required: true },
  }
  const m = promptAction ? promptMeta[promptAction] : null
  const submitPrompt = () => {
    if (!m) return
    if (m.required && !promptText.trim()) { setSheetError(`${m.label} is required.`); return }
    promptActionDo(promptText.trim())
  }

  return (
    <div>
      <P2PNav />

      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 16, marginBottom: 20, flexWrap: 'wrap' }}>
        <div style={{ minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <h1 style={{ fontSize: 22, fontWeight: 700, color: TEXT.heading, margin: 0 }}>{pr.p2p_number}</h1>
            <span data-tour="pr-detail-status"><Pill label={status.label} hex={statusColor} /></span>
            {pr.priority && <Pill label={PRIORITY_LABELS[pr.priority] || pr.priority.charAt(0).toUpperCase() + pr.priority.slice(1)} hex={PRIORITY_HEX[pr.priority] || (pr.priority === 'urgent' ? '#dc2626' : '#64748b')} />}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {canApproveReject && (
            <button data-tour="pr-detail-approve" disabled={busy} onClick={approve} style={primaryBtn}>Approve</button>
          )}
          {canApprovePo && (
            <button data-tour="pr-detail-approve-po" disabled={busy} onClick={() => openPrompt('approve-po')} style={primaryBtn}>Approve PO</button>
          )}
          {(canRejectStill || canRejectPo) && (
            <button data-tour="pr-detail-reject" disabled={busy} onClick={reject} style={dangerBtn}>Reject</button>
          )}
          {canResubmit && (
            <button data-tour="pr-detail-resubmit" type="button" disabled={busy} onClick={resubmit} style={primaryBtn}>Resubmit for Approval</button>
          )}
          {isMyDraft && (
            <button data-tour="pr-detail-submit-draft" type="button" disabled={busy} onClick={resubmit} style={primaryBtn}>Submit for Approval</button>
          )}
          {canEditContent && (
            <button data-tour="pr-detail-edit-content" type="button" disabled={busy} onClick={() => router.push(recordHref('/dashboard/p2p/new', pr, 'id', undefined, 'edit'))} style={secondaryBtnStyle}>
              {isDraft ? 'Edit Draft' : 'Edit Requisition'}
            </button>
          )}
          {isMyDraft && (
            <button data-tour="pr-detail-discard-draft" type="button" disabled={busy} onClick={() => setConfirmDiscard(true)} style={dangerBtn}>Discard Draft</button>
          )}
          {canClose && (
            <button data-tour="pr-detail-close" type="button" disabled={busy} onClick={() => (isShortClose ? openPrompt('short-close') : setConfirmClose(true))} style={primaryBtn}>{isShortClose ? 'Short-close Requisition' : 'Close Requisition'}</button>
          )}
          {/* Moved on to RFQ: jump straight to it (owner, 2026-12-01). */}
          {/* One RFQ button; with several RFQs it opens a list of their numbers (owner, 2026-12-02). */}
          <RfqMenuButton rfqs={rfqs.filter(mayOpenRfq)} onOpen={(r) => router.push(recordPath('/dashboard/p2p/rfq', r))} />
          {/* The requisition's POs, same kind of button (owner, 2026-12-03). */}
          {can('p2p', 'purchase_orders', 'view') && (
            <OpenListButton label="PO" tour="pr-detail-open-po"
              items={allPos.filter((x) => x.status !== 'cancelled').map((x) => ({ key: x.id, label: poLabel(x.po_number, x.tally_po_number), sub: x.vendor_name }))}
              onOpen={(k) => { const x = allPos.find((p) => p.id === k); if (x) router.push(recordPath('/dashboard/p2p/purchase-orders/open', x)) }} />
          )}
          {rfqs.filter(canUploadOnRfq).map((r) => (
            <button key={`up-${r.id}`} data-tour="pr-detail-upload-po" type="button" disabled={busy} onClick={() => setUploadRfq(r)} style={primaryBtn}
              title={`Upload the Tally PO for ${r.rfq_number}`}>Upload PO{rfqs.length > 1 ? ` · ${r.rfq_number}` : ''}</button>
          ))}
          {canRaiseRfq && (
            <button data-tour="pr-detail-raise-rfq" type="button" disabled={busy} onClick={() => router.push(recordHref('/dashboard/p2p/rfq/new', pr, 'id', undefined, 'pr_id'))} style={primaryBtn}>Raise RFQ</button>
          )}
          {canCancel && (
            <button data-tour="pr-detail-cancel" type="button" disabled={busy} onClick={() => openPrompt('cancel')} style={dangerBtn}>Cancel Requisition</button>
          )}
          <button data-tour="pr-detail-back" onClick={() => router.push(backHref)} type="button" style={secondaryBtnStyle}>
            ← Back
          </button>
        </div>
      </div>

      {poApproveBlockedReason && (
        <div style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(245,158,11,0.08)', border: '1px solid rgba(245,158,11,0.25)', color: '#92400e', fontSize: 13 }}>
          Approve PO isn&apos;t available to you: {poApproveBlockedReason}
        </div>
      )}

      <MessageDialog open={!!error} variant="error" title="Cannot Complete Action" message={error} onClose={() => setError('')} />
      <ConfirmDialog open={confirmMoveGrn != null} danger={false} confirmLabel="Move to GRN"
        title={`Move ${(() => { const mp = allPos.find((x) => x.id === confirmMoveGrn); return mp ? poLabel(mp.po_number, mp.tally_po_number) : 'this PO' })()} to GRN?`}
        message="The store can then receive the goods against this PO. The requester is told."
        onCancel={() => setConfirmMoveGrn(null)}
        onConfirm={async () => {
          const id = confirmMoveGrn
          setConfirmMoveGrn(null)
          if (id == null) return
          setBusy(true)
          try { await poDeskApi.moveToGrn(id); await load() }
          catch (err) { setError(extractErrorMessages(err, 'Could not move the PO to GRN.').join(' ')) }
          finally { setBusy(false) }
        }} />

      {isDraft && (
        <div data-tour="pr-detail-draft-note" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(100,116,139,0.08)', border: '1px solid rgba(100,116,139,0.25)', color: TEXT.secondary, fontSize: 13 }}>
          This is a draft — only you can see it, and nobody has been asked to approve it. Click <b>Submit for Approval</b> when it&apos;s ready.
        </div>
      )}
      {editLockNote && (
        <div data-tour="pr-detail-edit-lock" style={{ padding: '10px 14px', marginBottom: 16, borderRadius: 10, background: 'rgba(245,158,11,0.08)', border: '1px solid rgba(245,158,11,0.25)', color: '#92400e', fontSize: 13 }}>
          Editing is locked: {editLockNote}
        </div>
      )}

      <div data-tour="pr-detail-tabs" role="tablist" aria-label="Requisition sections" style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 16 }}>
        {detailTabs.map(([k, label]) => (
          <button key={k} type="button" role="tab" aria-selected={tab === k} data-tour={`pr-detail-tab-${k}`} onClick={() => setTab(k)} style={chipBtnStyle(tab === k)}>{label}</button>
        ))}
      </div>

      {tab === 'details' && (
      <DetailCard tour="pr-detail-request-info">
        <VisSection vis={vis} k="detail_header">
        <DetailGroup title="What it is for">
          <DetailRow label="Purpose">{purposeLabel(pr.purpose)}</DetailRow>
          {/* Requisitions raised since 2026-10-27 have no category of their own (ITM): each line shows its own. */}
          {pr.category_code !== 'ITM' && <DetailRow label="Category">{pr.category_label || pr.category_code}</DetailRow>}
          <DetailRow label="Charged to">{pr.rnd_project_id ? `R&D project: ${pr.rnd_project_label || `#${pr.rnd_project_id}`}` : (pr.project_label || null)}</DetailRow>
          {pr.order_project_number && <DetailRow label="Project">{pr.order_project_number}</DetailRow>}
          {PROJECT_HEAD_PURPOSES.includes(pr.purpose || '') && (
            // Shown only, no Change here (owner, 2026-12-02).
            <DetailRow label="Project Head">{pr.project_head_name || null}</DetailRow>
          )}
          <DetailRow label="Requirement type">{pr.requirement_type || null}</DetailRow>
        </DetailGroup>
        </VisSection>
        <VisSection vis={vis} k="detail_people_dates">
        <DetailGroup title="People & dates" last={!pr.remarks}>
          <DetailRow label="Requested by">{pr.requested_by_name ? `${pr.requested_by_name}${pr.department ? ` · ${pr.department}` : ''}` : null}</DetailRow>
          <DetailRow label={lineBuyers.length > 1 ? 'Purchasers' : 'Purchaser'}>{lineBuyers.length > 1 ? lineBuyers.join(', ') : pr.assigned_buyer_name || null}</DetailRow>
          <DetailRow label="Request date">{formatDate(pr.request_date)}</DetailRow>
          <DetailRow label="Required by">{pr.required_date ? formatDate(pr.required_date) : null}</DetailRow>
          {/* People the requester asked to be told (for information, not approvers) — 2026-11-23. */}
          {!!pr.notify_people?.length && (
            <DetailRow label="Notified">
              {pr.notify_people.map((p) => `${p.name}${p.department ? ` · ${p.department}` : ''}${p.notified_at ? '' : ' (when submitted)'}`).join(', ')}
            </DetailRow>
          )}
        </DetailGroup>
        </VisSection>
        {pr.remarks && (
          <VisSection vis={vis} k="detail_remarks">
            <DetailGroup last>
              <DetailRow label="Remarks">{pr.remarks}</DetailRow>
            </DetailGroup>
          </VisSection>
        )}
      </DetailCard>
      )}

      {/* Line items sit inside Details, one tab (owner, 2026-12-03). */}
      {tab === 'details' && (
      <VisSection vis={vis} k="detail_lines">
      <div data-tour="pr-detail-items" style={{ ...sectionStyle, overflow: 'hidden' }}>
        <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Item Details</h2>
        {pr.items.some((it) => it.stock_status) && (
          <p style={{ fontSize: 12, color: TEXT.muted, margin: '0 0 14px' }}>
            {pr.items.filter((it) => it.stock_status === 'in_stock').length} of {pr.items.length} line(s) available in store stock
            {(() => { const t = pr.items.map((it) => it.stock_checked_at).filter(Boolean).sort().pop(); return t ? ` · checked ${formatDateTime(t)}` : '' })()}
            {pr.status === 'submitted' ? ' — re-checked automatically at approval.' : '.'}
          </p>
        )}
        {/* Full text in every cell; a horizontal scroll bar when the columns are wider than the card (owner, 2026-12-02). */}
        <div data-table-fit="off" style={{ overflowX: 'auto' }}>
        <table style={{ width: 'max-content', minWidth: '100%', borderCollapse: 'collapse', whiteSpace: 'nowrap' }}>
          <thead>
            <tr>
              {/* Order set by the owner (2026-12-02): SL, item, qty, UOM, part code, make, project, files (icons only), buyer,
                 then ship to, category, stock and status. Keys in LINE_COLUMNS follow the header labels. */}
              {['SL', 'Item Description', 'Qty', 'UOM', 'Part Code', 'Make', 'Project / Inhouse', 'Attachments', 'Purchaser', 'Ship To', 'Category', 'Stock', 'Fulfillment'].map((h, i) => {
                // Columns a role may hide (VisTh here, VisTd in the rows, same keys).
                const col = LINE_COLUMNS[h]
                return col
                  ? <VisTh key={h} vis={vis} table="detail_lines" k={col} style={thStyle}>{h}</VisTh>
                  : <th key={h} style={h === 'Qty' ? numThStyle : thStyle}>{h}{i === 0 && <RowCount count={pr.items.length} />}</th>
              })}
            </tr>
          </thead>
          <tbody>
            {pr.items.map((it, idx) => {
              const fulfillmentHex = FULFILLMENT_HEX[it.fulfillment_status] || '#64748b'
              const check = stockCheckResults[it.id]
              const showActions = canManageStock && it.fulfillment_status === 'pending'
              return (
              <Fragment key={it.id}>
                <tr>
                <td style={{ ...tdStyle, color: TEXT.secondary }}>{idx + 1}</td>
                <td style={{ ...tdStyle, minWidth: 200 }}>{it.item_code && <span style={{ fontWeight: 700, color: TEXT.heading }}>
                  <RecordLink base={RECORD_BASE.item} row={it} idKey="store_item_id" allowed={can('store', 'items', 'view')} title="Open the item" style={{ color: TEXT.heading, fontWeight: 700 }}>{it.item_code}</RecordLink> — </span>}
                  {/* Name and technical details apart (owner, 2026-12-03): a typed line stores "Name — details". */}
                  {(() => {
                    const cut = it.item_name.indexOf(' — ')
                    const name = cut < 0 ? it.item_name : it.item_name.slice(0, cut)
                    const spec = cut < 0 ? '' : it.item_name.slice(cut + 3).trim()
                    return (<>
                      <span style={{ fontWeight: 600, color: TEXT.heading }}>{name}</span>
                      {spec && <div style={{ fontSize: 12, color: TEXT.secondary, marginTop: 2 }}><span style={{ color: TEXT.muted }}>Technical details:</span> {spec}</div>}
                    </>)
                  })()}</td>
                <td style={numTdStyle}>{it.quantity.toLocaleString('en-IN')}</td>
                <VisTd vis={vis} table="detail_lines" k="uom" style={{ ...tdStyle, color: TEXT.secondary }}>{it.unit || '—'}</VisTd>
                <VisTd vis={vis} table="detail_lines" k="part_code" style={{ ...tdStyle, color: TEXT.secondary }}>{it.part_code || <span style={{ color: TEXT.muted, fontStyle: 'italic' }}>No part code</span>}</VisTd>
                <VisTd vis={vis} table="detail_lines" k="make" style={{ ...tdStyle, color: TEXT.secondary }}>{it.make || <span style={{ color: TEXT.muted, fontStyle: 'italic' }}>Make not given</span>}</VisTd>
                <td style={{ ...tdStyle, color: TEXT.secondary }}>
                  {it.project_inhouse === 'Project'
                    ? <span style={{ color: TEXT.heading, fontWeight: 600 }}>{(pr.rnd_project_id ? pr.rnd_project_label : pr.project_label) || 'Project'}</span>
                    : (it.project_inhouse || '—')}
                  {it.order_project_number && (
                    <div style={{ marginTop: 4 }}>
                      <OrderProjectChip opNumber={it.order_project_number} elementNo={it.order_project_element_no} label={it.order_project_element_label}
                        title={it.order_project_display || undefined}
                        onClick={can('projects', 'all_projects', 'view') ? () => router.push(recordPath('/dashboard/projects', it, 'order_project_id')) : undefined} />
                    </div>
                  )}
                </td>
                <td style={{ ...tdStyle, fontSize: 12.5 }}>
                  {(it.attachments.length === 0 || !seeAttachments) && <span style={{ color: TEXT.muted }}>—</span>}
                  {seeAttachments && it.attachments.map((a) => (
                    <div key={a.id} title={a.filename}>
                      <FileViewDownload compact hideName file={a}
                        getBlob={() => p2pApi.getAttachmentBlob(pr.id, a.id)}
                        getPreviewUrl={() => p2pApi.previewAttachment(pr.id, a.id)} />
                    </div>
                  ))}
                </td>
                <VisTd vis={vis} table="detail_lines" k="buyer" style={{ ...tdStyle, color: TEXT.secondary }}>{it.buyer_name || pr.assigned_buyer_name || <span style={{ color: TEXT.muted, fontStyle: 'italic' }}>Not assigned yet</span>}</VisTd>
                <VisTd vis={vis} table="detail_lines" k="ship_to" style={{ ...tdStyle, color: TEXT.secondary }}>{it.ship_to || '—'}</VisTd>
                <td style={{ ...tdStyle, color: TEXT.secondary }}>{it.category || '—'}</td>
                <VisTd vis={vis} table="detail_lines" k="in_stock" style={{ ...tdStyle, fontSize: 12.5 }}>
                  {it.stock_status ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 3, alignItems: 'flex-start' }}>
                      <Pill label={STOCK_LABELS[it.stock_status] || it.stock_status} hex={STOCK_HEX[it.stock_status] || '#64748b'} />
                      {it.stock_status === 'partial' && it.stock_available_qty != null && (
                        <span style={{ fontSize: 11, color: TEXT.muted }}>{it.stock_available_qty} of {it.quantity} available</span>
                      )}
                    </div>
                  ) : (
                    <span style={{ color: TEXT.muted }}>—</span>
                  )}
                </VisTd>
                <td style={{ ...tdStyle, fontSize: 12.5 }}>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 6, alignItems: 'flex-start' }}>
                    {/* Before the PR is approved nothing can be decided on a line (owner, 2026-12-03). */}
                    {/* After approval: the line's own stage - RFQ, PO submitted / approved, pending from vendor, GRN, quality (2026-12-03). */}
                    <Pill label={it.fulfillment_status === 'pending' && PRE_APPROVAL_FULFILLMENT[pr.status] ? PRE_APPROVAL_FULFILLMENT[pr.status] : (it.progress_label || FULFILLMENT_LABELS[it.fulfillment_status] || it.fulfillment_status)}
                      hex={(it.progress_state && PROGRESS_HEX[it.progress_state]) || fulfillmentHex} />
                    {it.fulfillment_status === 'sent_to_procurement' && (it.issued_qty || 0) > 0 && (
                      <span style={{ fontSize: 11, color: TEXT.muted }}>{it.issued_qty} issued from stock · buying {it.quantity - (it.issued_qty || 0)}</span>
                    )}
                    {it.fulfillment_status === 'stock_issued' && (
                      <span style={{ fontSize: 11, color: TEXT.muted }}>{it.issued_qty} {it.unit || ''} @ {it.issued_from_location_name || '—'}</span>
                    )}
                    {(lineDelivery[it.id] || []).map((d) => (
                      <span key={d.po} style={{ fontSize: 11, color: d.late > 0 ? '#b91c1c' : TEXT.muted, fontWeight: d.late > 0 ? 600 : 400 }}>
                        Delivery by {formatDate(d.date)}{(lineDelivery[it.id] || []).length > 1 ? ` (${d.po})` : ''}{d.late > 0 ? ` · late by ${d.late} day${d.late === 1 ? '' : 's'}` : ''}
                      </span>
                    ))}
                  </div>
                </td>
                </tr>
                {showActions && (
                  <tr key={`${it.id}-stock`}>
                    <td colSpan={lineColCount} style={{ ...tdStyle, padding: '10px 14px', background: 'rgba(148,163,184,0.06)' }}>
                      {stockCheckLoading[it.id] ? (
                        <p style={{ fontSize: 12.5, color: TEXT.secondary, margin: 0 }}>Checking store stock…</p>
                      ) : stockCheckErrors[it.id] ? (
                        <p style={{ fontSize: 12.5, color: '#b91c1c', margin: 0 }}>{stockCheckErrors[it.id]}</p>
                      ) : !check ? null : !check.matched ? (
                        <p style={{ fontSize: 12.5, color: TEXT.secondary, margin: 0 }}>{check.message || 'No matching store item found.'}</p>
                      ) : (
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 20, alignItems: 'flex-end' }}>
                          <div>
                            <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 3px' }}>Matched Store Item</p>
                            <p style={{ fontSize: 12.5, color: TEXT.body, margin: 0 }}>{check.store_item_code} — {check.store_item_name}</p>
                          </div>
                          <div>
                            <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 3px' }}>At Ship-To ({it.ship_to || '—'})</p>
                            <p style={{ fontSize: 12.5, color: TEXT.body, margin: 0 }}>
                              {check.ship_to_location ? `${check.ship_to_location.available_qty} available` : it.ship_to ? 'Not a store — pick one below' : 'Not set — pick a store below'}
                            </p>
                          </div>
                          <div>
                            <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 3px' }}>Total (All Locations)</p>
                            <p style={{ fontSize: 12.5, color: TEXT.body, margin: 0 }}>{check.total_across_locations?.available_qty ?? 0} available</p>
                          </div>
                          <div>
                            <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 3px' }}>Requested Qty</p>
                            <p style={{ fontSize: 12.5, color: TEXT.body, margin: 0 }}>{check.requested_qty}</p>
                          </div>
                          {(() => {
                            // Issue from whichever store actually holds the
                            // stock — the line's Ship To is often blank or not a
                            // store location, and that must not force a purchase.
                            const locs = check.locations || []
                            const shipToId = check.ship_to_location?.location_id
                            const defaultLoc = (shipToId && locs.some((l) => l.location_id === shipToId) ? shipToId : locs[0]?.location_id) ?? null
                            const selectedLocId = issueLocByItem[it.id] ? Number(issueLocByItem[it.id]) : defaultLoc
                            const selectedLoc = locs.find((l) => l.location_id === selectedLocId)
                            const fullyCovered = locs.some((l) => l.available_qty >= check.requested_qty)
                            const maxIssue = Math.min(check.requested_qty, selectedLoc?.available_qty ?? 0)
                            const issueQty = issueQtyByItem[it.id] != null ? Number(issueQtyByItem[it.id]) : maxIssue
                            const buyQty = check.requested_qty - (issueQty > 0 ? issueQty : 0)
                            return (
                              <>
                                {locs.length > 0 && canIssueStock && (
                                  <>
                                    <div>
                                      <label style={{ ...labelStyle, marginBottom: 4 }}>Issue From</label>
                                      <Select
                                        data-tour="pr-detail-issue-from"
                                        value={selectedLocId ?? ''}
                                        onChange={(e) => setIssueLocByItem((prev) => ({ ...prev, [it.id]: e.target.value }))}
                                        style={{ ...inputStyle, width: 'auto', minWidth: 180 }}
                                      >
                                        {locs.map((l) => (
                                          <option key={l.location_id!} value={l.location_id!}>{l.location_name || `Location ${l.location_id}`} — {l.available_qty} available</option>
                                        ))}
                                      </Select>
                                    </div>
                                    <div>
                                      <label style={{ ...labelStyle, marginBottom: 4 }}>Issue Qty</label>
                                      <input
                                        data-tour="pr-detail-issue-qty"
                                        type="number"
                                        min={0}
                                        max={maxIssue}
                                        value={issueQtyByItem[it.id] ?? String(maxIssue)}
                                        onChange={(e) => setIssueQtyByItem((prev) => ({ ...prev, [it.id]: e.target.value }))}
                                        style={{ ...inputStyle, width: 90 }}
                                      />
                                    </div>
                                  </>
                                )}
                                <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
                                  {selectedLocId != null && !canIssueStock && (
                                    <span style={{ fontSize: 12, color: TEXT.secondary }}>Waiting for the Store Manager to issue from stock{!fullyCovered ? ' — or send it to procurement' : ''}.</span>
                                  )}
                                  {selectedLocId != null && canIssueStock && (
                                    <button
                                      data-tour="pr-detail-issue-btn"
                                      type="button"
                                      disabled={busy}
                                      onClick={() => { setIssuePrompt({ itemId: it.id, locationId: selectedLocId, qty: issueQty }); openPrompt('issue') }}
                                      style={smallPrimaryBtnStyle}
                                    >
                                      {buyQty > 0 ? `Issue ${issueQty} & Buy ${buyQty}` : 'Issue from Stock'}
                                    </button>
                                  )}
                                  {!fullyCovered && (canEditPr || isAdmin) && prFeature('fulfilment', 'edit') && (
                                    <button
                                      data-tour="pr-detail-send-procurement-btn"
                                      type="button"
                                      disabled={busy}
                                      onClick={() => setConfirmProcurementItemId(it.id)}
                                      style={smallSecondaryBtnStyle}
                                    >
                                      Send to Procurement
                                    </button>
                                  )}
                                </div>
                              </>
                            )
                          })()}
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
      </VisSection>
      )}

      {/* PR approval sits under Details, one tab (owner, 2026-12-02). */}
      {tab === 'details' && (
      <VisSection vis={vis} k="detail_approval_flow">
      {prViaEngine ? (
        <div data-tour="pr-detail-approval">
          <ApprovalPanel entityType="p2p_request" entityId={pr.id} onChanged={load} title="PR approval" />
        </div>
      ) : (
      <div data-tour="pr-detail-approval" style={sectionStyle}>
        <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 14px' }}>PR approval</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 14 }}>
          {approvalRoles.map((r) => {
            const pill = rowPill(r.role, r.approvedAt)
            const note = rejectedByRole === r.role ? pr.rejected_reason || r.comment : r.comment
            return (
              <div key={r.role}>
                <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 3px' }}>{r.label}</p>
                {r.id == null ? (
                  <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>— not assigned</p>
                ) : (
                  <>
                    <p style={{ fontSize: 13.5, margin: 0, display: 'flex', alignItems: 'center', gap: 6, color: TEXT.body }}>
                      {(rejectedByRole === r.role ? pr.rejected_by_name : null) || r.name || '—'}
                      <Pill label={pill.text} hex={pill.color} />
                    </p>
                    {note && <p style={{ fontSize: 12, color: TEXT.secondary, margin: '4px 0 0', fontStyle: 'italic' }}>&quot;{note}&quot;</p>}
                  </>
                )}
              </div>
            )
          })}
          {terminalNote && (
            <div>
              <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 3px' }}>{terminalNote.label}</p>
              <p style={{ fontSize: 13.5, margin: 0, display: 'flex', alignItems: 'center', gap: 6, color: TEXT.body }}>
                {terminalNote.name || '—'}
                <Pill label={terminalNote.label} hex={terminalNote.color} />
              </p>
              {terminalNote.reason && <p style={{ fontSize: 12, color: TEXT.secondary, margin: '4px 0 0', fontStyle: 'italic' }}>&quot;{terminalNote.reason}&quot;</p>}
            </div>
          )}
        </div>
      </div>
      )}
      </VisSection>
      )}

      {tab === 'procurement' && (<>
      <VisSection vis={vis} k="detail_tracker">
      {!isDraft && (
        vis.preview ? (
          <div data-tour="pr-detail-tracker" style={sectionStyle}>
            <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 6px' }}>Progress</h2>
            <p style={{ fontSize: 13, color: TEXT.secondary, margin: 0 }}>The buying progress of every line (RFQ, order, goods received) shows here once the requisition is approved.</p>
          </div>
        ) : (
        <PrTracker prId={pr.id} refreshKey={trackerKey} rfqLinkable={canOpenRfq} meId={user?.id} allLines={allLines} seeAll={seeAllRfqs} onChanged={load}
          canReassign={allLines && procurementOpen && canEditPr && canFeature('p2p', 'purchase_requisitions', 'buyer', 'edit')}
          canShortClose={procurementOpen && canEditPr && canFeature('p2p', 'purchase_requisitions', 'close', 'edit')} />
        )
      )}
      </VisSection>

      {/* RFQs section removed (owner, 2026-12-02): Open RFQ / Raise RFQ / Upload PO sit in the page header. */}

      {canFeature('p2p', 'rfq', 'vendor_quotes', 'view') && rfqs.filter((r) => (r.attachments || []).length > 0 && rfqReadable(r)).map((r) => (
        <div key={r.id} data-tour="pr-detail-vendor-quotations" style={sectionStyle}>
          <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 14px' }}>Vendor Quotations{rfqs.length > 1 ? ` — ${r.rfq_number}` : ''}</h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 14 }}>
            {r.attachments.map((a) => (
              <div key={a.id} style={{ borderRadius: 12, border: `1px solid ${BORDER.normal}`, padding: 12 }}>
                <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 6px' }}>{a.vendor_tier}</p>
                <p style={{ fontSize: 13.5, fontWeight: 600, color: TEXT.heading, margin: '0 0 2px' }}>{a.vendor_name || '—'}</p>
                <FileViewDownload file={a}
                  getBlob={() => rfqApi.getAttachmentBlob(r.id, a.id)}
                  getPreviewUrl={() => rfqApi.previewAttachment(r.id, a.id)} />
              </div>
            ))}
          </div>
        </div>
      ))}

      {/* A viewer who can't read the PO list (the requester) still sees every PO of the requisition and where each one's
          approval is (owner, 2026-12-02): one card per PO from the tracker - number, vendor, stage, delivery, approval steps. */}
      {seePoBlock && !vis.preview && trackerPoList.length > allPos.length && (
        <div data-tour="pr-detail-po-list-requester" style={sectionStyle}>
          <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 4px' }}>Purchase orders of this requisition</h2>
          <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '0 0 14px' }}>{trackerPoList.length} purchase order{trackerPoList.length === 1 ? '' : 's'}. Each is approved on its own; the amounts are shown only to the approvers, the purchaser and Accounts.</p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {trackerPoList.map((x) => {
              const a = x.approval
              const waiting = a ? Array.from(new Set(a.steps.filter((t) => t.status === 'pending').map((t) => `${t.approver_name || 'approver'} (${t.stage_name})`))) : []
              return (
                <div key={x.po_id} style={{ border: `1px solid ${BORDER.normal}`, borderRadius: 12, padding: '12px 14px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 6 }}>
                    <span style={{ fontSize: 14, fontWeight: 700, color: TEXT.heading }}><PoNo po={x.po_number} tally={x.tally_po_number} /></span>
                    <Pill label={x.stage_label} hex="#2563eb" />
                    {myPoActions.includes(x.po_id) && <Pill label="Needs your action" hex="#dc2626" title="This PO is waiting for your approval" />}
                    {x.vendor_name && <span style={{ fontSize: 12.5, color: TEXT.secondary }}>{x.vendor_name}</span>}
                    {x.expected_delivery && <span style={{ fontSize: 12.5, color: (x.late_days || 0) > 0 ? '#b91c1c' : TEXT.muted }}>Delivery by {formatDate(x.expected_delivery)}{(x.late_days || 0) > 0 ? ` · late by ${x.late_days} day${x.late_days === 1 ? '' : 's'}` : ''}</span>}
                  </div>
                  <p style={{ fontSize: 13, color: TEXT.body, margin: '0 0 8px' }}>
                    {!a ? 'Not sent for approval yet.'
                      : a.status === 'approved' ? 'Approved.'
                      : a.status === 'rejected' ? 'Rejected in approval.'
                      : a.status === 'returned' ? 'Returned for changes.'
                      : waiting.length ? <>Waiting for <b>{waiting.join(' / ')}</b>.</> : 'Waiting for approval.'}
                  </p>
                  {a && a.steps.length > 0 && <ApprovalStages compact steps={a.steps.map((t) => ({ ...t, comment: null }))} />}
                </div>
              )
            })}
          </div>
        </div>
      )}

      {seePoBlock && (po || vis.preview) && !(trackerPoList.length > allPos.length) && (
        <VisSection vis={vis} k="detail_purchase_order">
        {po ? (
        <DetailCard tour="pr-detail-po-info">
          {/* Several POs: the list on the left, the picked PO on the right (owner, 2026-12-02). Stacks on a narrow screen. */}
          <div style={allPos.length > 1 ? { display: 'flex', gap: 20, alignItems: 'flex-start', flexWrap: 'wrap' } : undefined}>
          {allPos.length > 1 && (
            <div role="tablist" aria-orientation="vertical" aria-label="Purchase orders of this requisition" data-tour="pr-detail-po-list"
              style={{ flex: '0 0 240px', display: 'flex', flexDirection: 'column', gap: 8, position: 'sticky', top: 12, paddingRight: 16, borderRight: `1px solid ${BORDER.normal}` }}>
              <span style={{ fontSize: 12, color: TEXT.muted }}>{allPos.length} purchase orders{myPoActions.some((id) => allPos.some((x) => x.id === id)) ? ` · ${allPos.filter((x) => myPoActions.includes(x.id)).length} need your action` : ''}</span>
              {[...allPos].sort((a, b) => Number(myPoActions.includes(b.id)) - Number(myPoActions.includes(a.id))).map((x) => {
                const on = x.id === po.id
                return (
                  <button key={x.id} type="button" role="tab" aria-selected={on} onClick={() => setPickedPoId(x.id)}
                    style={{ ...secondaryBtnStyle, display: 'block', textAlign: 'left', whiteSpace: 'normal', padding: '8px 12px', borderRadius: 10, border: `1px solid ${on ? '#FF7A45' : BORDER.normal}`, background: on ? 'rgba(255,122,69,0.08)' : 'transparent' }}>
                    <div style={{ fontSize: 13, fontWeight: 700, color: TEXT.heading }}><PoNo po={x.po_number} tally={x.tally_po_number} stacked /></div>
                    {x.vendor_name && <div style={{ fontSize: 12, color: TEXT.secondary }}>{x.vendor_name}</div>}
                    {myPoActions.includes(x.id) && <div style={{ marginTop: 4 }}><Pill label="Needs your action" hex="#dc2626" title="This PO is waiting for your approval" /></div>}
                  </button>
                )
              })}
            </div>
          )}
          <div style={allPos.length > 1 ? { flex: '1 1 480px', minWidth: 0 } : undefined}>
          {poNotice && <div role="status" style={{ padding: '10px 14px', marginBottom: 14, borderRadius: 10, background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.25)', color: '#166534', fontSize: 13 }}>{poNotice}</div>}
          {(canSendDraftPo || canDiscardPo) && draftPoRfq && (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap', marginBottom: 14, fontSize: 12.5, color: TEXT.secondary }}>
              {draftPoFromAccounts
                ? <span>The purchaser sends this PO for approval from Add terms pages. Discard only if the PO is no longer wanted - it cancels the PO and its quantity goes back to open.</span>
                : <span>This PO is a draft (not sent for approval). To send it again after changes, use Edit &amp; send for approval. Discard only if the PO is no longer wanted - it cancels the PO and its quantity goes back to open.</span>}
              <div style={{ display: 'inline-flex', gap: 8, flexWrap: 'wrap' }}>
                {canSendDraftPo && (
                  <button type="button" data-tour="pr-detail-send-po-draft" disabled={busy} style={smallPrimaryBtnStyle}
                    onClick={() => router.push(recordHref('/dashboard/p2p/purchase-orders/new', draftPoRfq, 'id', { po: refOf(po) }, 'rfq'))}>Edit &amp; send for approval</button>
                )}
                {canDiscardPo && (
                  <button type="button" data-tour="pr-detail-discard-po-draft" disabled={busy} style={{ ...smallSecondaryBtnStyle, color: '#b91c1c' }}
                    onClick={() => { setPoNotice(''); setDiscardPoTarget({ rfqId: draftPoRfq.id, poId: po.id, poNumber: poLabel(po.po_number, po.tally_po_number), vendorName: po.vendor_name }) }}>Discard draft PO</button>
                )}
              </div>
            </div>
          )}
          <DetailSummary
            title={`Purchase Order ${poLabel(po.po_number, po.tally_po_number)}`}
            text={`Order placed with ${po.vendor_name || 'the vendor'} for ${poLines.length || 'the'} line${poLines.length === 1 ? '' : 's'} of this requisition.`}
            meta={<>
              <Pill label={PO_STATUS_LABELS[po.status] || po.status} hex={PO_STATUS_HEX[po.status] || '#64748b'} />
              <span>PO date {formatDate(po.po_date)}</span>
              {po.expected_delivery && <span>· Delivery by {formatDate(po.expected_delivery)}</span>}
            </>}
          />
          <DetailGroup>
            {/* What the PO is for, the Project Head and who asked for it (owner, 2026-12-02) - the approver's first questions. */}
            <DetailRow label="For project">{pr.rnd_project_id ? `R&D project: ${pr.rnd_project_label || `#${pr.rnd_project_id}`}` : (pr.project_label || null)}</DetailRow>
            {PROJECT_HEAD_PURPOSES.includes(pr.purpose || '') && <DetailRow label="Project Head">{pr.project_head_name || null}</DetailRow>}
            <DetailRow label="Requested by">{pr.requested_by_name ? `${pr.requested_by_name}${pr.department ? ` · ${pr.department}` : ''}` : null}</DetailRow>
            <DetailRow label="Vendor">{po.vendor_name ? <RecordLink base={RECORD_BASE.vendor} row={po} idKey="vendor_id" allowed={can('p2p', 'vendors', 'view')} title="Open the vendor">{po.vendor_name}</RecordLink> : null}</DetailRow>
            {/* Where the goods go (owner, 2026-12-03) - the GRN receives into this store by default. */}
            {(po.plant_name || po.ship_to_location_name) && (
              <DetailRow label="Ship to">
                {[po.plant_name, po.ship_to_location_name].filter(Boolean).join(' · ')}
                <div style={{ fontSize: 12, color: TEXT.muted, marginTop: 2 }}>
                  {po.ship_to_address || `No address saved - add it in Organization › Branches › ${po.plant_name || 'the plant'} › Addresses (or on the store).`}
                </div>
              </DetailRow>
            )}
            <DetailRow label="Expected delivery">
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                {po.expected_delivery ? formatDate(po.expected_delivery) : 'Not set'}
                {/* The PO's buyer (or the Purchase head) moves the date while the goods are awaited; the server checks again. */}
                {['issued', 'acknowledged', 'partially_fulfilled'].includes(po.status)
                  && (allLines || (po.rfq_id != null && (rfqs.find((x) => x.id === po.rfq_id)?.buyer_id ?? rfqs.find((x) => x.id === po.rfq_id)?.created_by_id) === user?.id)) && (
                  <button type="button" data-tour="pr-detail-po-redate" onClick={() => setRedatePo({ po_id: po.id, po_number: po.po_number, tally_po_number: po.tally_po_number, expected_delivery: po.expected_delivery || null })}
                    style={smallSecondaryBtnStyle}>Change</button>
                )}
              </span>
            </DetailRow>
            {/* "Sent to store" row removed (owner, 2026-12-02). */}
            {po.closed_at && (
              <DetailRow label="Closed">
                {`${formatDate(po.closed_at)}${po.closed_by_name ? ` by ${po.closed_by_name}` : ''}${po.close_reason ? ` — ${po.close_reason}` : ''}`}
              </DetailRow>
            )}
            {seePrices && <DetailRow label="PO value (incl. tax)">{poLinesTotal != null ? money(poLinesTotal) : null}</DetailRow>}
            {canFeature('p2p', 'purchase_orders', 'po_document', 'view') && (
              <DetailRow label="Tally PO no.">{po.external_ref || null}</DetailRow>
            )}
            {canFeature('p2p', 'purchase_orders', 'po_document', 'view') && (
              <DetailRow label="Tally PO (PDF)">
                {po.document_filename && (po.rfq_id ?? rfqs[0]?.id) ? (
                  <FileViewDownload file={{ id: po.id, filename: po.document_filename }}
                    getBlob={() => rfqApi.getPoDocumentBlob((po.rfq_id ?? rfqs[0]?.id) as number, po.id)} />
                ) : <span style={{ color: TEXT.muted }}>No document attached yet</span>}
              </DetailRow>
            )}
            {/* Send the approved PO to the vendor from the PO itself (owner, 2026-12-02): Terms pages, Download PO + terms,
                Send to vendor. Shows only for the PO's buyer, the Purchase head and Accounts (it hides itself for anyone else). */}
            {po.status !== 'cancelled' && (allLines || can('p2p', 'purchase_orders', 'create') || can('p2p', 'purchase_orders', 'edit')
              || (po.rfq_id != null && (rfqs.find((x) => x.id === po.rfq_id)?.buyer_id ?? rfqs.find((x) => x.id === po.rfq_id)?.created_by_id) === user?.id)) && (
              <DetailRow label="Send to vendor">
                <PoVendorActions key={po.id} poId={po.id} poNumber={po.po_number} tallyPoNumber={po.tally_po_number} refreshKey={po.status} onSent={load} onChanged={load} />
              </DetailRow>
            )}
            {/* Move to GRN (owner, 2026-12-03): the PO's purchaser (Purchase head / admin as stand-ins), once the
                Accounts PO is approved and not yet with the store. The server checks the approval and the right again. */}
            {po.status !== 'cancelled' && po.store_release_required && !po.released_to_store_at
              && (isAdmin || allLines || (po.rfq_id != null && (rfqs.find((x) => x.id === po.rfq_id)?.buyer_id ?? rfqs.find((x) => x.id === po.rfq_id)?.created_by_id) === user?.id)) && (
              <DetailRow label="Store">
                {trackerApprovals[po.id]?.status === 'approved'
                  ? <button type="button" data-tour="pr-detail-move-to-grn" disabled={busy} onClick={() => setConfirmMoveGrn(po.id)} style={smallPrimaryBtnStyle}>Move to GRN</button>
                  : <span style={{ fontSize: 12.5, color: TEXT.muted }}>Move to GRN opens once the PO is approved.</span>}
              </DetailRow>
            )}
            {po.released_to_store_at && (
              <DetailRow label="Store">Sent to store {formatDate(po.released_to_store_at)}{po.released_to_store_by_name ? ` by ${po.released_to_store_by_name}` : ''} - the store can receive it (GRN).</DetailRow>
            )}
          </DetailGroup>
          {poLines.length > 0 && (
            <div style={{ overflow: 'auto', marginTop: 14 }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 640 }}>
                <thead>
                  <tr>
                    {(seePrices ? ['SL', 'Item', 'Qty', 'Unit Price', 'Tax %', 'Line Total'] : ['SL', 'Item', 'Qty', 'Tax %']).map((h, i) => (
                      <th key={h} style={h === 'SL' || h === 'Item' ? thStyle : numThStyle}>{h}{i === 0 && <RowCount count={poLines.length} />}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {poLines.map((l, idx) => (
                    <tr key={l.id}>
                      <td style={{ ...tdStyle, color: TEXT.secondary }}>{idx + 1}</td>
                      <td style={tdStyle}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                          <span>
                            {l.item_code && <span style={{ fontWeight: 700, color: TEXT.heading }}>
                              <RecordLink base={RECORD_BASE.item} row={l} idKey="store_item_id" allowed={can('store', 'items', 'view')} title="Open the item" style={{ color: TEXT.heading, fontWeight: 700 }}>{l.item_code}</RecordLink> — </span>}
                            {l.item_name}{l.make ? <span style={{ color: TEXT.muted }}> · {l.make}</span> : null}
                          </span>
                          {l.category && l.category !== 'stock' && (
                            <Pill label={l.category === 'service' ? 'Service' : 'Asset'} hex={l.category === 'service' ? '#7c3aed' : '#0891b2'}
                              title={l.category === 'service' ? 'Service — confirmed on a service entry, never store stock' : 'Asset — received on the GRN, capitalised by Finance, never store stock'} />
                          )}
                        </div>
                        {(l.closed_short_qty || 0) > 0 && (
                          <div style={{ marginTop: 6 }}>
                            <Pill label={`Closed short: ${(l.closed_short_qty || 0).toLocaleString('en-IN', { maximumFractionDigits: 3 })} ${l.unit || ''} written off`.trim()} hex="#475569"
                              title="Accounts closed this PO; this quantity was not received and will not come." />
                          </div>
                        )}
                        {!l.store_item_id && (
                          <div data-tour="pr-detail-po-link-item" style={{ marginTop: 6, display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                            <Pill label="Not linked to Item Master" hex="#b45309" />
                            {canLinkPoLines && (
                              <button type="button" onClick={() => startLink(l.id)} style={smallSecondaryBtnStyle}>Link to Item Master</button>
                            )}
                          </div>
                        )}
                      </td>
                      <td style={numTdStyle}>{l.quantity.toLocaleString('en-IN')} {l.unit || ''}</td>
                      {seePrices && <td style={numTdStyle}>{money(l.unit_price)}</td>}
                      <td style={numTdStyle}>{l.tax_rate != null ? `${l.tax_rate}%` : '—'}</td>
                      {seePrices && <td style={{ ...numTdStyle, fontWeight: 600 }}>{money(l.line_total)}</td>}
                    </tr>
                  ))}
                  {seePrices && (
                  <tr>
                    <td colSpan={5} style={{ ...numTdStyle, fontWeight: 700, color: TEXT.heading, borderTop: `1px solid ${BORDER.normal}` }}>Total</td>
                    <td style={{ ...numTdStyle, fontWeight: 700, color: TEXT.heading, borderTop: `1px solid ${BORDER.normal}` }}>{money(poLinesTotal)}</td>
                  </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
          {/* This PO's own approval, delivery costs and service entries, next to the PO they belong to (owner, 2026-12-02). */}
          {poViaEngine && po.status !== 'cancelled' && (
            <div data-tour="pr-detail-po-approval" style={{ marginTop: 16 }}>
              <ApprovalPanel key={po.id} entityType="p2p_purchase_order" entityId={po.id} onChanged={load}
                forbiddenNote="Waiting for approval. The approvers, amount and comments are shown only to this PO's approvers, its purchaser and Accounts."
                forbiddenContent={(() => {
                  // The requester sees whose approval the PO is at (owner, 2026-12-02): stages and names from the tracker, no amount or comments.
                  const a = trackerApprovals[po.id]
                  if (!a || !a.steps.length) return undefined
                  const waiting = Array.from(new Set(a.steps.filter((x) => x.status === 'pending').map((x) => `${x.approver_name || 'approver'} (${x.stage_name})`)))
                  return (
                    <div>
                      <p style={{ fontSize: 13, color: TEXT.body, margin: '0 0 10px' }}>
                        {a.status === 'approved' ? 'Approved.' : a.status === 'rejected' ? 'Rejected in approval.' : a.status === 'returned' ? 'Returned for changes.' : waiting.length ? <>Waiting for <b>{waiting.join(' / ')}</b>.</> : 'Waiting for approval.'}
                        <span style={{ color: TEXT.muted }}> The amount and comments are shown only to the approvers, the purchaser and Accounts.</span>
                      </p>
                      <ApprovalStages compact steps={a.steps.map((x) => ({ ...x, comment: null }))} />
                    </div>
                  )
                })()}
                title={`PO Approval — ${poLabel(po.po_number, po.tally_po_number)}`} />
            </div>
          )}
          {/* Delivery costs are entered with the PO upload, not here (owner, 2026-12-02). */}
          {canFeature('p2p', 'purchase_orders', 'service_entries', 'view') && poLines.some((l) => l.category === 'service') && (
            <div style={{ marginTop: 16 }}><ServiceEntriesPanel key={po.id} poId={po.id} poOpen={['issued', 'acknowledged', 'partially_fulfilled'].includes(po.status)} onChanged={load} /></div>
          )}
          </div>
          </div>
        </DetailCard>
        ) : (
          <DetailCard>
            <p style={{ fontSize: 13, color: TEXT.secondary, margin: 0 }}>The Purchase Order card (vendor, PO lines, PO document) shows here once the requisition has an order.</p>
          </DetailCard>
        )}
        </VisSection>
      )}

      {poViaEngine && engine?.po_id ? (seePoBlock && po ? null : (
        // One approval card per PO waiting for a decision: each PO is approved or rejected on its own,
        // by its own approvers, and one PO's decision never touches the others.
        <div data-tour="pr-detail-po-approval">
          {(() => {
            const ids = pendingPoIdsOf(pr)
            const shown = ids.length ? ids : [engine.po_id as number]
            return shown.map((id, i) => {
              const lp = allPos.find((x) => x.id === id)
              const label = lp ? poLabel(lp.po_number, lp.tally_po_number) : undefined
              return (
                <Fragment key={id}>
                  {shown.length > 1 && i === 0 && (
                    <p style={{ fontSize: 12.5, color: TEXT.secondary, margin: '0 0 8px' }}>
                      {shown.length} purchase orders of this requisition are waiting for approval. Each one is decided on its own below.
                    </p>
                  )}
                  <ApprovalPanel entityType="p2p_purchase_order" entityId={id} onChanged={load}
                    forbiddenNote="Waiting for approval. The approvers, amount and comments are shown only to this PO's approvers, its purchaser and Accounts."
                    title={shown.length > 1 ? `PO Approval — ${label || `PO ${i + 1} of ${shown.length}`}` : 'PO Approval'} />
                </Fragment>
              )
            })
          })()}
        </div>
      )) : showPoApproval && (pr.approval_scheme === 'engine' && !poRaised ? (
        <div data-tour="pr-detail-po-approval" style={sectionStyle}>
          <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 8px' }}>PO Approval</h2>
          <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>PO not sent for approval yet. It goes through the &ldquo;Purchase order&rdquo; workflow (Organization › Approval Workflows).</p>
        </div>
      ) : (
      <div data-tour="pr-detail-po-approval" style={sectionStyle}>
        <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 14px' }}>PO Approval</h2>
        {isMatrixPr ? (
          !poRaised ? (
            <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>PO not raised yet. It will go to {(pr.po_approval_role_labels || []).join(', ')}; all of them must approve (any one Senior manager).</p>
          ) : (
            <div>
              <p style={{ fontSize: 13.5, color: TEXT.body, margin: '0 0 12px' }}>All of these must approve the PO (any one Senior manager).</p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 14 }}>
                {(pr.po_approval_panel || []).map((a) => {
                  const rejectedHere = pr.status === 'rejected' && rejectedByRole === a.role
                  const pill = rejectedHere
                    ? { text: 'Rejected', bg: 'rgba(220,38,38,0.1)', color: '#dc2626' }
                    : a.approved_at
                    ? { text: 'Approved', bg: 'rgba(34,197,94,0.12)', color: '#16a34a' }
                    : { text: 'Pending', bg: 'rgba(148,163,184,0.15)', color: '#64748b' }
                  const actor = rejectedHere ? pr.rejected_by_name : a.approved_by_name
                  const note = rejectedHere ? pr.rejected_reason : a.comment
                  return (
                    <div key={a.role}>
                      <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 3px' }}>{a.role_label}</p>
                      {actor ? (
                        <p style={{ fontSize: 13.5, margin: 0, display: 'flex', alignItems: 'center', gap: 6, color: TEXT.body }}>
                          {actor}
                          <Pill label={pill.text} hex={pill.color} />
                        </p>
                      ) : a.people.length ? (
                        <p style={{ fontSize: 13.5, margin: 0, display: 'flex', alignItems: 'center', gap: 6, color: TEXT.body, flexWrap: 'wrap' }}>
                          {a.people.map((p) => p.name || `User #${p.id}`).join(a.role === 'director' ? ' / ' : ', ')}
                          <Pill label={pill.text} hex={pill.color} />
                        </p>
                      ) : (
                        <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>— nobody holds this role</p>
                      )}
                      {note && <p style={{ fontSize: 12, color: TEXT.secondary, margin: '4px 0 0', fontStyle: 'italic' }}>&quot;{note}&quot;</p>}
                    </div>
                  )
                })}
                {pr.status === 'rejected' && !(pr.po_approval_panel || []).some((a) => a.role === rejectedByRole) && (
                  <div>
                    <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 3px' }}>Rejected</p>
                    <p style={{ fontSize: 13.5, margin: 0, display: 'flex', alignItems: 'center', gap: 6, color: TEXT.body }}>
                      {pr.rejected_by_name || '—'}
                      <Pill label={`Rejected${pr.rejected_by_role ? ` as ${p2pRoleLabel(pr.rejected_by_role)}` : ''}`} hex="#dc2626" />
                    </p>
                    {pr.rejected_reason && <p style={{ fontSize: 12, color: TEXT.secondary, margin: '4px 0 0', fontStyle: 'italic' }}>&quot;{pr.rejected_reason}&quot;</p>}
                  </div>
                )}
              </div>
            </div>
          )
        ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 14 }}>
          {poApprovalRoles.map((r) => {
            const pill = rowPill(r.role, r.approvedAt)
            const note = rejectedByRole === r.role ? pr.rejected_reason || r.comment : r.comment
            const actor = rejectedByRole === r.role ? pr.rejected_by_name : r.name
            return (
              <div key={r.role}>
                <p style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted, margin: '0 0 3px' }}>{r.label}</p>
                {!poRaised ? (
                  <p style={{ fontSize: 13.5, color: TEXT.muted, margin: 0 }}>— PO not raised yet</p>
                ) : (
                  <>
                    <p style={{ fontSize: 13.5, margin: 0, display: 'flex', alignItems: 'center', gap: 6, color: TEXT.body }}>
                      {actor || '—'}
                      <Pill label={pill.text} hex={pill.color} />
                    </p>
                    {note && <p style={{ fontSize: 12, color: TEXT.secondary, margin: '4px 0 0', fontStyle: 'italic' }}>&quot;{note}&quot;</p>}
                  </>
                )}
              </div>
            )
          })}
        </div>
        )}
      </div>
      ))}

      {redatePo && pr && <ChangeDeliveryDialog prId={pr.id} po={redatePo} onClose={() => setRedatePo(null)} onDone={() => { setRedatePo(null); setPoNotice(`New delivery date saved for ${poLabel(redatePo.po_number, redatePo.tally_po_number)}. The requester was told.`); load() }} />}
      {/* Delivery costs and service entries sit inside the picked PO's pane above (owner, 2026-12-02). */}

      </>)}

      {tab === 'details' && seeAttachments && pr.attachments.some((a) => a.item_id == null) && (
        <VisSection vis={vis} k="detail_attachments">
        <div data-tour="pr-detail-attachments" style={sectionStyle}>
          <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 14px' }}>Files of the requisition</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {pr.attachments.filter((a) => a.item_id == null).map((a) => (
              <div key={a.id} style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <FileViewDownload file={a}
                  getBlob={() => p2pApi.getAttachmentBlob(pr.id, a.id)}
                  getPreviewUrl={() => p2pApi.previewAttachment(pr.id, a.id)} />
                <span style={{ color: TEXT.muted, fontSize: 11 }}>({a.doc_type})</span>
              </div>
            ))}
          </div>
        </div>
        </VisSection>
      )}

      {tab === 'history' && seeHistory && history.length > 0 && (
        <VisSection vis={vis} k="detail_history">
        {/* History as the requisition's flow (owner, 2026-12-02): one step per stage with its date and one line;
            every entry of a step opens on click. */}
        <div data-tour="pr-detail-history" style={sectionStyle}>
          <h2 style={{ fontSize: 15, fontWeight: 700, color: TEXT.heading, margin: '0 0 14px' }}>History</h2>
          <ol style={{ listStyle: 'none', margin: 0, padding: 0 }}>
            {historyFlow(history, pr.p2p_number).map((st, i, all) => {
              const done = st.rows.length > 0
              const open = historyOpen.includes(st.key)
              // The step's one line = its latest real event; "... email sent to ..." notices only show in the full list.
              const isNotice = (t: string) => /\bemail\b.*\bsent to\b/i.test(t)
              const last = [...st.rows].reverse().find((r) => !isNotice(r.text)) || st.rows[st.rows.length - 1]
              return (
                <li key={st.key} style={{ display: 'flex', gap: 12 }}>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', flex: 'none', width: 22 }}>
                    <span aria-hidden="true" style={{ width: 22, height: 22, borderRadius: 11, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, fontWeight: 700,
                      background: done ? (st.problem ? '#fee2e2' : '#dcfce7') : '#f1f5f9', color: done ? (st.problem ? '#b91c1c' : '#166534') : '#94a3b8' }}>{done ? (st.problem ? '!' : '✓') : i + 1}</span>
                    {i < all.length - 1 && <span aria-hidden="true" style={{ flex: 1, width: 2, minHeight: 18, background: done ? '#bbf7d0' : BORDER.normal }} />}
                  </div>
                  <div style={{ flex: 1, minWidth: 0, paddingBottom: 16 }}>
                    <div style={{ display: 'flex', alignItems: 'baseline', gap: 10, flexWrap: 'wrap' }}>
                      <span style={{ fontSize: 14, fontWeight: 700, color: done ? TEXT.heading : TEXT.muted }}>{st.title}</span>
                      {done && <span style={{ fontSize: 12, color: TEXT.muted }}>{st.when}</span>}
                    </div>
                    {done ? (
                      <>
                        <p style={{ fontSize: 13, color: TEXT.body, margin: '2px 0 0' }}>{last.actor && <b style={{ fontWeight: 600 }}>{last.actor} </b>}{last.text.length > 160 ? `${last.text.slice(0, 157)}…` : last.text}</p>
                        {st.rows.length > 1 || last.detail || last.h.document_name || last !== st.rows[st.rows.length - 1] ? (
                          <button type="button" aria-expanded={open} onClick={() => setHistoryOpen((o) => (o.includes(st.key) ? o.filter((k) => k !== st.key) : [...o, st.key]))}
                            style={{ background: 'none', border: 'none', padding: 0, marginTop: 4, color: '#2563eb', fontSize: 12.5, fontWeight: 600, cursor: 'pointer' }}>
                            {open ? 'Hide details' : `Show all ${st.rows.length} entr${st.rows.length === 1 ? 'y' : 'ies'}`}
                          </button>
                        ) : null}
                        {open && (
                          <ol style={{ listStyle: 'none', margin: '8px 0 0', padding: 0, display: 'flex', flexDirection: 'column', gap: 6 }}>
                            {st.rows.map(({ h, actor, text, detail, date, time }) => (
                              <li key={h.id} style={{ display: 'flex', gap: 10, fontSize: 12.5, color: TEXT.body, borderLeft: `2px solid ${h.document_name ? '#2563eb' : BORDER.normal}`, paddingLeft: 10 }}>
                                <span style={{ flex: 'none', width: 130, whiteSpace: 'nowrap', color: TEXT.muted, fontVariantNumeric: 'tabular-nums' }}>{date} {time}</span>
                                <span style={{ minWidth: 0 }}>
                                  {actor && <strong style={{ color: TEXT.heading, fontWeight: 600 }}>{actor} </strong>}{text}
                                  {detail && (
                                    <details style={{ marginTop: 4, fontSize: 12, color: TEXT.muted }}>
                                      <summary style={{ cursor: 'pointer' }}>Details</summary>
                                      <span style={{ display: 'block', marginTop: 4, wordBreak: 'break-word' }}>{detail}</span>
                                    </details>
                                  )}
                                  {h.document_name && seePoDocument && (
                                    <>{' '}<FileViewDownload file={{ id: h.id, filename: h.document_name }} label="PO PDF" getBlob={() => p2pApi.getAuditDocumentBlob(pr.id, h.id)} /></>
                                  )}
                                </span>
                              </li>
                            ))}
                          </ol>
                        )}
                      </>
                    ) : <p style={{ fontSize: 12.5, color: TEXT.muted, margin: '2px 0 0' }}>Not reached yet</p>}
                  </div>
                </li>
              )
            })}
          </ol>
        </div>
        </VisSection>
      )}

      <DiscardPoDraftDialog target={discardPoTarget} onClose={() => setDiscardPoTarget(null)}
        onDone={(poNumber) => { setDiscardPoTarget(null); setPoNotice(`Draft PO ${poNumber} discarded. Its quantity is open to order again and its Tally number can be used again.`); load() }} />
      {uploadRfq && (
        <UploadPODialog rfq={uploadRfq} pr={pr as unknown as P2PRequest} onClose={() => setUploadRfq(null)}
          onUploaded={() => { setUploadRfq(null); load() }} />
      )}

      {promptAction && m && (
      <FormSheet width={580} icon={m.icon} iconColor={m.color} title={m.title} subtitle={pr.category_code === 'ITM' ? pr.p2p_number : `${pr.p2p_number} · ${pr.category_label || pr.category_code}`} onClose={closePrompt} busy={busy}
        footer={<>
          <button type="button" onClick={closePrompt} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Close</button>
          <button type="button" onClick={submitPrompt} disabled={busy} style={sheetBtn('primary', m.color, busy)}><SheetIcon name={m.icon} size={16} />{busy ? m.busy : m.submit}</button>
        </>}>
        <div style={{ padding: '20px 24px' }}>
          {sheetError && <div style={sheetErr}>{sheetError}</div>}
          <label style={sheetLabel}>{m.label} {m.required ? <Req /> : <Optional />}</label>
          <textarea style={{ ...sheetInput, minHeight: 80, resize: 'vertical' }} value={promptText} onChange={(e) => setPromptText(e.target.value)} placeholder={m.placeholder} autoFocus />
          {m.hint && <p style={sheetHint}>{m.hint}</p>}
        </div>
      </FormSheet>
      )}
      {linkingLineId != null && canLinkPoLines && (
        <FormSheet width={580} icon="link" title="Link to Item Master" subtitle={poLines.find((x) => x.id === linkingLineId)?.item_name || 'PO line'}
          onClose={() => { if (!busy) setLinkingLineId(null) }} busy={busy}
          footer={<>
            <button type="button" onClick={() => setLinkingLineId(null)} disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)}>Cancel</button>
            <button type="button" onClick={() => saveLink(linkingLineId)} disabled={busy || !linkChoice} style={sheetBtn('primary', SHEET.BLUE, busy || !linkChoice)}><SheetIcon name="link" size={16} />{busy ? 'Linking…' : 'Link'}</button>
          </>}>
          <div style={{ padding: '20px 24px' }}>
            {sheetError && <div style={sheetErr}>{sheetError}</div>}
            <label style={sheetLabel}>Item Master item <Req /></label>
            <SearchableSelect value={linkChoice} onChange={setLinkChoice} placeholder="Search item code, name or part no…"
              options={linkItems.map((i) => ({ value: String(i.id), label: `${i.item_code} — ${i.item_name}`, description: itemOptionDetail(i) }))} />
            <p style={sheetHint}>The line then carries the Item Master id — the GRN receives it into that item&apos;s stock.</p>
            {can('store', 'items', 'create') && (
              <div style={{ marginTop: 12, display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <span style={{ fontSize: 12.5, color: SHEET.MUTED }}>Not in the Item Master yet?</span>
                <button type="button" data-tour="pr-detail-link-new-item" disabled={busy} onClick={() => setQuickAddFor(linkingLineId)} style={sheetBtn('secondary', SHEET.BLUE, busy)}>
                  <SheetIcon name="plus" size={14} />Create new item
                </button>
              </div>
            )}
          </div>
        </FormSheet>
      )}
      {quickAddFor != null && (() => {
        const line = poLines.find((x) => x.id === quickAddFor)
        const name = line?.item_name || ''
        const at = name.indexOf(' — ')
        const linkTo = (itemId: number) => {
          setQuickAddFor(null)
          if (!po) return
          runInSheet(() => purchaseOrdersApi.linkItem(po.id, quickAddFor, itemId), 'Could not link the line to the new item.', () => setLinkingLineId(null))
        }
        return (
          <QuickAddItemDialog
            initialName={at < 0 ? name : name.slice(0, at)}
            initialSpec={at >= 0 ? name.slice(at + 3) : undefined}
            initialUom={line?.unit || undefined}
            subtitle={`Item code for "${name}" — the PO line is linked to it at once; the rest of its details are completed later in the Item Master`}
            allowedTypes={() => true}
            vendorId={po?.vendor_id || undefined}
            onClose={() => setQuickAddFor(null)}
            onCreated={(item) => { setLinkItems((all) => [...all.filter((x) => x.id !== item.id), item]); linkTo(item.id) }}
            onPickExisting={(id) => linkTo(id)}
          />
        )
      })()}
      <ConfirmDialog
        open={confirmDiscard}
        title="Discard this draft?"
        message={`Draft ${pr.p2p_number} and everything in it will be deleted. This can't be undone.`}
        confirmLabel="Discard Draft"
        onConfirm={discardDraft}
        onCancel={() => setConfirmDiscard(false)}
      />
      <ConfirmDialog
        open={confirmClose}
        title="Close this Requisition?"
        message="Every ordered item has been received. Closing marks the requisition complete — it can't be reopened."
        confirmLabel="Close Requisition"
        danger={false}
        onConfirm={() => { setConfirmClose(false); runAction(() => p2pApi.close(prId)) }}
        onCancel={() => setConfirmClose(false)}
      />
      <ConfirmDialog
        open={confirmProcurementItemId != null}
        title="Send Item to Procurement?"
        message="This confirms the item is not available in store stock and will be purchased through the normal RFQ/PO flow. This cannot be undone."
        confirmLabel="Send to Procurement"
        danger={false}
        onConfirm={() => confirmProcurementItemId != null && sendToProcurement(confirmProcurementItemId)}
        onCancel={() => setConfirmProcurementItemId(null)}
      />
    </div>
  )
}

/** Header button to the requisition's RFQs: one RFQ opens directly, several open a short list of their numbers. */
function RfqMenuButton({ rfqs, onOpen }: { rfqs: RFQ[]; onOpen: (r: RFQ) => void }) {
  const [open, setOpen] = useState(false)
  const anchor = useRef<HTMLButtonElement>(null)
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => {
      const t = e.target as Node
      if (!anchor.current?.contains(t) && !box.current?.contains(t)) setOpen(false)
    }
    document.addEventListener('mousedown', onDown)
    return () => document.removeEventListener('mousedown', onDown)
  }, [open])
  if (!rfqs.length) return null
  if (rfqs.length === 1) {
    return <button data-tour="pr-detail-open-rfq" type="button" onClick={() => onOpen(rfqs[0])} style={secondaryBtnStyle} title={`Open ${rfqs[0].rfq_number}`}>RFQ</button>
  }
  return (
    <>
      <button ref={anchor} data-tour="pr-detail-open-rfq" type="button" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen((o) => !o)} style={secondaryBtnStyle}>RFQ ({rfqs.length}) ▾</button>
      <AnchoredPopover anchorRef={anchor} open={open} align="right" minWidth={220} boxRef={box}>
        <div role="menu" style={{ padding: 4 }}>
          {rfqs.map((r) => (
            <button key={r.id} type="button" role="menuitem" onClick={() => { setOpen(false); onOpen(r) }}
              style={{ display: 'block', width: '100%', textAlign: 'left', padding: '8px 12px', border: 'none', background: 'transparent', borderRadius: 8, cursor: 'pointer', fontSize: 13, color: TEXT.heading }}>
              <b>{r.rfq_number}</b>{r.buyer_name ? <span style={{ color: TEXT.muted }}> · {r.buyer_name}</span> : null}
            </button>
          ))}
        </div>
      </AnchoredPopover>
    </>
  )
}
