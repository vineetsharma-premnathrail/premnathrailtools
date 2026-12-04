// PNG / PDF export of the chart exactly as drawn (what is open, filters, highlight).
// html-to-image and jsPDF are loaded only when someone exports.
import { getNodesBounds, type Node } from '@xyflow/react'
import type { ExportMeta } from './canvasTypes'

const PAD = 48
const HEADER_H = 92
const MAX_SIDE = 8000

function download(blob: Blob, name: string) {
  const a = document.createElement('a')
  const href = URL.createObjectURL(blob)
  a.href = href
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(href), 2000)
}

const loadImage = (src: string) => new Promise<HTMLImageElement>((resolve, reject) => {
  const img = new Image()
  img.onload = () => resolve(img)
  img.onerror = () => reject(new Error('The chart picture could not be read back. Try again; if it keeps failing, reduce the chart (collapse teams) and export again.'))
  img.src = src
})

function wrap(ctx: CanvasRenderingContext2D, text: string, maxW: number): string {
  if (ctx.measureText(text).width <= maxW) return text
  let t = text
  while (t.length > 4 && ctx.measureText(`${t}…`).width > maxW) t = t.slice(0, -1)
  return `${t}…`
}

/** Draws the viewport element (the .react-flow__viewport of the canvas) to a file. */
export async function exportChart(opts: {
  viewportEl: HTMLElement
  nodes: Node[]
  format: 'png' | 'pdf'
  meta: ExportMeta
}): Promise<void> {
  const { viewportEl, nodes, format, meta } = opts
  if (!nodes.length) throw new Error('There is nothing on the chart to export. Clear the filters or open a team first.')
  const bounds = getNodesBounds(nodes)
  const w = Math.ceil(bounds.width + PAD * 2)
  const h = Math.ceil(bounds.height + PAD * 2)
  const ratio = Math.max(0.2, Math.min(2, MAX_SIDE / Math.max(w, h + HEADER_H)))
  const { toPng } = await import('html-to-image')
  const style = { width: `${w}px`, height: `${h}px`, transform: `translate(${PAD - bounds.x}px, ${PAD - bounds.y}px) scale(1)` }
  const base = { backgroundColor: '#ffffff', width: w, height: h, pixelRatio: ratio, style }
  let chartUrl: string
  try {
    chartUrl = await toPng(viewportEl, base)
  } catch {
    // A web font that cannot be read is not worth failing the export for.
    chartUrl = await toPng(viewportEl, { ...base, skipFonts: true })
  }
  const img = await loadImage(chartUrl)

  const canvas = document.createElement('canvas')
  const hh = Math.round(HEADER_H * ratio)
  canvas.width = img.width
  canvas.height = img.height + hh
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('This browser could not prepare the picture. Use a current Chrome or Edge and try again.')
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  const px = (n: number) => Math.round(n * ratio)
  ctx.fillStyle = '#0f172a'
  ctx.font = `700 ${px(24)}px system-ui, -apple-system, Segoe UI, sans-serif`
  ctx.fillText(wrap(ctx, meta.orgName, canvas.width - px(64)), px(32), px(40))
  ctx.fillStyle = '#475569'
  ctx.font = `500 ${px(14)}px system-ui, -apple-system, Segoe UI, sans-serif`
  ctx.fillText(wrap(ctx, `Org Chart · ${meta.viewLabel} · ${meta.asOfText}`, canvas.width - px(64)), px(32), px(64))
  if (meta.filterText) {
    ctx.fillStyle = '#64748b'
    ctx.font = `400 ${px(12.5)}px system-ui, -apple-system, Segoe UI, sans-serif`
    ctx.fillText(wrap(ctx, meta.filterText, canvas.width - px(64)), px(32), px(82))
  }
  ctx.strokeStyle = 'rgba(15,23,42,.10)'
  ctx.lineWidth = Math.max(1, ratio)
  ctx.beginPath(); ctx.moveTo(0, hh - 1); ctx.lineTo(canvas.width, hh - 1); ctx.stroke()
  ctx.drawImage(img, 0, hh)

  if (format === 'png') {
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/png'))
    if (!blob) throw new Error('The picture is too large for this browser. Collapse some teams (or filter by department) and export again.')
    download(blob, `${meta.fileBase}.png`)
    return
  }
  const { jsPDF } = await import('jspdf')
  const portrait = canvas.height > canvas.width * 1.15
  const pdf = new jsPDF({ orientation: portrait ? 'portrait' : 'landscape', unit: 'mm', format: 'a3' })
  const pw = pdf.internal.pageSize.getWidth()
  const ph = pdf.internal.pageSize.getHeight()
  const m = 10
  const s = Math.min((pw - m * 2) / canvas.width, (ph - m * 2) / canvas.height)
  const iw = canvas.width * s
  const ih = canvas.height * s
  pdf.addImage(canvas.toDataURL('image/jpeg', 0.94), 'JPEG', (pw - iw) / 2, m, iw, ih, undefined, 'FAST')
  pdf.save(`${meta.fileBase}.pdf`)
}
