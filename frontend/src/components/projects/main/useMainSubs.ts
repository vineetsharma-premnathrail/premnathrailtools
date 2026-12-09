'use client'

import { useCallback, useEffect, useState } from 'react'
import { extractErrorMessages } from '@/lib/validation'
import { mainApi } from './mainApi'
import type { MainSubsResponse } from './types'

/** Sub projects + roll-up of one main project. `reload` after attach / detach / status changes. */
export function useMainSubs(mainId: number, version: string, enabled = true) {
  const [data, setData] = useState<MainSubsResponse | null>(null)
  const [loading, setLoading] = useState(enabled)
  const [error, setError] = useState<string | string[]>('')
  const fetchSubs = useCallback(() => {
    mainApi.subs(mainId)
      .then((d) => { setData(d); setError('') })
      .catch((err) => setError(extractErrorMessages(err, 'Could not load the sub projects of this main project. Reload the page; if it keeps failing, check you still have access to Project Management.')))
      .finally(() => setLoading(false))
  }, [mainId])
  // `version` changes when the main itself was reloaded (status / counts), so the list follows.
  useEffect(() => { if (enabled) fetchSubs() }, [enabled, fetchSubs, version])
  const reload = useCallback(() => { setLoading(true); fetchSubs() }, [fetchSubs])
  return { data, loading, error, reload }
}
