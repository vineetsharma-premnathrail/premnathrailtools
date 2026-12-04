// Types shared between the chart screen and the (lazy-loaded) canvas, so the
// screen never imports the canvas module itself.

export interface ExportMeta {
  orgName: string
  viewLabel: string
  asOfText: string
  filterText: string
  /** File name without extension, e.g. org-chart-hierarchy-2026-12-04. */
  fileBase: string
}

export interface Highlight {
  selected: string | null
  /** Managers above the selected card. */
  chain: Set<string>
  direct: Set<string>
  indirect: Set<string>
  matches: Set<string>
  currentMatch: string | null
}

export interface CanvasApi {
  exportImage: (format: 'png' | 'pdf', meta: ExportMeta) => Promise<void>
  fit: () => void
}

export const EMPTY_HIGHLIGHT: Highlight = { selected: null, chain: new Set(), direct: new Set(), indirect: new Set(), matches: new Set(), currentMatch: null }
