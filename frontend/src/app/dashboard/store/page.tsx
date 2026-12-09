'use client'

import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useRequireLandingTab } from '@/hooks/useRequireLandingTab'
import { storeApi } from '@/lib/api'
import { StoreItem, StoreItemCategory } from '@/types'
import { TEXT, BRAND, GLASS, SHADOWS, SUCCESS } from '@/lib/theme'
import { primaryBtnStyle, secondaryBtnStyle, inputStyle, RowCount, Pill, StatChip } from '@/components/shared/ui'
import ItemImportDialog from '@/components/store/ItemImportDialog'
import ItemDuplicatesDialog from '@/components/store/ItemDuplicatesDialog'
import StoreNav, { storeHomeHref } from '@/components/store/StoreNav'
import FilterMenu from '@/components/shared/FilterMenu'
import { recordPath } from '@/lib/recordRef'
import { useItemTypes } from '@/components/store/itemTypes'
import MessageDialog from '@/components/erp/MessageDialog'
import { extractErrorMessages } from '@/lib/validation'
import { useCan } from '@/lib/permissions'
import { useVisibility } from '@/lib/visibility'
import { VisTd, VisTh } from '@/lib/visibilityComponents'
import { sampleItems } from '@/lib/storePreviewSamples'

// Columns a role may hide (Store › Items › Visibility); Code, Name and Status are always shown.
const HIDEABLE: Record<string, string> = { Type: 'type', Category: 'category', Subcategory: 'subcategory', UOM: 'uom', 'Technical Specification': 'description' }

export default function StoreItemsPage() {
  const { isAuthorized, isLoading } = useRequireLandingTab('store', 'items', storeHomeHref)
  const router = useRouter()
  const { can } = useCan()
  const vis = useVisibility('store:items')
  const [items, setItems] = useState<StoreItem[]>(vis.preview ? sampleItems : [])
  const [loading, setLoading] = useState(!vis.preview)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const { labels: ITEM_TYPE_LABELS } = useItemTypes(isAuthorized)
  const [categoryFilter, setCategoryFilter] = useState('')
  const [subcategoryFilter, setSubcategoryFilter] = useState('')
  const [categories, setCategories] = useState<StoreItemCategory[]>([])
  const [showImport, setShowImport] = useState(false)
  const [showDuplicates, setShowDuplicates] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [exportError, setExportError] = useState('')
  // The table stretches to the bottom of the scrolling <main> (measured, so nav/filter wrapping never
  // leaves a gap) without overshooting it — the page itself never scrolls, only the table does.
  const tableRef = useRef<HTMLDivElement>(null)
  const [tableHeight, setTableHeight] = useState<number>()
  useLayoutEffect(() => {
    const fit = () => {
      const el = tableRef.current
      if (!el) return
      const main = el.closest('main')
      const top = el.getBoundingClientRect().top + (main?.scrollTop ?? 0)
      const bottom = main ? main.getBoundingClientRect().bottom - parseFloat(getComputedStyle(main).paddingBottom) : window.innerHeight
      setTableHeight(Math.max(260, Math.floor(bottom - top) - 12))
    }
    fit()
    window.addEventListener('resize', fit)
    return () => window.removeEventListener('resize', fit)
  })

  const filterParams = () => ({
    search: search || undefined,
    item_type: typeFilter || undefined,
    category: categoryFilter || undefined,
    subcategory: subcategoryFilter || undefined,
  })
  // Category options follow the type; subcategory options follow the category.
  const categoryOptions = categories.filter((c) => !c.parent_id && c.item_type && (!typeFilter || c.item_type === typeFilter))
  const pickedCategory = categoryOptions.find((c) => c.name === categoryFilter)
  const subcategoryOptions = pickedCategory ? categories.filter((c) => c.parent_id === pickedCategory.id) : []
  const hasFilters = !!(search.trim() || typeFilter || categoryFilter || subcategoryFilter)
  // Items added from a Before PO receipt whose details still need the Item Master owner (2026-11-14).
  const [reviewOnly, setReviewOnly] = useState(false)
  const reviewCount = items.filter((i) => i.needs_review).length
  const rows = reviewOnly ? items.filter((i) => i.needs_review) : items

  // Exports exactly what the list shows (same search + filters).
  const exportExcel = async () => {
    setExporting(true)
    try {
      const blob = await storeApi.exportItems(filterParams())
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `item_master${typeFilter ? `_${typeFilter}` : ''}_${new Date().toISOString().slice(0, 10)}.xlsx`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setExportError(extractErrorMessages(err, 'Export failed.').join(' '))
    } finally {
      setExporting(false)
    }
  }

  // Only the latest request may update the list (an older, slower reply must not overwrite it).
  const loadSeq = useRef(0)
  const load = async () => {
    // Role editor preview: made-up rows (initial state), nothing is loaded.
    if (vis.preview) return
    const seq = ++loadSeq.current
    setLoading(true)
    try {
      const data = await storeApi.listItems(filterParams())
      if (seq === loadSeq.current) setItems(data)
    } catch (err) {
      if (seq === loadSeq.current) setError(extractErrorMessages(err, 'Failed to load items.').join(' '))
    } finally {
      if (seq === loadSeq.current) setLoading(false)
    }
  }

  // Search waits until typing pauses (was one full Item Master request per keystroke).
  useEffect(() => {
    if (!isAuthorized) return
    const t = setTimeout(load, search ? 300 : 0)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthorized, search, typeFilter, categoryFilter, subcategoryFilter])

  useEffect(() => {
    if (isAuthorized) storeApi.listCategories().then(setCategories).catch(() => setCategories([]))
  }, [isAuthorized])

  if (isLoading || !isAuthorized) return null

  // The preview draws every column (hidden ones dimmed, with a toggle); normal use drops the hidden ones.
  const showCol = (h: string) => !HIDEABLE[h] || vis.preview || vis.showColumn('items', HIDEABLE[h])
  const headers = ['Code', 'Type', 'Category', 'Subcategory', 'Name', 'UOM', 'Technical Specification', 'Status'].filter(showCol)

  return (
    <div>
      {!vis.preview && <StoreNav />}

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap', marginBottom: 8 }}>
        <div>
          <h1 style={{ fontSize: 24, fontWeight: 700, color: TEXT.heading, margin: '0 0 8px' }}>Item Master</h1>
          {(reviewCount > 0 || reviewOnly) && (
            <div data-tour="items-needs-review" style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <StatChip label="Needs review (added at inward)" value={reviewCount} color="#d97706" onClick={() => setReviewOnly((v) => !v)} active={reviewOnly} />
            </div>
          )}
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          {!vis.preview && <button type="button" data-tour="items-duplicates-btn" onClick={() => setShowDuplicates(true)} style={secondaryBtnStyle} title="List items that look like the same thing — same name and technical specification, or same specification with a similar name">Find duplicates</button>}
          {can('store', 'items', 'export') && <button data-tour="items-export-btn" onClick={exportExcel} disabled={exporting} style={{ ...secondaryBtnStyle, opacity: exporting ? 0.7 : 1 }}>{exporting ? 'Exporting…' : 'Export'}</button>}
          {can('store', 'items', 'import') && <button data-tour="items-import-btn" onClick={() => setShowImport(true)} style={secondaryBtnStyle}>Import</button>}
          {can('store', 'items', 'create') && (
            <button data-tour="items-add-btn" onClick={() => router.push('/dashboard/store/new')} style={primaryBtnStyle}>
              <span style={{ fontSize: 17, lineHeight: 1, marginRight: 6 }}>+</span> Add Item
            </button>
          )}
        </div>
      </div>

      {!vis.preview && <ItemImportDialog open={showImport} onClose={() => setShowImport(false)} onImported={load} />}
      {showDuplicates && <ItemDuplicatesDialog onClose={() => setShowDuplicates(false)} />}
      <MessageDialog open={!!exportError} variant="error" title="Export Failed" message={exportError} onClose={() => setExportError('')} />
      <MessageDialog open={!!error} variant="error" title="Failed to Load Items" message={error} onClose={() => setError('')} actionLabel="Reload" onAction={() => window.location.reload()} />

      <div style={{ display: 'flex', gap: 10, marginBottom: 16, flexWrap: 'wrap', alignItems: 'center' }}>
        <input
          data-tour="items-search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search code, name, unit name or specification"
          style={{ ...inputStyle, flex: '1 1 360px', minWidth: 260, width: undefined, maxWidth: 520, background: 'rgba(255,255,255,.7)' }}
        />
        {/* One Filter button (shared FilterMenu) instead of a row of dropdowns. Type → Category →
            Subcategory: each step appears only once the one before it is picked. */}
        <FilterMenu
          tourId="items-type-filter"
          fields={[
            { key: 'type', label: 'Type', value: typeFilter, allLabel: 'All Types',
              options: Object.entries(ITEM_TYPE_LABELS).map(([value, label]) => ({ value, label })) },
            ...(typeFilter ? [{ key: 'category', label: 'Category', value: categoryFilter, allLabel: 'All Categories',
              options: categoryOptions.map((c) => ({ value: c.name, label: c.name })) }] : []),
            ...(subcategoryOptions.length > 0 ? [{ key: 'subcategory', label: 'Subcategory', value: subcategoryFilter, allLabel: 'All Subcategories',
              options: subcategoryOptions.map((c) => ({ value: c.name, label: c.name })) }] : []),
          ]}
          onChange={(key, v) => {
            if (key === 'type') { setTypeFilter(v); setCategoryFilter(''); setSubcategoryFilter('') }
            else if (key === 'category') { setCategoryFilter(v); setSubcategoryFilter('') }
            else setSubcategoryFilter(v)
          }}
          onClear={() => { setTypeFilter(''); setCategoryFilter(''); setSubcategoryFilter('') }}
        />
        {hasFilters && (
          <button type="button" onClick={() => { setSearch(''); setTypeFilter(''); setCategoryFilter(''); setSubcategoryFilter('') }}
            style={{ background: 'none', border: 'none', color: BRAND.primaryActive, fontSize: 13, fontWeight: 600, cursor: 'pointer' }}>
            Clear filters
          </button>
        )}
      </div>

      <div ref={tableRef} data-tour="items-table" style={{ borderRadius: 18, background: GLASS.card, backdropFilter: GLASS.blur, WebkitBackdropFilter: GLASS.blur, border: `1px solid ${GLASS.border}`, boxShadow: SHADOWS.glass(), overflow: 'auto', height: vis.preview ? undefined : tableHeight }}>
        {/* Columns are sized to their text (TableFit); only Technical Specification is ever cut with "…". */}
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr>
              {headers.map((h, hi) => {
                const th: React.CSSProperties = { position: 'sticky', top: 0, background: '#fdf1e6', zIndex: 1, textAlign: 'left', whiteSpace: 'nowrap', padding: '12px 16px', fontSize: 11, fontWeight: 600, letterSpacing: '.05em', textTransform: 'uppercase', color: TEXT.muted }
                const head = <>{h}{hi === 0 && <RowCount count={rows.length} />}</>
                return HIDEABLE[h]
                  ? <VisTh key={h} vis={vis} table="items" k={HIDEABLE[h]} data-fit-min={60} data-fit-cut={h === 'Technical Specification' ? '' : undefined} style={th}>{head}</VisTh>
                  : <th key={h} data-fit-min={60} style={th}>{head}</th>
              })}
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={headers.length} style={{ padding: 24, textAlign: 'center', color: TEXT.muted, fontSize: 13 }}>Loading…</td></tr>}
            {!loading && rows.length === 0 && (
              <tr><td colSpan={headers.length} style={{ padding: 24, textAlign: 'center', color: TEXT.muted, fontSize: 13 }}>{reviewOnly ? 'No item waits for review — click the Needs review count to see every item.' : hasFilters ? 'No items match these filters.' : 'No items yet — use + Add Item to create the first one.'}</td></tr>
            )}
            {rows.map((item) => (
              <tr key={item.id} onClick={() => router.push(recordPath('/dashboard/store', item))} style={{ borderTop: '1px solid rgba(0,0,0,0.05)', cursor: 'pointer' }}>
                <td style={{ padding: '12px 16px', fontSize: 13, fontWeight: 600, color: TEXT.body, whiteSpace: 'nowrap' }}>{item.item_code}</td>
                <VisTd vis={vis} table="items" k="type" style={{ padding: '12px 16px', fontSize: 13, color: TEXT.secondary }}>{(item.item_type && ITEM_TYPE_LABELS[item.item_type]) || item.item_type || '—'}</VisTd>
                <VisTd vis={vis} table="items" k="category" style={{ padding: '12px 16px', fontSize: 13, color: TEXT.secondary }}>{item.category || '—'}</VisTd>
                <VisTd vis={vis} table="items" k="subcategory" style={{ padding: '12px 16px', fontSize: 13, color: TEXT.secondary }}>{item.subcategory || '—'}</VisTd>
                <td style={{ padding: '12px 16px', fontSize: 13, color: TEXT.secondary }}>
                  {item.item_name}
                  {item.needs_review && <span style={{ marginLeft: 8 }}><Pill label="Needs review" hex="#d97706" title="Added from a Before PO receipt — open it to complete its details, then Mark reviewed" /></span>}
                  {/* Unit-wise internal names under the invoice name. */}
                  {!!item.unit_names?.length && (
                    <span style={{ display: 'block', marginTop: 2, fontSize: 11.5, color: TEXT.muted }}>
                      {item.unit_names.map((u) => `${u.unit || 'Unit'}: ${u.name}`).join(' · ')}
                    </span>
                  )}
                </td>
                <VisTd vis={vis} table="items" k="uom" style={{ padding: '12px 16px', fontSize: 13, color: TEXT.secondary }}>{item.uom || '—'}</VisTd>
                <VisTd vis={vis} table="items" k="description" title={item.description || ''} style={{ padding: '12px 16px', fontSize: 12.5, color: TEXT.muted, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{item.description || '—'}</VisTd>
                <td style={{ padding: '12px 16px' }}>
                  <Pill label={item.status ? item.status.charAt(0).toUpperCase() + item.status.slice(1).replace(/_/g, ' ') : '—'} hex={item.status === 'active' ? SUCCESS.hover : TEXT.muted} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
