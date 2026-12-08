import type { ReactNode } from 'react'
import { TEXT } from '@/lib/theme'

/** Turns the assistant's plain-text reply into React nodes (never HTML): `**bold**` becomes
 * bold, "(Source: ...)" lines become small muted text, line breaks and "- " bullets are kept
 * as typed (the wrapper uses white-space: pre-wrap). */
function renderInline(line: string, keyPrefix: string): ReactNode[] {
  return line.split(/(\*\*[^*\n]+\*\*)/g).map((part, i) =>
    /^\*\*[^*\n]+\*\*$/.test(part)
      ? <strong key={`${keyPrefix}-${i}`}>{part.slice(2, -2)}</strong>
      : part,
  )
}

export function renderReply(text: string): ReactNode {
  const lines = text.split('\n')
  return lines.map((line, i) => {
    const nl = i < lines.length - 1 ? '\n' : ''
    if (/^\s*\(?\s*Source\s*:/i.test(line)) {
      return <span key={i} style={{ fontSize: 11, color: TEXT.muted }}>{line}{nl}</span>
    }
    return <span key={i}>{renderInline(line, String(i))}{nl}</span>
  })
}
