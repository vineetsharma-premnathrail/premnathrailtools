'use client'

import { useState } from 'react'
import { hrApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { downloadBlob } from '@/lib/reports/download'
import { useCan } from '@/lib/permissions'
import { smallSecondaryBtnStyle } from '@/components/shared/ui'
import AttachmentPreviewDialog from '@/components/shared/AttachmentPreview'
import ManagedDocumentPanel from '@/components/shared/ManagedDocumentPanel'
import MessageDialog from '@/components/erp/MessageDialog'

/** Python's date.toordinal() — the backend's certificate revision (changes with the induction date). */
function dateOrdinal(iso: string): number {
  const [y, m, d] = iso.split('-').map(Number)
  return Math.floor(Date.UTC(y, m - 1, d) / 86400000) + 719163
}

/**
 * Company Induction certificate of one employee (HR view), once the induction
 * is Completed with a date: Preview opens the certificate in the portal's
 * viewer (with Download inside), Download PDF saves it straight away, and the
 * Word document of record can be edited ("Save & Edit in Word"). The PDF is
 * rendered from the Word document once one exists.
 */
export default function InductionCertificateActions({ profileId, employeeCode, status, date }: {
  profileId: number
  employeeCode?: string | null
  status?: string | null
  date?: string | null
}) {
  const { canFeature } = useCan()
  const [previewOpen, setPreviewOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string[]>([])
  if (status !== 'completed' || !date || !canFeature('hr', 'employees', 'documents', 'export')) return null

  const fileStem = `Induction-Certificate-${employeeCode || profileId}`
  const download = async () => {
    setBusy(true)
    try {
      downloadBlob(await hrApi.getInductionCertificatePdf(profileId), `${fileStem}.pdf`)
    } catch (err) {
      setError(extractErrorMessages(err, "Couldn't build the Induction certificate."))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div data-tour="hr-induction-certificate" style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginTop: 6 }}>
      <button type="button" style={smallSecondaryBtnStyle} onClick={() => setPreviewOpen(true)}>Preview certificate</button>
      <button type="button" style={smallSecondaryBtnStyle} disabled={busy} onClick={download}>{busy ? 'Preparing…' : 'Download PDF'}</button>
      <ManagedDocumentPanel entityType="hr_induction_certificate" entityId={profileId} revision={dateOrdinal(date)}
        canModify={canFeature('hr', 'employees', 'documents', 'create')} recordLabel="Induction certificate" downloadName={fileStem} />
      <AttachmentPreviewDialog files={[{ id: profileId, filename: `${fileStem}.pdf`, content_type: 'application/pdf' }]}
        startIndex={previewOpen ? 0 : null} onClose={() => setPreviewOpen(false)}
        getBlob={() => hrApi.getInductionCertificatePdf(profileId)}
        getPreviewUrl={() => Promise.reject(new Error('The certificate PDF is shown in the viewer.'))} />
      <MessageDialog open={error.length > 0} variant="error" title="Induction certificate" message={error} onClose={() => setError([])} />
    </div>
  )
}
