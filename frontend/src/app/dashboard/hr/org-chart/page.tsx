'use client'

import { Suspense } from 'react'
import { useProtectedPage } from '@/hooks/useAuth'
import OrgChartApp from '@/components/hr/orgchart/OrgChartApp'

// Any logged-in employee may view the chart (it carries no personal data). The
// server decides what each person may do on it (HR edit tools, export, snapshots).
export default function HrOrgChartPage() {
  const { isAuthorized, isLoading } = useProtectedPage()
  if (isLoading || !isAuthorized) return null
  return (
    <Suspense fallback={null}>
      <OrgChartApp />
    </Suspense>
  )
}
