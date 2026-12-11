'use client'

import DocTypeSettings from '@/components/store/DocTypeSettings'

export default function StoreReturnConditionsPage() {
  return (
    <DocTypeSettings
      kind="return_condition"
      title="Return Conditions"
      noun="return condition"
      intro="The condition material comes back in — usable stock or quarantine (Blocked). The list is fixed; only the portal admin renames an entry."
    />
  )
}
