import { apiClient } from './api'

// Home screen calls. Kept apart from lib/api.ts (shared registry).

/** One "needs attention" card: counted with the same access and scope as the list `href` opens. */
export interface HomeCard {
  key: string
  app: string
  label: string
  count: number
  hint: string
  href: string
}

export interface HomeSummary {
  cards: HomeCard[]
  /** Cards that failed on the server this time (logged there); the rest still show. */
  unavailable: string[]
}

export const homeApi = {
  summary: async (): Promise<HomeSummary> => { const { data } = await apiClient.get('/home/summary'); return data },
}
