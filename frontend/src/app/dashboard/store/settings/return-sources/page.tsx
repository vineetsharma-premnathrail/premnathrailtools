'use client'

import DocTypeSettings from '@/components/store/DocTypeSettings'

export default function StoreReturnSourcesPage() {
  return (
    <DocTypeSettings
      kind="return_source"
      title="Return Sources"
      noun="return source"
      intro="Where returned material comes from (against a Material Issue, or another source). The list is fixed; only the portal admin renames an entry."
    />
  )
}
