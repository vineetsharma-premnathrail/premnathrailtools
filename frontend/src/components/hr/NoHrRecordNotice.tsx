'use client'

import { TEXT, GLASS, SHADOWS } from '@/lib/theme'
import { extractErrorMessages } from '@/lib/validation'

/** The server's text when the signed-in account has no HR employee record (404), else null. */
export function noHrRecordMessage(err: unknown): string | null {
  const status = (err as { response?: { status?: number } } | null)?.response?.status
  if (status !== 404) return null
  const msg = extractErrorMessages(err, '').join(' ')
  return msg.startsWith('No HR employee record') ? msg : null
}

/** Calm empty state for My HR pages when no HR record is attached (no red banner, no actions). */
export default function NoHrRecordNotice({ message }: { message: string }) {
  return (
    <div data-tour="hr-me-no-record" style={{
      borderRadius: 16, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur,
      border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), padding: 24, fontSize: 13.5, color: TEXT.muted, maxWidth: 640,
    }}>
      {message}
    </div>
  )
}
