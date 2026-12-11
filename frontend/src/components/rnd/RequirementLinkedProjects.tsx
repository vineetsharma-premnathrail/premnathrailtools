'use client'

// Requirement › Linked Prototype / Research projects (2026-12-10). Everyone who can open the
// requirement sees the list; the R&D head links a project (search + Save) or unlinks one
// (confirm) — the server refuses anyone else (requirement_work.link_project / unlink_project).

import { useEffect, useState } from 'react'
import { rndApi } from '@/lib/api'
import type { RndLinkedProject } from '@/types'
import { TEXT } from '@/lib/theme'
import { extractErrorMessages } from '@/lib/validation'
import { recordPath } from '@/lib/recordRef'
import ConfirmDialog from '@/components/erp/ConfirmDialog'
import SearchableSelect from '@/components/erp/SearchableSelect'
import { DetailCard, DetailGroup, Pill, smallSecondaryBtnStyle, smallDangerBtnStyle } from '@/components/shared/ui'
import { FormSheet, SheetError, SheetIcon, Req, SHEET, sheetBtn, sheetLabel, sheetHint } from '@/components/shared/FormSheet'
import { RecordLink } from '@/components/crm/RecordLink'

const STATUS_HEX: Record<string, string> = { active: '#16A34A', on_hold: '#D97706', cancelled: '#DC2626' }
const STATUS_LABEL: Record<string, string> = { active: 'Active', on_hold: 'On hold', cancelled: 'Cancelled' }

export default function RequirementLinkedProjects({ source, recordId, isHead }: { source: 'inquiry' | 'tender'; recordId: number; isHead: boolean }) {
  const [rows, setRows] = useState<RndLinkedProject[] | null>(null)
  const [error, setError] = useState<string | string[]>('')
  const [linking, setLinking] = useState(false)
  const [options, setOptions] = useState<RndLinkedProject[]>([])
  const [pick, setPick] = useState('')
  const [sheetError, setSheetError] = useState<string | string[]>('')
  const [saving, setSaving] = useState(false)
  const [unlinking, setUnlinking] = useState<RndLinkedProject | null>(null)

  useEffect(() => {
    rndApi.linkedProjects(source, recordId)
      .then(setRows)
      .catch((err) => { setRows([]); setError(extractErrorMessages(err, 'Could not load the linked projects. Refresh the page.')) })
  }, [source, recordId])

  const openLink = async () => {
    setPick('')
    setSheetError('')
    setLinking(true)
    try {
      setOptions(await rndApi.linkableProjects(source, recordId))
    } catch (err) {
      setSheetError(extractErrorMessages(err, 'Could not load the projects you can link.'))
    }
  }
  const save = async () => {
    if (!pick) { setSheetError('Pick the project to link.'); return }
    setSaving(true)
    setSheetError('')
    try {
      setRows(await rndApi.linkProject(source, recordId, Number(pick)))
      setLinking(false)
    } catch (err) {
      setSheetError(extractErrorMessages(err, 'The project was not linked.'))
    } finally {
      setSaving(false)
    }
  }
  const unlink = async () => {
    const p = unlinking
    setUnlinking(null)
    if (!p) return
    setError('')
    try {
      setRows(await rndApi.unlinkProject(source, recordId, p.id))
    } catch (err) {
      setError(extractErrorMessages(err, `${p.project_number} was not unlinked.`))
    }
  }

  if (rows === null) return null
  if (rows.length === 0 && !isHead && !error) return null

  return (
    <div data-tour="rnd-reqd-linked-projects" style={{ marginTop: 16 }}>
      <DetailCard>
        <DetailGroup title="Linked Prototype / Research projects" last>
          {error && <p style={{ fontSize: 12.5, color: '#b91c1c', margin: '0 0 8px' }}>{Array.isArray(error) ? error.join(' ') : error}</p>}
          {rows.length === 0 ? (
            <p style={{ fontSize: 13, color: TEXT.muted, margin: '4px 0 8px' }}>No project linked yet.</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, margin: '4px 0 8px' }}>
              {rows.map((p) => (
                <div key={p.id} style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', fontSize: 13 }}>
                  <RecordLink href={recordPath('/dashboard/rnd/projects', p)} style={{ fontWeight: 600 }} title="Open the project">{p.project_number}</RecordLink>
                  <span style={{ color: TEXT.body }}>{p.title}</span>
                  <Pill label={STATUS_LABEL[p.status] || p.status} hex={STATUS_HEX[p.status] || '#78716c'} />
                  <span style={{ color: TEXT.muted, fontSize: 12 }}>{p.stage_label}{p.lead_name ? ` · Lead: ${p.lead_name}` : ''}{p.linked_by ? ` · linked by ${p.linked_by}` : ''}</span>
                  {isHead && <button type="button" onClick={() => setUnlinking(p)} style={smallDangerBtnStyle}>Unlink</button>}
                </div>
              ))}
            </div>
          )}
          {isHead && <button type="button" onClick={openLink} style={smallSecondaryBtnStyle}>+ Link project</button>}
        </DetailGroup>
      </DetailCard>

      {linking && (
        <FormSheet icon="link" title="Link a project" subtitle="An existing Prototype / Research project that works on this requirement." width={560}
          onClose={() => setLinking(false)} busy={saving}
          footer={<>
            <button type="button" onClick={() => setLinking(false)} disabled={saving} style={sheetBtn('secondary', SHEET.INK, saving)}>Cancel</button>
            <button type="button" onClick={save} disabled={saving || !pick} style={sheetBtn('primary', SHEET.BLUE, saving || !pick)}>
              <SheetIcon name="check" size={16} />{saving ? 'Linking…' : 'Link project'}
            </button>
          </>}>
          <div style={{ padding: 24 }}>
            <SheetError error={sheetError} />
            <label style={sheetLabel}>Project <Req /></label>
            <SearchableSelect value={pick} onChange={setPick} placeholder="Search RND number or title…"
              options={options.map((p) => ({ value: String(p.id), label: `${p.project_number} — ${p.title}` }))} />
            <p style={sheetHint}>Cancelled projects and projects already linked are not listed. To start a new project, use Prototype / Research › New Project.</p>
          </div>
        </FormSheet>
      )}

      <ConfirmDialog
        open={!!unlinking}
        title={unlinking ? `Unlink ${unlinking.project_number}?` : ''}
        message={unlinking ? `${unlinking.project_number} (${unlinking.title}) is no longer shown on this requirement. The project itself is not changed.` : ''}
        confirmLabel="Unlink"
        onConfirm={unlink}
        onCancel={() => setUnlinking(null)}
      />
    </div>
  )
}
