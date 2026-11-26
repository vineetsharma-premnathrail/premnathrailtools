'use client'

import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { User } from '@/types'
import { authApi } from '@/lib/api'
import { clearAllFormDrafts } from '@/lib/formDraft'
import { clearPendingKeys } from '@/lib/idempotency'

/** localStorage key set by logout(); read and cleared by the login page. */
export const SIGNED_OUT_FLAG = 'pr-signed-out'

interface AuthStore {
  user: User | null
  /** Bearer token. Browser sessions authenticate via the httponly
   * `session_token` cookie set by /auth/callback; inside Microsoft Teams,
   * where that cookie is often dropped, the tab holds the access token here
   * (lib/teamsAuth.ts). `user` (not `token`) is the authoritative "am I
   * logged in" signal for the UI. */
  token: string | null
  isLoading: boolean
  error: string | null
  /** True once the initial fetchUser() attempt (cookie-session check) has
   * settled, so callers can tell "still checking" apart from "checked, no session". */
  hasChecked: boolean

  setUser: (user: User | null) => void
  setToken: (token: string | null) => void
  setLoading: (loading: boolean) => void
  setError: (error: string | null) => void

  fetchUser: () => Promise<void>
  /** Re-reads /auth/me in the background (no loading state, keeps the user on
   * a network error) so role / permission changes reach an open tab without a
   * reload — called on window focus, after a token refresh and after a 403. */
  refreshUser: () => Promise<void>
  logout: () => void
  /** Clears the session locally only — no API call. Used by the response
   * interceptor on 401 so an already-expired token can't trigger a repeat
   * 401 (and therefore a repeat call to this same clearing logic) via the
   * `/auth/logout` request that a full `logout()` would make. */
  clearSession: () => void
}

// The Teams tab's bearer token lives in sessionStorage: per tab, it survives a
// reload (so the session and its app-lock state continue, no new sign-in) and is
// gone when the tab closes. It is never written to localStorage, which outlives
// the tab and is shared by every tab of the origin (AUTH-9).
const TAB_TOKEN_KEY = 'pr-tab-token'
function readTabToken(): string | null {
  if (typeof window === 'undefined') return null
  try { return sessionStorage.getItem(TAB_TOKEN_KEY) || null } catch { return null }
}
function writeTabToken(token: string | null) {
  if (typeof window === 'undefined') return
  try {
    if (token) sessionStorage.setItem(TAB_TOKEN_KEY, token)
    else sessionStorage.removeItem(TAB_TOKEN_KEY)
  } catch { /* storage blocked (some Teams hosts): the token then lives in memory only */ }
}

// Background /auth/me refreshes are throttled: focus + 403 bursts must not hammer the API.
const REFRESH_EVERY_MS = 60_000
let lastRefresh = 0

export const useAuthStore = create<AuthStore>()(
  persist(
    (set, get) => ({
      user: null,
      token: readTabToken(),
      isLoading: false,
      error: null,
      hasChecked: false,

      setUser: (user) => set({ user }),
      setToken: (token) => { writeTabToken(token); set({ token }) },
      setLoading: (isLoading) => set({ isLoading }),
      setError: (error) => set({ error }),

      fetchUser: async () => {
        set({ isLoading: true, error: null })
        try {
          const user = await authApi.getMe()
          set({ user, isLoading: false, hasChecked: true })
        } catch (error) {
          writeTabToken(null)
          set({
            error: error instanceof Error ? error.message : 'Failed to fetch user',
            isLoading: false,
            hasChecked: true,
            user: null,
            token: null,
          })
        }
      },

      refreshUser: async () => {
        if (!get().user) return
        const now = Date.now()
        if (now - lastRefresh < REFRESH_EVERY_MS) return
        lastRefresh = now
        try {
          const user = await authApi.getMe()
          set({ user })
        } catch {
          // A real sign-out surfaces through the 401 interceptor; anything else keeps the current user.
        }
      },

      logout: async () => {
        set({ isLoading: true })
        try {
          await authApi.logout()
        } catch (error) {
          console.error('Logout failed:', error)
        } finally {
          writeTabToken(null)
          set({ user: null, token: null, isLoading: false, hasChecked: true })
          localStorage.removeItem('auth-storage')
          // A deliberate sign-out: the login page must not sign this browser
          // straight back in with Microsoft / Teams (app/login/page.tsx) —
          // in any tab, so the next person on a shared PC gets the button.
          try { localStorage.setItem(SIGNED_OUT_FLAG, '1') } catch { /* storage blocked */ }
          // Unsaved form drafts and pending save keys are this person's — not the next one's (lib/formDraft.ts).
          clearAllFormDrafts()
          clearPendingKeys()
        }
      },

      clearSession: () => {
        writeTabToken(null)
        set({ user: null, token: null, isLoading: false, hasChecked: true })
        localStorage.removeItem('auth-storage')
        clearAllFormDrafts()
        clearPendingKeys()
      },
    }),
    {
      name: 'auth-storage',
      // localStorage keeps only the profile. The bearer token (Teams tab) is in
      // sessionStorage (see readTabToken above); browsers use the httponly cookie.
      partialize: (state) => ({
        user: state.user,
      }),
      // An older build also saved `token` in localStorage: never read it back in.
      merge: (persisted, current) => ({
        ...current,
        user: (persisted as Partial<AuthStore> | undefined)?.user ?? current.user,
      }),
    }
  )
)
