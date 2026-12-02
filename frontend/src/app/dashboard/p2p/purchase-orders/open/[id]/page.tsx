'use client'

// A PO number clicked anywhere in the app (owner, 2026-12-02) opens that PO in Procurement > Purchase Orders > All POs.
// Approval links keep using /purchase-orders/<ref>, which opens the PO on its requisition's page.
// Someone without View on Purchase Orders is sent to that requisition page instead (they could not open the list).
import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { p2pApi } from '@/lib/api'
import { extractErrorMessages } from '@/lib/validation'
import { TEXT } from '@/lib/theme'
import { recordPath, useRecordId } from '@/lib/recordRef'
import { useCan } from '@/lib/permissions'
import InvalidRecordLink from '@/components/erp/InvalidRecordLink'

export default function OpenPurchaseOrder() {
  const router = useRouter()
  const params = useParams()
  const ref = params?.id as string
  const { id: poId, error: linkError } = useRecordId(ref)
  const { can } = useCan()
  const canViewPo = can('p2p', 'purchase_orders', 'view')
  const [error, setError] = useState('')

  useEffect(() => {
    if (!poId) return
    if (canViewPo) { router.replace(`/dashboard/p2p/purchase-orders?po=${encodeURIComponent(ref)}`); return }
    p2pApi.getByPo(poId)
      .then((pr: { id: number }) => router.replace(`${recordPath('/dashboard/p2p', pr)}?po=${encodeURIComponent(ref)}`))
      .catch((err) => setError(extractErrorMessages(err, `Purchase order #${poId} could not be opened.`).join(' ')))
  }, [poId, ref, router, canViewPo])

  if (linkError) return <InvalidRecordLink message={linkError} listHref="/dashboard/p2p/purchase-orders" listLabel="Back to purchase orders" />
  if (error) return <p style={{ fontSize: 13, color: '#b91c1c' }}>{error}</p>
  return <p style={{ fontSize: 13, color: TEXT.secondary }}>Opening the purchase order…</p>
}
