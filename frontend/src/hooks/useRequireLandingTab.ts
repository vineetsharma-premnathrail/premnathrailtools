'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useRequireApp } from '@/hooks/useAuth'
import { canViewTab } from '@/lib/tabAccess'
import type { User } from '@/types'

type AppName = Parameters<typeof useRequireApp>[0]

/**
 * useRequireApp for a module's landing page (/dashboard/<module>), which is
 * also one of its tabs. A role that holds the app but not that tab's View is
 * sent to the first tab it may open (`homeHref`, from the module's Nav) instead
 * of landing on a "You don't have access" banner (owner, 2026-12-09: "jis tab
 * ki permission hai wahi open hona chahiye"). `isAuthorized` is false while
 * that redirect runs, so the page loads nothing and renders nothing.
 */
export function useRequireLandingTab(
  app: AppName,
  subtabKey: string,
  homeHref: (user: User | null | undefined) => string | undefined,
  moduleKey: string = app,
) {
  const router = useRouter()
  const res = useRequireApp(app)
  const seesTab = canViewTab(moduleKey, subtabKey, res.user)
  const target = res.isAuthorized && !seesTab ? (homeHref(res.user) || '/dashboard') : undefined

  useEffect(() => {
    if (target) router.replace(target)
  }, [target, router])

  return { ...res, isAuthorized: res.isAuthorized && seesTab }
}
