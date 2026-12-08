'use client'

import { pillStyle } from '@/components/shared/ui'

type Who = { has_login?: boolean; login_active?: boolean }

/** HR enters leave, overtime and attendance for this person (no portal login, or the account is deactivated). */
export function hrEntersFor(p: Who | null | undefined): boolean {
  return !!p && (p.has_login === false || p.login_active === false)
}

/** Small hint beside a person who has an HR record but no usable portal (Microsoft) login. */
export default function NoLoginTag({ hasLogin, who, style }: { hasLogin?: boolean; who?: Who; style?: React.CSSProperties }) {
  const noLogin = (who ? who.has_login : hasLogin) === false
  const deactivated = !noLogin && who?.login_active === false
  if (!noLogin && !deactivated) return null
  return (
    <span
      title={noLogin
        ? 'This person has an HR record but no portal login. HR enters their leave, overtime and attendance.'
        : "This person's portal account is deactivated. HR enters their leave, overtime and attendance."}
      style={{ ...pillStyle('#64748B'), marginLeft: 6, ...style }}>
      {noLogin ? 'No login' : 'Login deactivated'}
    </span>
  )
}
