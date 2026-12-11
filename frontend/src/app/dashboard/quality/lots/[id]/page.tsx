'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { recordPath, useRecordId } from '@/lib/recordRef'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'
import { useAssigneeFilter } from '@/hooks/useAssigneeFilter'
import { VisSection, VisTd, VisTh } from '@/lib/visibilityComponents'
import { useQualityScreen } from '@/components/quality/useQualityScreen'
import { sampleLot } from '@/lib/qualityPreviewSamples'
import { qualityApi } from '@/lib/api'
import { qualityGaugeApi } from '@/lib/productionEngineeringApi'
import type { QualityGauge } from '@/types'
import { QualityDefectCode, QualityInspectionLot, QualityLotResult } from '@/types'
import { TEXT } from '@/lib/theme'
import QualityNav from '@/components/quality/QualityNav'
import PromptDialog from '@/components/erp/PromptDialog'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import { qualityRecordActionsApi } from '@/lib/qualityRecordActionsApi'
import MessageDialog from '@/components/erp/MessageDialog'
import { qualityPrintApi } from '@/lib/qualityPrintApi'
import { downloadBlob } from '@/lib/reports/download'
import { Field, Section, InfoRow, DetailCard, DetailSummary, DetailGroup, DetailRow, inputStyle, primaryBtnStyle, secondaryBtnStyle, dangerBtnStyle, RowCount } from '@/components/shared/ui'
import {
  Pill, RecordLink, PageHeader, ErrorBanner, ActionSheet, SheetBlock, fmtQty, fmtDate, INSPECTION_TYPE_LABELS, LOT_STATUS_LABELS, LOT_STATUS_HEX,
  DECISION_LABELS, SEVERITY_HEX, NCR_STATUS_LABELS, NCR_STATUS_HEX,
} from '@/components/quality/QualityBits'
import { extractErrorMessages } from '@/lib/validation'
import LotPhotos from '@/components/quality/LotPhotos'
import QualityRecordDoc from '@/components/quality/QualityRecordDoc'
import { useCan } from '@/lib/permissions'
import { OrderProjectChip } from '@/components/sales/ProjectUnitPicker'
import { SheetIcon, sheetInput, sheetLabel, sheetHint, sheetBtn, Req, Optional, SHEET } from '@/components/shared/FormSheet'
import Select from '@/components/shared/Select'

interface Draft { values: string; defects: string; defect_code_id: string; gauge_id: string; gauge_reference: string; remarks: string }

const cell: React.CSSProperties = { padding: '8px 10px', fontSize: 12.5, color: SHEET.BODY, borderTop: `1px solid ${SHEET.LINE}`, verticalAlign: 'top' }
// Grid inputs use the form kit's input, a little tighter for the table.
const gridInput: React.CSSProperties = { ...sheetInput, padding: '8px 10px', fontSize: 13 }
const FAI_STATUS_HEX: Record<string, string> = { open: '#F59E0B', approved: '#16A34A', rejected: '#DC2626', cancelled: '#a8a29e' }
const SOURCE_LABELS: Record<string, string> = {
  grn: 'GRN', work_order: 'Work order output', ncr: 'NCR re-inspection', manual: 'Manual',
  work_order_operation: 'Production gate', material_return: 'Job work receipt',
  pre_po_receipt: 'Before PO receipt',
}

// Where the document a lot came from opens (store pages); sources without a page of their own stay plain text.
const SOURCE_PAGES: Record<string, { base: string; tab: string }> = {
  grn: { base: '/dashboard/store/grn', tab: 'grn' }, material_return: { base: '/dashboard/store/returns', tab: 'returns' },
}

const head: React.CSSProperties = { ...cell, fontSize: 11, fontWeight: 600, textTransform: 'uppercase', color: SHEET.MUTED, borderTop: 'none', whiteSpace: 'nowrap' }
// Results grid: [label, column key a role may hide] (characteristic, values, defects, defect code and result always show).
const RESULT_COLS: [string, string | null][] = [['Characteristic', null], ['Class', 'classification'], ['Spec', 'spec'], ['Sample n / Ac / Re', 'sample'],
  ['Measured values', null], ['Defective', null], ['Defect code', null], ['Gauge', 'gauge'], ['Remarks', 'remarks'], ['Result', null]]

function limits(r: QualityLotResult) {
  if (r.char_type !== 'variable') return 'Pass / fail'
  const lo = r.min_value ?? '–'
  const hi = r.max_value ?? '–'
  return `${r.nominal != null ? `${r.nominal} ` : ''}(${lo} … ${hi})${r.unit ? ` ${r.unit}` : ''}`
}

export default function LotDetailPage() {
  // What the user's roles let them see here. In the Role editor's preview the page shows a sample lot,
  // resolves no link, loads nothing and offers no action.
  const { vis, isAuthorized, isLoading } = useQualityScreen('quality:inspection_lots')
  const preview = vis.preview
  const router = useRouter()
  const routeRef = useParams().id as string
  const { id: recordId, error: linkError } = useRecordId(preview ? null : routeRef)
  const lotId = recordId ?? 0

  const [lot, setLot] = useState<QualityInspectionLot | null>(preview ? sampleLot : null)
  const [codes, setCodes] = useState<QualityDefectCode[]>([])
  const [users, setUsers] = useState<{ id: number; name: string }[]>([])
  // Role assign-to rule (core/features/quality.py) — the server enforces it on save too.
  const allowInspector = useAssigneeFilter('quality:inspection_lots.assign')
  const [drafts, setDrafts] = useState<Record<number, Draft>>({})
  const [error, setError] = useState<string | string[]>('')
  const [busy, setBusy] = useState(false)
  const [cert, setCert] = useState('')
  const [decision, setDecision] = useState({ decision: 'accept', accepted_qty: '', rejected_qty: '', deviation_reference: '', remarks: '' })
  // Which action popup is open (usage decision / test certificate).
  const [sheet, setSheet] = useState<'' | 'decision' | 'cert'>('')
  const { can, canFeature, user } = useCan()
  // Mirrors the backend (routes/inspection_lots.py, services/lots.py — the matrix tick decides, 2026-11-14):
  // working a lot needs Inspection Lots › Edit, or My Inspections › Edit for a lot assigned to you or not yet
  // assigned; the usage decision — accept-with-deviation included — needs Inspection Lots › Usage decision › Approve;
  // assigning the inspector needs Inspection Lots › Assign inspector › Edit.
  // The preview offers no action at all (nothing can be saved there).
  const canEdit = !preview && can('quality', 'inspection_lots', 'edit')
  // Inspection Lots features (core/features/quality.py) on top of the tab actions.
  const canDecide = !preview && canFeature('quality', 'inspection_lots', 'usage_decision', 'approve')
  const canRecordByTab = !preview && canFeature('quality', 'inspection_lots', 'results', 'edit')
  const canSubmitByTab = !preview && canFeature('quality', 'inspection_lots', 'results', 'submit')
  const canAssign = !preview && canFeature('quality', 'inspection_lots', 'assign', 'edit')
  const myInspectionsEdit = !preview && can('quality', 'my_inspections', 'edit')
  // A lot opens for every Quality user in scope; the photos switch binds roles holding the tab.
  const seePhotos = !can('quality', 'inspection_lots', 'view') || canFeature('quality', 'inspection_lots', 'photos', 'view')
  // Print Inspection Report (Excel): Quality › Inspection Lots › Print.
  const canPrint = !preview && can('quality', 'inspection_lots', 'print')
  const [printing, setPrinting] = useState(false)
  const [cancelOpen, setCancelOpen] = useState(false)
  const [gauges, setGauges] = useState<QualityGauge[]>([])
  // Drafts as last loaded — "Discard unsaved" goes back to them.
  const [savedDrafts, setSavedDrafts] = useState<Record<number, Draft>>({})
  // One confirm for one-click changes (sampling state, inspector, clear a row).
  const [confirm, setConfirm] = useState<{ title: string; message: string; label: string; danger?: boolean; go: () => void } | null>(null)
  const [details, setDetails] = useState<{ quantity: string; batch_number: string; vendor_name: string; remarks: string } | null>(null)
  const [recallOpen, setRecallOpen] = useState(false)
  const [reopenOpen, setReopenOpen] = useState(false)
  const [adminCancelOpen, setAdminCancelOpen] = useState(false)
  const isAdmin = !preview && user?.role === 'admin'
  const canEditDetails = !preview && canFeature('quality', 'inspection_lots', 'lot_details', 'edit')
  const canRecall = !preview && (isAdmin || canFeature('quality', 'inspection_lots', 'recall_results', 'approve'))

  const apply = (l: QualityInspectionLot) => {
    setLot(l)
    setCert(l.test_certificate_reference || '')
    const d: Record<number, Draft> = {}
    for (const r of l.results) {
      d[r.id] = {
        values: (r.measured_values || []).join(', '), defects: r.defects_found != null ? String(r.defects_found) : (r.char_type === 'attribute' ? '' : ''),
        defect_code_id: r.defect_code_id ? String(r.defect_code_id) : '', gauge_reference: r.gauge_reference || '', remarks: r.remarks || '',
        gauge_id: (r as { gauge_id?: number | null }).gauge_id ? String((r as { gauge_id?: number | null }).gauge_id) : '',
      }
    }
    setDrafts(d)
    setSavedDrafts(d)
  }

  useEffect(() => {
    if (!isAuthorized || !lotId || preview) return
    qualityApi.getLot(lotId).then(apply).catch((e) => setError(extractErrorMessages(e, 'Failed to load this inspection lot.')))
    qualityApi.listMaster('defect-codes').then(setCodes).catch(() => setCodes([]))
    // Only in-calibration instruments can be used (QM-IM); the backend re-checks.
    qualityGaugeApi.list({ usable_only: true }).then(setGauges).catch(() => setGauges([]))
    qualityApi.listQualityRoles().then((r) => setUsers(r.users || [])).catch(() => setUsers([]))
  }, [isAuthorized, lotId, preview])

  const openSheet = (s: typeof sheet) => { setError(''); setSheet(s) }
  const closeSheet = () => { if (!busy) { setSheet(''); setError('') } }
  const run = async (fn: () => Promise<QualityInspectionLot>, fallback: string) => {
    setError('')
    setBusy(true)
    try {
      apply(await fn())
      return true
    } catch (err) {
      setError(extractErrorMessages(err, fallback))
      return false
    } finally {
      setBusy(false)
    }
  }

  if (isLoading || !isAuthorized) return null
  if (linkError && !preview) return (<div><QualityNav /><InvalidRecordLink message={linkError} listHref="/dashboard/quality/lots" listLabel="Back to Incoming Inspection" /></div>)
  if (!lot) {
    return (
      <div>
        <QualityNav />
        <PageHeader title="Inspection Lot"><button type="button" onClick={() => router.push('/dashboard/quality/lots')} style={secondaryBtnStyle}>← Back</button></PageHeader>
        <ErrorBanner error={error} />
        {!error && <p style={{ fontSize: 13, color: TEXT.muted }}>Loading…</p>}
      </div>
    )
  }

  const lotOpen = lot.status === 'created' || lot.status === 'in_inspection'
  // My Inspections › Edit works a lot assigned to you, or one nobody is assigned to yet (pickup).
  const myLot = myInspectionsEdit && (lot.assigned_to_id === user?.id || (!lot.assigned_to_id && ['created', 'in_inspection', 'results_recorded'].includes(lot.status)))
  const canWork = canEdit || myLot
  const canRecord = canRecordByTab || myLot
  const canSubmitResults = canSubmitByTab || myLot
  const editable = lotOpen && canWork
  // The results grid follows Inspection Lots › Inspection results › Edit (or My Inspections › Edit on your lot).
  const resultsEditable = editable && canRecord
  const setDraft = (id: number, patch: Partial<Draft>) => setDrafts((d) => ({ ...d, [id]: { ...d[id], ...patch } }))
  const draftsDirty = JSON.stringify(drafts) !== JSON.stringify(savedDrafts)
  // Lot details: manual lots only (GRN / work order / job work lots take them from their source document).
  const detailsEditable = lotOpen && lot.source_type === 'manual' && (canEditDetails || myLot)
  const saveDetails = async () => {
    if (!details) return
    const payload: Record<string, unknown> = {}
    const qty = Number(details.quantity)
    if (details.quantity.trim() === '' || Number.isNaN(qty) || qty <= 0) { setError('Quantity must be a number above zero.'); return }
    if (qty !== lot.quantity) payload.quantity = qty
    if ((details.batch_number.trim() || null) !== (lot.batch_number || null)) payload.batch_number = details.batch_number
    if ((details.vendor_name.trim() || null) !== (lot.vendor_name || null)) payload.vendor_name = details.vendor_name
    if ((details.remarks.trim() || null) !== (lot.remarks || null)) payload.remarks = details.remarks
    if (!Object.keys(payload).length) { setDetails(null); return }
    if (await run(() => qualityRecordActionsApi.updateLotDetails(lot.id, payload), 'The lot details could not be saved.')) setDetails(null)
  }
  const userName = (id: string) => users.find((u) => String(u.id) === id)?.name || 'this user'
  // Admin may cancel a production gate lot (no stock behind it; the gate is released) — with a reason, audited.
  // Other sources (GRN / Before-PO line, work order output, job work, NCR) wait for the lot's decision, so they are never cancelled.
  const adminCancellable = isAdmin && lotOpen && lot.source_type === 'work_order_operation' && !lot.stock_in_quality

  const saveResults = () => {
    const entries = lot.results.map((r) => {
      const d = drafts[r.id]
      const values = d.values.split(/[\s,;]+/).filter(Boolean).map(Number)
      return {
        result_id: r.id,
        measured_values: r.char_type === 'variable' ? values : null,
        defects_found: d.defects === '' ? (r.char_type === 'attribute' ? null : null) : Number(d.defects),
        defect_code_id: d.defect_code_id ? Number(d.defect_code_id) : null,
        gauge_id: d.gauge_id ? Number(d.gauge_id) : null,
        gauge_reference: d.gauge_reference, remarks: d.remarks,
      }
    }).filter((e) => (e.measured_values && e.measured_values.length) || e.defects_found !== null)
    if (!entries.length) {
      setError('Enter at least one measured value or defect count before saving.')
      return
    }
    if (entries.some((e) => e.measured_values?.some((v) => Number.isNaN(v)))) {
      setError('Measured values must be numbers, separated by commas or spaces.')
      return
    }
    run(() => qualityApi.recordLotResults(lot.id, entries), 'Failed to save results.')
  }

  const printReport = async () => {
    setError('')
    setPrinting(true)
    try {
      downloadBlob(await qualityPrintApi.lotReportXlsx(lot.id), `Inspection-Report-${lot.lot_number}.xlsx`)
    } catch (err) {
      setError(extractErrorMessages(err, 'The inspection report could not be prepared.'))
    } finally {
      setPrinting(false)
    }
  }

  const decide = async () => {
    const payload: Record<string, unknown> = { decision: decision.decision, remarks: decision.remarks || null }
    if (decision.decision === 'partial') {
      payload.accepted_qty = Number(decision.accepted_qty)
      payload.rejected_qty = Number(decision.rejected_qty)
    }
    if (decision.decision === 'accept_with_deviation') payload.deviation_reference = decision.deviation_reference
    if (await run(() => qualityApi.decideLot(lot.id, payload), 'Failed to record the decision.')) setSheet('')
  }

  const decisionSummary = () => {
    const q = lot.quantity
    const u = lot.uom || ''
    switch (decision.decision) {
      case 'accept': return `${q} ${u} will move from Quality to Free stock.`
      case 'accept_with_deviation': return `${q} ${u} will move to Free stock under deviation ${decision.deviation_reference || '—'}; an NCR records the deviation.`
      case 'reject': return `${q} ${u} will move to Blocked stock and an NCR will be raised.`
      default: return `${decision.accepted_qty || 0} ${u} to Free stock, ${decision.rejected_qty || 0} ${u} to Blocked stock with an NCR.`
    }
  }

  const previewNote = (text: string) => <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>{text}</p>

  return (
    <div>
      {!preview && <QualityNav />}
      <PromptDialog open={cancelOpen} title="Cancel this lot?" message="Only a manual lot without stock can be cancelled. Give the reason." requireValue
        confirmLabel="Cancel lot" danger onCancel={() => setCancelOpen(false)}
        onConfirm={(reason) => { setCancelOpen(false); run(() => qualityApi.cancelLot(lot.id, reason), 'Failed to cancel the lot.') }} />

      <ConfirmDialog open={!!confirm} title={confirm?.title || ''} message={confirm?.message || ''} confirmLabel={confirm?.label || 'Confirm'}
        danger={confirm?.danger ?? true} onCancel={() => setConfirm(null)} onConfirm={() => { const c = confirm; setConfirm(null); c?.go() }} />
      <PromptDialog open={recallOpen} title="Send the results back?" requireValue danger={false} confirmLabel="Send back" placeholder="Why the results go back…"
        message={`Lot ${lot.lot_number} goes back to In inspection so the inspector can correct the results and submit again. The inspector sees your reason.`}
        onCancel={() => setRecallOpen(false)}
        onConfirm={(reason) => { setRecallOpen(false); run(() => qualityRecordActionsApi.recallResults(lot.id, reason), 'The results could not be sent back.') }} />
      <PromptDialog open={reopenOpen} title="Reopen this decision (admin)?" requireValue confirmLabel="Reopen decision" placeholder="Reason for admin override (at least 10 characters)…"
        message={`A decision is final for normal users (they raise a re-inspection lot or an NCR). As admin you can reverse it: the accepted / rejected stock moves back to Quality stock and the lot waits for a new decision. Refused when the decision already reached a GRN, work order, NCR, vendor history or a document. Reason for admin override — it is recorded in the audit log.`}
        onCancel={() => setReopenOpen(false)}
        onConfirm={(reason) => { setReopenOpen(false); run(() => qualityRecordActionsApi.adminReopenLot(lot.id, reason), 'The decision could not be reopened.') }} />
      <PromptDialog open={adminCancelOpen} title="Cancel this lot (admin)?" requireValue confirmLabel="Cancel lot" placeholder="Reason for admin override (at least 10 characters)…"
        message={`Normally only manual lots are cancelled. Lot ${lot.lot_number} is the quality gate of ${lot.source_reference || 'a work order operation'} and holds no stock, so an admin may cancel it — the gate is released and Production can request a fresh inspection. Reason for admin override — it is recorded in the audit log.`}
        onCancel={() => setAdminCancelOpen(false)}
        onConfirm={(reason) => { setAdminCancelOpen(false); run(() => qualityRecordActionsApi.cancelLot(lot.id, reason, reason), 'The lot could not be cancelled.') }} />

      <PageHeader title={lot.lot_number} subtitle={`Quality · ${INSPECTION_TYPE_LABELS[lot.inspection_type] || lot.inspection_type} lot`}>
        {canPrint && <button type="button" disabled={printing} onClick={printReport} style={secondaryBtnStyle}>{printing ? 'Preparing…' : 'Print F/STR/01 (Excel)'}</button>}
        {!preview && <button type="button" onClick={() => router.push('/dashboard/quality/lots')} style={secondaryBtnStyle}>← Back</button>}
      </PageHeader>
      {/* Server refusals (no permission, same person decides, stock rules…) come back with the real reason and the fix. */}
      <MessageDialog open={!sheet && !cancelOpen && !details && !!error} variant="error" title="This could not be done"
        message={error || ''} onClose={() => setError('')} />

      <DetailCard>
        <VisSection vis={vis} k="detail_summary">
        <DetailSummary
          title={`${lot.item_code ? `${lot.item_code} — ` : ''}${lot.item_name}`}
          text={`${fmtQty(lot.quantity, lot.uom)} to inspect — ${INSPECTION_TYPE_LABELS[lot.inspection_type] || lot.inspection_type} inspection from ${SOURCE_LABELS[lot.source_type] || lot.source_type}${lot.source_reference ? ` ${lot.source_reference}` : ''}.`}
          meta={<>
            <Pill text={LOT_STATUS_LABELS[lot.status] || lot.status} hex={LOT_STATUS_HEX[lot.status]} />
            {lot.op_number && (
              <OrderProjectChip opNumber={lot.op_number} elementNo={lot.element_no} label={lot.element_label}
                onClick={!preview && can('projects', 'all_projects', 'view') ? () => router.push(recordPath('/dashboard/projects', lot, 'order_project_id')) : undefined} />
            )}
            <span>·</span><span>Lot date {fmtDate(lot.lot_date)} ({lot.age_days} days old)</span>
          </>}
        />
        </VisSection>
        <VisSection vis={vis} k="detail_material">
        <DetailGroup title="Material">
          <DetailRow label="Item">
            <RecordLink base="/dashboard/store" row={lot} idKey="item_id" allowed={!preview && can('store', 'items', 'view')} title="Open the item">{`${lot.item_code ? `${lot.item_code} — ` : ''}${lot.item_name}`}</RecordLink>
          </DetailRow>
          <DetailRow label="Source">
            {lot.source_reference ? (SOURCE_PAGES[lot.source_type] ? (
              <RecordLink base={SOURCE_PAGES[lot.source_type].base} row={lot} idKey="source_id" allowed={!preview && can('store', SOURCE_PAGES[lot.source_type].tab, 'view')} title="Open the source document">{lot.source_reference}</RecordLink>
            ) : lot.source_reference) : null}
          </DetailRow>
          <DetailRow label="Vendor">{lot.vendor_name}</DetailRow>
          <DetailRow label="Batch / serial">{lot.batch_number}</DetailRow>
          <DetailRow label="Stock">{lot.stock_in_quality ? `Held in Quality stock at ${lot.location_name || 'store'}` : 'No stock behind this lot'}</DetailRow>
        </DetailGroup>
        </VisSection>
        <VisSection vis={vis} k="detail_inspection">
        <DetailGroup title="Inspection">
          <DetailRow label="Inspection checklist">{lot.plan_number ? `${lot.plan_number} rev ${lot.plan_revision}` : 'No checklist attached yet'}</DetailRow>
          <DetailRow label="Sample size (max)">{lot.sample_size != null ? String(lot.sample_size) : null}</DetailRow>
          {lot.first_article && (
            <DetailRow label="First article">
              <span style={{ display: 'inline-flex', gap: 6, alignItems: 'center', flexWrap: 'wrap', fontSize: 13.5 }}>
                <strong>{lot.first_article.fai_number}</strong>
                <Pill text={lot.first_article.status.charAt(0).toUpperCase() + lot.first_article.status.slice(1)} hex={FAI_STATUS_HEX[lot.first_article.status]} />
                <span style={{ color: TEXT.muted, fontSize: 12 }}>full drawing check; approve the FAI after the decision</span>
              </span>
            </DetailRow>
          )}
          {lot.gate && (
            <DetailRow label="Production gate">
              <span style={{ display: 'inline-flex', gap: 6, alignItems: 'center', flexWrap: 'wrap', fontSize: 13.5 }}>
                <strong>{lot.gate.wo_number}</strong>
                <span style={{ color: TEXT.muted, fontSize: 12 }}>op {lot.gate.operation} — the next operation is held until this lot is decided</span>
              </span>
            </DetailRow>
          )}
        </DetailGroup>
        </VisSection>
        <VisSection vis={vis} k="detail_controls">
        <div style={{ paddingTop: 14, display: 'flex', flexDirection: 'column', gap: 14 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'flex-end' }}>
          <div style={{ flex: '0 1 200px', minWidth: 170 }}>
            <Field label="Sampling state">
              <Select style={inputStyle} value={lot.sampling_severity} disabled={lot.status !== 'created' || busy || !canWork}
                onChange={(e) => {
                  const v = e.target.value
                  setConfirm({ title: 'Change the sampling state?', label: 'Change sampling', danger: false,
                    message: `Sampling of lot ${lot.lot_number} becomes ${v}. The sample size of every characteristic is worked out again.`,
                    go: () => run(() => qualityApi.setLotSampling(lot.id, v), 'The sampling state could not be changed.') })
                }}>
                <option value="normal">Normal</option><option value="tightened">Tightened</option><option value="reduced">Reduced</option>
              </Select>
            </Field>
          </div>
          <div style={{ flex: '0 1 240px', minWidth: 200 }}>
            <Field label="Inspector">
              <Select style={inputStyle} value={lot.assigned_to_id ? String(lot.assigned_to_id) : ''} disabled={!lotOpen || !canAssign || busy}
                title={!canAssign && !preview ? 'Assigning the inspector needs Quality › Inspection Lots › Assign inspector › Edit — ask an admin.' : undefined}
                onChange={(e) => {
                  const v = e.target.value
                  setConfirm(v ? {
                    title: 'Assign the inspector?', label: 'Assign', danger: false,
                    message: `Lot ${lot.lot_number} goes to ${userName(v)}, who is told about it.`,
                    go: () => run(() => qualityRecordActionsApi.assignLot(lot.id, Number(v)), 'The inspector could not be assigned.'),
                  } : {
                    title: 'Make the lot unassigned?', label: 'Unassign', danger: false,
                    message: `Lot ${lot.lot_number} leaves ${lot.assigned_to_name || 'its inspector'} and goes back to "Unassigned" — any inspector can pick it up from My Inspections.`,
                    go: () => run(() => qualityRecordActionsApi.assignLot(lot.id, null), 'The inspector could not be removed.'),
                  })
                }}>
                <option value="">Unassigned</option>
                {users.filter((u) => allowInspector(u.id) || u.id === lot.assigned_to_id).map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
              </Select>
            </Field>
          </div>
          {lot.test_certificate_required && (
            <div style={{ flex: '1 1 320px', maxWidth: 460 }}>
              <InfoRow label={`Test certificate / MTC — ${lot.test_certificate_received ? 'received' : 'REQUIRED, not received'}`} value={lot.test_certificate_reference || '—'} />
              {canWork && ['created', 'in_inspection', 'results_recorded'].includes(lot.status) && (
                <button type="button" disabled={busy} style={{ ...secondaryBtnStyle, marginTop: 6 }} onClick={() => { setCert(lot.test_certificate_reference || ''); openSheet('cert') }}>
                  {lot.test_certificate_received ? 'Change certificate' : 'Record certificate'}
                </button>
              )}
            </div>
          )}
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          {canWork && lot.status === 'created' && !lot.plan_id && (
            <button type="button" disabled={busy} style={secondaryBtnStyle} onClick={() => run(() => qualityApi.lotAction(lot.id, 'refresh-plan'), 'The standard checklist could not be attached to this lot — check the lot type and try again; if it keeps failing, tell a Quality head.')}>Attach checklist</button>
          )}
          {canWork && lot.status === 'created' && (
            <button type="button" disabled={busy} style={primaryBtnStyle} onClick={() => run(() => qualityApi.lotAction(lot.id, 'start'), 'Failed to start the inspection.')}>Start inspection</button>
          )}
          {lotOpen && lot.source_type === 'manual' && (detailsEditable ? (
            <button type="button" disabled={busy} style={secondaryBtnStyle} onClick={() => { setError(''); setDetails({ quantity: String(lot.quantity), batch_number: lot.batch_number || '', vendor_name: lot.vendor_name || '', remarks: lot.remarks || '' }) }}>Edit lot details</button>
          ) : !preview && <span style={{ fontSize: 12, color: TEXT.muted, alignSelf: 'center' }}>Changing the lot details needs Quality › Inspection Lots › Lot details › Edit (or My Inspections › Edit on your own lot) — ask an admin.</span>)}
          {lot.source_type === 'manual' && !lot.stock_in_quality && editable && (
            <button type="button" disabled={busy} style={dangerBtnStyle} onClick={() => setCancelOpen(true)}>Cancel lot</button>
          )}
          {adminCancellable && (
            <button type="button" disabled={busy} style={dangerBtnStyle} onClick={() => setAdminCancelOpen(true)}>Cancel lot (admin)</button>
          )}
          {isAdmin && (lot.status === 'decision_made' || lot.status === 'closed') && (
            <button type="button" disabled={busy} style={dangerBtnStyle} onClick={() => setReopenOpen(true)}>Reopen decision (admin)</button>
          )}
          {canEdit && lot.status === 'decision_made' && (
            <button type="button" disabled={busy} style={primaryBtnStyle} onClick={() => run(() => qualityApi.lotAction(lot.id, 'close'), 'Failed to close the lot.')}>Close lot</button>
          )}
        </div>
        </div>
        </VisSection>
      </DetailCard>

      <VisSection vis={vis} k="detail_results">
      <SheetBlock icon="list" title={`Results (${lot.results.length} characteristics)`}
        extra={resultsEditable && (lot.results.length > 0 || (lot.skip_lot && !!lot.plan_id)) ? <>
          {draftsDirty && <button type="button" disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)} onClick={() => setDrafts(savedDrafts)}><SheetIcon name="x" size={14} />Discard unsaved</button>}
          <button type="button" disabled={busy} style={sheetBtn('secondary', SHEET.INK, busy)} onClick={saveResults}><SheetIcon name="check" size={14} />{busy ? 'Saving…' : 'Save results'}</button>
          {lot.status === 'in_inspection' && canSubmitResults && (
            <button type="button" disabled={busy} style={sheetBtn('primary', SHEET.BLUE, busy)} onClick={() => run(() => qualityApi.lotAction(lot.id, 'submit-results'), 'Failed to submit results.')}><SheetIcon name="send" size={14} />Submit results for decision</button>
          )}
        </> : undefined}>
        {lot.skip_lot && (
          <p style={{ fontSize: 12.5, color: '#0f766e', margin: 0 }}>
            Skip-lot: this vendor has a consistently good record (Quality → Supplier Quality), so only critical characteristics (always 100%) are
            checked on this lot — confirm identity, quantity and the test certificate, then submit for the decision.
          </p>
        )}
        {lot.results.length === 0 && lot.skip_lot && lot.plan_id ? null : lot.results.length === 0 ? (
          <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>
            No inspection checklist is attached to this lot yet. &ldquo;Attach checklist&rdquo; adds the standard F/STR/01 checklist.
          </p>
        ) : (
          <div style={{ overflow: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 1100 }}>
              <thead><tr>
                {RESULT_COLS.map(([h, k], i) => {
                  const label = <>{h}{i === 0 && <RowCount count={lot.results.length} />}</>
                  return k ? <VisTh key={h} vis={vis} table="detail_results" k={k} style={head}>{label}</VisTh> : <th key={h} style={head}>{label}</th>
                })}
              </tr></thead>
              <tbody>
                {lot.results.map((r) => {
                  const d = drafts[r.id] || { values: '', defects: '', defect_code_id: '', gauge_id: '', gauge_reference: '', remarks: '' }
                  return (
                    <tr key={r.id}>
                      <td style={{ ...cell, fontWeight: 600 }}>{r.characteristic_name}<div style={{ fontWeight: 400, color: TEXT.muted, fontSize: 11.5 }}>{r.method || ''}</div></td>
                      <VisTd vis={vis} table="detail_results" k="classification" style={cell}><Pill text={r.classification} hex={SEVERITY_HEX[r.classification]} /></VisTd>
                      <VisTd vis={vis} table="detail_results" k="spec" style={{ ...cell, whiteSpace: 'nowrap' }}>{limits(r)}</VisTd>
                      <VisTd vis={vis} table="detail_results" k="sample" style={{ ...cell, whiteSpace: 'nowrap' }}>{r.sample_size} / {r.accept_number} / {r.reject_number}{r.aql != null ? <div style={{ color: TEXT.muted, fontSize: 11 }}>AQL {r.aql}</div> : null}</VisTd>
                      <td style={cell}>
                        {r.char_type === 'variable' ? (resultsEditable ? (
                          <input style={{ ...gridInput, width: 200 }} value={d.values} placeholder="e.g. 50.01, 49.98" onChange={(e) => setDraft(r.id, { values: e.target.value })} />
                        ) : (r.measured_values || []).join(', ') || '—') : <span style={{ color: TEXT.muted }}>—</span>}
                      </td>
                      <td style={cell}>
                        {resultsEditable ? (
                          <input type="number" min={0} max={r.sample_size} style={{ ...gridInput, width: 80 }} value={d.defects}
                            placeholder={r.char_type === 'variable' ? 'extra' : '0'} title={r.char_type === 'variable' ? 'Additional defective units found in the rest of the sample (go/no-go)' : 'Defective units found in the sample'}
                            onChange={(e) => setDraft(r.id, { defects: e.target.value })} />
                        ) : (r.defects_found ?? '—')}
                      </td>
                      <td style={cell}>
                        {resultsEditable ? (
                          <Select style={{ ...gridInput, width: 170 }} value={d.defect_code_id} onChange={(e) => setDraft(r.id, { defect_code_id: e.target.value })}>
                            <option value="">— (needed if it fails)</option>
                            {codes.map((c) => <option key={c.id} value={c.id}>{c.code} — {c.name}</option>)}
                          </Select>
                        ) : (r.defect_code_label || '—')}
                      </td>
                      <VisTd vis={vis} table="detail_results" k="gauge" style={cell}>
                        {resultsEditable ? (
                          <Select style={{ ...gridInput, width: 150 }} value={d.gauge_id} onChange={(e) => {
                            const g = gauges.find((x) => String(x.id) === e.target.value)
                            setDraft(r.id, { gauge_id: e.target.value, gauge_reference: g ? g.code : '' })
                          }}>
                            <option value="">— No gauge —</option>
                            {gauges.map((g) => <option key={g.id} value={g.id}>{g.code} — {g.name}</option>)}
                          </Select>
                        ) : (r.gauge_reference || '—')}
                      </VisTd>
                      <VisTd vis={vis} table="detail_results" k="remarks" style={cell}>
                        {resultsEditable ? <input style={{ ...gridInput, width: 150 }} value={d.remarks} onChange={(e) => setDraft(r.id, { remarks: e.target.value })} /> : (r.remarks || '—')}
                      </VisTd>
                      <td style={cell}>
                        {r.result ? <Pill text={r.result === 'pass' ? 'Pass' : 'Fail'} hex={r.result === 'pass' ? '#16A34A' : '#DC2626'} /> : <span style={{ color: TEXT.muted }}>Pending</span>}
                        {r.recorded_by_name && <div style={{ fontSize: 11, color: TEXT.muted, marginTop: 4 }}>{r.recorded_by_name}</div>}
                        {resultsEditable && lot.status === 'in_inspection' && r.result && (
                          <button type="button" disabled={busy} onClick={() => setConfirm({
                            title: 'Clear this result?', label: 'Clear row',
                            message: `The recorded result of "${r.characteristic_name}" is removed (values, defects, defect code, gauge and remarks). Record it again before submitting.`,
                            go: () => run(() => qualityRecordActionsApi.clearResult(lot.id, r.id), 'The result could not be cleared.'),
                          })} style={{ background: 'none', border: 'none', padding: 0, marginTop: 4, color: '#DC2626', cursor: 'pointer', fontWeight: 600, fontSize: 11.5 }}>Clear</button>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
        {lot.results_recorded_by_name && <p style={{ ...sheetHint, margin: '10px 0 0' }}>Results submitted by {lot.results_recorded_by_name}.</p>}
        {lot.skip_lot || lot.results.length === 0 ? null : resultsEditable && <p style={{ ...sheetHint, margin: '10px 0 0' }}>Measured values: separate several readings with commas or spaces. “Save results” keeps them; “Submit results for decision” sends the lot to the decision.</p>}
        <div style={{ height: 18 }} />
      </SheetBlock>
      </VisSection>

      {seePhotos && (
        <VisSection vis={vis} k="detail_photos">
        <Section title={`Photos (${(lot.photos || []).length})`} style={{ marginBottom: 20 }}>
          {preview ? previewNote('Photo evidence of the lot (add / remove follows the Photos feature).') : <LotPhotos lot={lot} onChange={apply} />}
        </Section>
        </VisSection>
      )}

      {(preview || lot.status === 'results_recorded') && (
        <VisSection vis={vis} k="detail_usage_decision">
        <Section title="Decision" style={{ marginBottom: 20 }}>
          {lot.failed_count > 0 && (
            <p style={{ fontSize: 13, color: '#b91c1c', margin: 0 }}>
              {lot.failed_count} characteristic(s) failed.{lot.critical_failed ? ' A critical characteristic failed — the lot can only be rejected (rule 4).' : ''}
            </p>
          )}
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            {canDecide && <button type="button" disabled={busy} style={primaryBtnStyle} onClick={() => openSheet('decision')}>Record decision</button>}
            {canRecall && !preview && <button type="button" disabled={busy} style={secondaryBtnStyle} onClick={() => setRecallOpen(true)}>Send results back</button>}
          </div>
          {!canDecide && <p style={{ fontSize: 13, color: TEXT.muted, margin: 0 }}>Results are in — waiting for a Quality engineer / head to record the decision (Quality › Inspection Lots › Usage decision › Approve).</p>}
        </Section>
        </VisSection>
      )}

      {lot.decision && (
        <VisSection vis={vis} k="detail_decision">
        <Section title="Decision" style={{ marginBottom: 20 }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(190px, 1fr))', gap: 12 }}>
            <InfoRow label="Decision" value={DECISION_LABELS[lot.decision]} />
            <InfoRow label="Accepted → Free" value={fmtQty(lot.accepted_qty, lot.uom)} />
            <InfoRow label="Rejected → Blocked" value={fmtQty(lot.rejected_qty, lot.uom)} />
            <InfoRow label="Decided by" value={`${lot.decided_by_name || '—'} · ${fmtDate(lot.decided_at)}`} />
            {lot.deviation_reference && <InfoRow label="Deviation" value={lot.deviation_reference} />}
            {lot.decision_remarks && <InfoRow label="Remarks" value={lot.decision_remarks} />}
          </div>
          {lot.ncrs.length > 0 && (
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
              <span style={{ fontSize: 12, color: TEXT.muted }}>NCRs:</span>
              {lot.ncrs.map((n) => (
                <span key={n.id} style={{ display: 'inline-flex', gap: 6, alignItems: 'center' }}>
                  <strong style={{ fontSize: 13, color: '#FF6A2A' }}>{n.ncr_number}</strong>
                  <Pill text={n.severity} hex={SEVERITY_HEX[n.severity]} />
                  <Pill text={NCR_STATUS_LABELS[n.status] || n.status} hex={NCR_STATUS_HEX[n.status]} />
                </span>
              ))}
            </div>
          )}
        </Section>
        </VisSection>
      )}

      {lot.decision && (
        <VisSection vis={vis} k="detail_documents">
        <Section title="Documents" style={{ marginBottom: 20 }}>
          {preview ? previewNote('The inspection report and the test certificate, on the company letterhead.') : <>
          <QualityRecordDoc title="Inspection report" hint="Results per characteristic, decision and NCRs, on the company letterhead."
            entityType="quality_inspection_report" entityId={lot.id} pdfKind="inspection-report" canModify={canEdit}
            downloadName={`Inspection-Report-${lot.lot_number}`} />
          {(lot.accepted_qty || 0) > 0 && (
            <QualityRecordDoc title="Test certificate" hint={`Certifies the ${fmtQty(lot.accepted_qty, lot.uom)} accepted — goes to the customer with the material.`}
              entityType="quality_test_certificate" entityId={lot.id} pdfKind="test-certificate" canModify={canEdit}
              downloadName={`Test-Certificate-${lot.lot_number}`} />
          )}
          </>}
        </Section>
        </VisSection>
      )}
      {details && (
        <ActionSheet icon="edit" title="Edit lot details" subtitle={`${lot.lot_number} · ${lot.item_name}`} onClose={() => { if (!busy) { setDetails(null); setError('') } }}
          busy={busy} error={error} submitLabel="Save details" onSubmit={saveDetails}>
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
            <div style={{ flex: '1 1 150px' }}>
              <label style={sheetLabel}>Quantity{lot.uom ? ` (${lot.uom})` : ''} <Req /></label>
              <input type="number" min={0} style={sheetInput} value={details.quantity} disabled={lot.results.some((r) => !!r.result)}
                onChange={(e) => setDetails({ ...details, quantity: e.target.value })} />
            </div>
            <div style={{ flex: '1 1 150px' }}>
              <label style={sheetLabel}>Batch / serial <Optional /></label>
              <input style={sheetInput} value={details.batch_number} disabled={lot.stock_in_quality} onChange={(e) => setDetails({ ...details, batch_number: e.target.value })} />
            </div>
          </div>
          <p style={sheetHint}>
            {lot.results.some((r) => !!r.result) ? 'Quantity is locked: results are recorded and the sample sizes follow it — clear those rows first. ' : lot.stock_in_quality ? 'A new quantity moves the difference between Free and Quality stock. ' : ''}
            {lot.stock_in_quality ? 'Batch is locked while Quality stock is held under it — cancel the lot and raise a new one to change it.' : ''}
          </p>
          <label style={{ ...sheetLabel, marginTop: 14 }}>Vendor <Optional /></label>
          <input style={sheetInput} value={details.vendor_name} onChange={(e) => setDetails({ ...details, vendor_name: e.target.value })} />
          <label style={{ ...sheetLabel, marginTop: 14 }}>Remarks <Optional /></label>
          <textarea style={{ ...sheetInput, minHeight: 60 }} value={details.remarks} onChange={(e) => setDetails({ ...details, remarks: e.target.value })} />
        </ActionSheet>
      )}
      {sheet === 'cert' && (
        <ActionSheet icon="doc" title="Test certificate / MTC" subtitle={`${lot.lot_number} · ${lot.item_name}`} onClose={closeSheet} busy={busy} error={error}
          submitLabel={cert.trim() ? 'Mark received' : 'Clear'}
          onSubmit={async () => { if (await run(() => qualityApi.setLotCertificate(lot.id, !!cert.trim(), cert), 'Failed to update the certificate.')) setSheet('') }}>
          <label style={sheetLabel}>Certificate / heat number <Optional /></label>
          <input style={sheetInput} value={cert} onChange={(e) => setCert(e.target.value)} placeholder="Certificate / heat number" autoFocus />
          <p style={sheetHint}>Enter the number to mark the certificate received; leave it empty and “Clear” to mark it not received.</p>
        </ActionSheet>
      )}
      {sheet === 'decision' && (
        <ActionSheet icon="flag" iconColor={decision.decision === 'accept' ? '#16A34A' : '#DC2626'} title="Decision" subtitle={`${lot.lot_number} · ${lot.item_name} · ${fmtQty(lot.quantity, lot.uom)}`}
          onClose={closeSheet} busy={busy} error={error} submitLabel={`Record: ${DECISION_LABELS[decision.decision]}`} onSubmit={decide}>
          {lot.failed_count > 0 && (
            <p style={{ fontSize: 13, color: '#b91c1c', margin: '0 0 12px' }}>
              {lot.failed_count} characteristic(s) failed.{lot.critical_failed ? ' A critical characteristic failed — the lot can only be rejected (rule 4).' : ''}
            </p>
          )}
          <label style={sheetLabel}>Decision <Req /></label>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16 }}>
            {Object.entries(DECISION_LABELS).filter(([v]) => v !== 'accept_with_deviation' || canDecide || decision.decision === v).map(([v, l]) => (
              <label key={v} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13, cursor: 'pointer' }}>
                <input type="radio" name="decision" checked={decision.decision === v} onChange={() => setDecision({ ...decision, decision: v })} /> {l}
              </label>
            ))}
          </div>
          {decision.decision === 'partial' && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginTop: 14 }}>
              <div style={{ flex: '1 1 150px' }}><label style={sheetLabel}>Accepted qty <Req /></label><input type="number" min={0} style={sheetInput} value={decision.accepted_qty} onChange={(e) => setDecision({ ...decision, accepted_qty: e.target.value })} /></div>
              <div style={{ flex: '1 1 150px' }}><label style={sheetLabel}>Rejected qty <Req /></label><input type="number" min={0} style={sheetInput} value={decision.rejected_qty} onChange={(e) => setDecision({ ...decision, rejected_qty: e.target.value })} /></div>
            </div>
          )}
          {decision.decision === 'accept_with_deviation' && (
            <>
              <label style={{ ...sheetLabel, marginTop: 14 }}>Design / customer concession no. <Req /></label>
              <input style={sheetInput} value={decision.deviation_reference} onChange={(e) => setDecision({ ...decision, deviation_reference: e.target.value })} />
            </>
          )}
          <label style={{ ...sheetLabel, marginTop: 14 }}>Remarks <Optional /></label>
          <textarea style={{ ...sheetInput, minHeight: 60 }} value={decision.remarks} onChange={(e) => setDecision({ ...decision, remarks: e.target.value })} />
          <p style={sheetHint}>{decisionSummary()} A decided lot can&apos;t be edited afterwards.</p>
        </ActionSheet>
      )}
    </div>
  )
}
