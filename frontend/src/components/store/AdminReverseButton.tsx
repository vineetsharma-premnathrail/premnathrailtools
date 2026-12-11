'use client'

// "Reverse (admin)" for a posted Store document (2026-12-10). Visible only to the portal admin; asks for the
// "Reason for admin override" and shows the server's real reason inside the popup when it refuses.
import { useState } from 'react'
import ReasonSheet from '@/components/shared/ReasonSheet'
import { dangerBtnStyle } from '@/components/shared/ui'
import { useAuthStore } from '@/store/authStore'

export default function AdminReverseButton({ label = 'Reverse (admin)', what, message, onReverse, tour, compact }: {
  label?: string
  /** e.g. "stock adjustment ADJ-2026-0004" */
  what: string
  /** What happens to stock, shown in the popup. */
  message: string
  onReverse: (reason: string) => Promise<unknown>
  tour?: string
  /** Small text link instead of a pill button (table rows). */
  compact?: boolean
}) {
  const isAdmin = useAuthStore((s) => s.user?.role === 'admin')
  const [open, setOpen] = useState(false)
  if (!isAdmin) return null
  return (
    <>
      {compact ? (
        <span role="button" tabIndex={0} data-tour={tour} onClick={() => setOpen(true)} onKeyDown={(e) => { if (e.key === 'Enter') setOpen(true) }}
          style={{ color: '#b91c1c', fontSize: 12.5, fontWeight: 600, cursor: 'pointer' }}>{label}</span>
      ) : (
        <button type="button" data-tour={tour} onClick={() => setOpen(true)} style={dangerBtnStyle}>{label}</button>
      )}
      <ReasonSheet
        open={open}
        title={`Reverse ${what}?`}
        subtitle={message}
        label="Reason for admin override"
        placeholder="Why this posted record must be undone (at least 10 characters)…"
        requireValue
        confirmLabel="Reverse"
        busyLabel="Reversing…"
        hint="Admin override: the opposite stock movement is posted at the same cost and the reason is kept in the audit log."
        onCancel={() => setOpen(false)}
        onConfirm={async (reason) => {
          if (reason.length < 10) return 'Write at least 10 characters — the reason is kept in the audit log.'
          await onReverse(reason)
          setOpen(false)
        }}
      />
    </>
  )
}
