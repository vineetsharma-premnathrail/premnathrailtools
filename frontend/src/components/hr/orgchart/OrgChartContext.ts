'use client'

import { createContext, useContext } from 'react'
import type { OrgNode } from './types'

/** What the node components need from the page, kept out of node `data` so the
 *  node objects stay stable (no relayout) when a card is selected or a team opens. */
export interface OrgChartCtx {
  nodes: Map<string, OrgNode>
  /** Team sizes (people only) from the visible graph. */
  direct: Map<string, number>
  total: Map<string, number>
  /** Photo to draw per key while exporting: url, or null = use initials. undefined map = draw photo_url as is. */
  photoOverride: Map<string, string | null> | null
  onSelect: (key: string) => void
  onToggle: (key: string) => void
}

export const OrgChartContext = createContext<OrgChartCtx | null>(null)

export function useOrgChart(): OrgChartCtx {
  const ctx = useContext(OrgChartContext)
  if (!ctx) throw new Error('useOrgChart must be used inside the org chart canvas.')
  return ctx
}
