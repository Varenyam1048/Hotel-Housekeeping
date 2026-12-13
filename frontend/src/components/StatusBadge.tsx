import { BedDouble, CircleCheck, SprayCan } from 'lucide-react'

import type { RoomStatus } from '../api/client'

const statusStyles = {
  dirty: 'bg-dirty-bg text-dirty-text ring-dirty-edge/35',
  ready: 'bg-ready-bg text-ready-text ring-ready-edge/35',
  occupied: 'bg-occupied-bg text-occupied-text ring-occupied-edge/35',
} satisfies Record<RoomStatus, string>

const icons = {
  dirty: SprayCan,
  ready: CircleCheck,
  occupied: BedDouble,
} satisfies Record<RoomStatus, typeof SprayCan>

export function StatusBadge({ status }: { status: RoomStatus }) {
  const Icon = icons[status]
  return (
    <span
      className={`inline-flex min-h-7 items-center gap-1.5 rounded-full px-2.5 text-caption font-semibold ring-1 ${statusStyles[status]}`}
    >
      <Icon aria-hidden="true" className="size-3.5" />
      <span className="capitalize">{status}</span>
    </span>
  )
}
