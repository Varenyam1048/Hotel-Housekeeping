import { CloudOff } from 'lucide-react'

import { formatUpdatedAt } from '../lib/format'

export function RefreshBanner({ updatedAt }: { updatedAt: number }) {
  return (
    <div
      className="flex items-center gap-2 border-b border-border bg-surface px-4 py-2 text-caption text-error"
      role="status"
    >
      <CloudOff aria-hidden="true" className="size-4" />
      Could not refresh. Showing information from {formatUpdatedAt(updatedAt)}.
    </div>
  )
}
