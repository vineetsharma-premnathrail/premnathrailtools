'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { ChatCircleDots, Copy, ImageSquare, PaperPlaneRight, X } from '@phosphor-icons/react'
import { aiApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { BORDER, BRAND, CONTROL, DANGER, SHADOWS, TEXT, Z } from '@/lib/theme'
import { inputStyle, primaryBtnStyle, secondaryBtnStyle, smallSecondaryBtnStyle } from '@/components/shared/ui'
import { renderReply } from './renderReply'

const MAX_LEN = 500
const MAX_PICTURE_MB = 8
const PICTURE_TYPES = ['image/png', 'image/jpeg', 'application/pdf']
const GREETING = 'Namaste! I am the PremnathRail assistant. Ask me how something works in the ERP, for example how to raise a purchase request. You can also send a PDF or a picture of a printed bill, PO or label and I will read its text.'

type Msg = {
  id: number
  role: 'user' | 'assistant' | 'error'
  text: string
  /** User message: preview of the picture sent (object URL, freed on clear/unmount). */
  image?: string
  /** Assistant message: lines read from a picture, each split into cells. */
  ocr?: string[][]
  /** Error message: the failed request can be sent again. */
  retryable?: boolean
}

/** Floating "Ask AI" button + chat panel. Renders nothing unless GET /ai/status says enabled.
 * The conversation and any picture live only in this component's state. */
export default function AssistantWidget() {
  const [enabled, setEnabled] = useState(false)
  const [open, setOpen] = useState(false)
  const [msgs, setMsgs] = useState<Msg[]>([{ id: 0, role: 'assistant', text: GREETING }])
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState<false | 'text' | 'picture'>(false)
  const [copied, setCopied] = useState<number | null>(null)
  const nextId = useRef(1)
  const lastSent = useRef('')
  const lastPicture = useRef<File | null>(null)
  const urls = useRef<string[]>([])
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const listRef = useRef<HTMLDivElement>(null)
  const openBtnRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    let alive = true
    aiApi.status().then(s => { if (alive) setEnabled(!!s?.enabled) }).catch(() => { if (alive) setEnabled(false) })
    return () => { alive = false }
  }, [])

  // Free picture previews when the widget goes away.
  useEffect(() => () => { urls.current.forEach(u => URL.revokeObjectURL(u)) }, [])

  // Newest message / indicator into view.
  useEffect(() => {
    const el = listRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [msgs, busy, open])

  // Focus the input when the panel opens and again once a reply has arrived.
  useEffect(() => {
    if (open && !busy) inputRef.current?.focus()
  }, [open, busy])

  const add = (role: Msg['role'], text: string, extra: Partial<Msg> = {}) =>
    setMsgs(m => [...m, { id: nextId.current++, role, text, ...extra }])

  const send = useCallback(async (text: string, isRetry = false) => {
    const message = text.trim()
    if (!message || busy) return
    lastSent.current = message
    lastPicture.current = null
    if (isRetry) setMsgs(m => m.filter(x => x.role !== 'error'))
    else add('user', text)
    setBusy('text')
    try {
      const res = await aiApi.chat(message)
      add('assistant', res.reply)
    } catch (err) {
      add('error', extractErrorMessages(err, 'The assistant did not answer. Try again in a moment.').join('\n'), { retryable: true })
    } finally {
      setBusy(false)
    }
  }, [busy])

  const sendPicture = useCallback(async (file: File, isRetry = false) => {
    if (busy) return
    if (!isRetry) {
      // a refused file must not leave an older request behind for "Try again"
      lastSent.current = ''
      lastPicture.current = null
    }
    if (!PICTURE_TYPES.includes(file.type)) {
      add('error', `"${file.name}" is not a PDF or a PNG/JPEG picture. For an iPhone (HEIC) photo, take a screenshot or save it as JPEG first.`)
      return
    }
    if (file.size > MAX_PICTURE_MB * 1024 * 1024) {
      add('error', `"${file.name}" is ${(file.size / 1024 / 1024).toFixed(1)} MB; the limit is ${MAX_PICTURE_MB} MB. Crop the picture, take it at a lower resolution, or send fewer PDF pages, then send again.`)
      return
    }
    lastPicture.current = file
    if (isRetry) setMsgs(m => m.filter(x => x.role !== 'error'))
    else if (file.type === 'application/pdf') {
      add('user', `PDF: ${file.name}`)
    } else {
      const url = URL.createObjectURL(file)
      urls.current.push(url)
      add('user', file.name, { image: url })
    }
    setBusy('picture')
    try {
      const res = await aiApi.ocr(file)
      const cannot = 'I can read printed English text on bills, invoices, delivery challans and labels. I cannot read handwriting, signatures, round stamps, logos or Hindi yet.'
      const pages = `${res.pages} page${res.pages === 1 ? '' : 's'}`
      if (res.source === 'pdf_text') {
        add('assistant', res.lines.length
          ? `Text taken from the PDF itself (${pages}), exactly as it is in the file.`
          : `This PDF (${pages}) has no text and no scanned page I can read.`, res.lines.length ? { ocr: res.lines } : {})
      } else if (!res.lines.length) {
        add('assistant', res.skipped > 0
          ? `I could not find printed text I can read in this picture. ${cannot}`
          : 'I could not find printed text in this picture. Take the photo straight from above, in good light, with the text filling the frame, and send it again.')
      } else if (!res.document) {
        add('assistant', `This picture does not look like a printed document, so most of it could not be read. Only the parts I am fairly sure of are shown below. ${cannot}`, { ocr: res.lines })
      } else {
        const left = res.skipped > 0
          ? ` ${res.skipped} part${res.skipped === 1 ? '' : 's'} (for example a stamp, signature or logo) could not be read and ${res.skipped === 1 ? 'is' : 'are'} left out.`
          : ''
        add('assistant', res.source === 'pdf_mixed'
          ? `Text of the PDF (${pages}). Pages with their own text are exact; scanned pages were read from the picture, which is an early version: check every number on those pages.${left}`
          : `Text read from the picture. This is an early version: check every number before you use it.${left}`, { ocr: res.lines })
      }
    } catch (err) {
      add('error', extractErrorMessages(err, 'The file could not be read. Try again in a moment.').join('\n'), { retryable: true })
    } finally {
      setBusy(false)
    }
  }, [busy])

  const submit = () => {
    if (!draft.trim() || busy) return
    const t = draft
    setDraft('')
    void send(t)
  }

  const retry = () => {
    if (lastPicture.current) void sendPicture(lastPicture.current, true)
    else void send(lastSent.current, true)
  }

  const copyText = async (m: Msg) => {
    if (!m.ocr) return
    try {
      await navigator.clipboard.writeText(m.ocr.map(l => l.join('\t')).join('\n'))
      setCopied(m.id)
      setTimeout(() => setCopied(c => (c === m.id ? null : c)), 2000)
    } catch {
      add('error', 'The browser did not allow copying. Select the text and copy it with Ctrl+C.')
    }
  }

  const clear = () => {
    urls.current.forEach(u => URL.revokeObjectURL(u))
    urls.current = []
    setMsgs([{ id: nextId.current++, role: 'assistant', text: GREETING }])
    inputRef.current?.focus()
  }

  const close = () => { setOpen(false); setTimeout(() => openBtnRef.current?.focus(), 0) }

  if (!enabled || typeof document === 'undefined') return null

  const sendOff = !!busy || !draft.trim()
  const clearOff = !!busy || msgs.length <= 1

  return createPortal(
    <>
      {!open && (
        <button
          ref={openBtnRef}
          type="button"
          aria-label="Ask AI"
          title="Ask AI"
          onClick={() => setOpen(true)}
          style={{
            position: 'fixed', right: 16, bottom: 16, zIndex: Z.sheet - 10,
            ...primaryBtnStyle, height: 48, minWidth: 48, borderRadius: 999, gap: 8,
            boxShadow: `0 6px 20px ${SHADOWS.md}`,
          }}
        >
          <ChatCircleDots size={20} weight="fill" aria-hidden="true" />
          <span>Ask AI</span>
        </button>
      )}

      {open && (
        <div
          role="dialog"
          aria-label="PremnathRail AI"
          style={{
            position: 'fixed', right: 16, bottom: 16, zIndex: Z.sheet + 10,
            width: 'min(380px, calc(100vw - 16px))', height: 'min(560px, calc(100dvh - 32px))',
            display: 'flex', flexDirection: 'column', boxSizing: 'border-box',
            background: '#fff', border: `1px solid ${BORDER.normal}`, borderRadius: 14,
            boxShadow: `0 12px 40px ${SHADOWS.md}`, overflow: 'hidden', color: TEXT.body,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 12px', borderBottom: `1px solid ${BORDER.light}` }}>
            <div style={{ flex: 1, minWidth: 0, fontSize: 14, fontWeight: 700, color: TEXT.heading }}>PremnathRail AI</div>
            <button
              type="button"
              style={{ ...smallSecondaryBtnStyle, opacity: clearOff ? 0.5 : 1, cursor: clearOff ? 'not-allowed' : 'pointer' }}
              disabled={clearOff}
              onClick={clear}
            >Clear chat</button>
            <button type="button" aria-label="Close assistant" title="Close" onClick={close}
              style={{ ...secondaryBtnStyle, padding: 0, width: CONTROL.heightSm, minHeight: CONTROL.heightSm }}>
              <X size={14} aria-hidden="true" />
            </button>
          </div>

          <div style={{ padding: '6px 12px', fontSize: 11, lineHeight: '15px', color: TEXT.muted, background: BRAND.primarySoft, borderBottom: `1px solid ${BORDER.light}` }}>
            Early version: answers from the ERP guides and reads the text of PDFs and printed pictures. It cannot read live data or make changes yet.
          </div>

          <div ref={listRef} role="log" aria-live="polite" aria-label="Conversation"
            style={{ flex: 1, minHeight: 0, overflowY: 'auto', padding: 12, display: 'flex', flexDirection: 'column', gap: 8 }}>
            {msgs.map(m => (
              <div key={m.id} style={{ alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start', maxWidth: '88%' }}>
                <div style={{
                  padding: '8px 10px', borderRadius: 12, fontSize: 13, lineHeight: '18px',
                  whiteSpace: 'pre-wrap', overflowWrap: 'anywhere',
                  ...(m.role === 'user'
                    ? { background: BRAND.primarySoft, border: `1px solid ${BRAND.primaryBorder}`, color: TEXT.heading }
                    : m.role === 'error'
                      ? { background: DANGER.light, border: `1px solid ${DANGER.border}`, color: DANGER.text }
                      : { background: '#F8FAFC', border: `1px solid ${BORDER.light}`, color: TEXT.body }),
                }}>
                  {m.image && (
                    // eslint-disable-next-line @next/next/no-img-element -- local object URL preview, not a remote image
                    <img src={m.image} alt={`Picture sent: ${m.text}`}
                      style={{ display: 'block', maxWidth: '100%', maxHeight: 160, borderRadius: 8, marginBottom: 4, objectFit: 'contain', background: '#fff' }} />
                  )}
                  {m.role === 'assistant' ? renderReply(m.text) : m.text}
                  {m.ocr && (
                    <div style={{ marginTop: 6, padding: '6px 8px', background: '#fff', border: `1px solid ${BORDER.light}`, borderRadius: 8, fontSize: 12, lineHeight: '17px', userSelect: 'text' }}>
                      {m.ocr.map((line, i) => (
                        <div key={i} style={{ display: 'flex', flexWrap: 'wrap', columnGap: 12 }}>
                          {line.map((cell, j) => <span key={j}>{cell}</span>)}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                {m.ocr && (
                  <button type="button" style={{ ...smallSecondaryBtnStyle, marginTop: 6, gap: 4 }} onClick={() => void copyText(m)}>
                    <Copy size={12} aria-hidden="true" />{copied === m.id ? 'Copied' : 'Copy text'}
                  </button>
                )}
                {m.retryable && (
                  <button type="button" style={{ ...smallSecondaryBtnStyle, marginTop: 6 }} disabled={!!busy}
                    onClick={retry}>Try again</button>
                )}
              </div>
            ))}
            {busy && (
              <div style={{ alignSelf: 'flex-start', fontSize: 12, color: TEXT.muted }}>
                {busy === 'picture' ? 'Reading the file...' : 'Thinking...'}
              </div>
            )}
          </div>

          <div style={{ padding: 10, borderTop: `1px solid ${BORDER.light}` }}>
            <div style={{ display: 'flex', gap: 8, alignItems: 'flex-end' }}>
              <input
                ref={fileRef}
                type="file"
                accept="image/png,image/jpeg,application/pdf"
                aria-label="Choose a PDF or picture to read"
                style={{ display: 'none' }}
                onChange={e => {
                  const f = e.target.files?.[0]
                  e.target.value = ''
                  if (f) void sendPicture(f)
                }}
              />
              <button type="button" aria-label="Send a PDF or picture (PNG or JPEG), up to 8 MB" title="Send a PDF or picture (PNG or JPEG), up to 8 MB"
                disabled={!!busy} onClick={() => fileRef.current?.click()}
                style={{ ...secondaryBtnStyle, padding: 0, width: CONTROL.height, minHeight: CONTROL.height, opacity: busy ? 0.5 : 1, cursor: busy ? 'not-allowed' : 'pointer' }}>
                <ImageSquare size={16} aria-hidden="true" />
              </button>
              <textarea
                ref={inputRef}
                aria-label="Message"
                rows={2}
                maxLength={MAX_LEN}
                value={draft}
                disabled={!!busy}
                placeholder="Ask about an ERP process"
                onChange={e => setDraft(e.target.value)}
                onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit() } }}
                style={{ ...inputStyle, flex: 1, resize: 'none', fontFamily: 'inherit' }}
              />
              <button type="button" aria-label="Send message" title="Send" disabled={sendOff} onClick={submit}
                style={{ ...primaryBtnStyle, padding: 0, width: CONTROL.height, opacity: sendOff ? 0.5 : 1, cursor: sendOff ? 'not-allowed' : 'pointer' }}>
                <PaperPlaneRight size={16} weight="fill" aria-hidden="true" />
              </button>
            </div>
            <div style={{ marginTop: 4, textAlign: 'right', fontSize: 11, color: draft.length >= MAX_LEN ? DANGER.text : TEXT.muted }}>
              {draft.length}/{MAX_LEN}
            </div>
          </div>
        </div>
      )}
    </>,
    document.body,
  )
}
