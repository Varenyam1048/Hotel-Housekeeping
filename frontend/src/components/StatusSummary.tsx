import { BedDouble, CircleCheck, SprayCan } from 'lucide-react'

import type { RoomStatus } from '../api/client'

const items = [
  { status: 'dirty', label: 'Dirty', Icon: SprayCan, style: 'text-dirty-text' },
  { status: 'ready', label: 'Ready', Icon: CircleCheck, style: 'text-ready-text' },
  { status: 'occupied', label: 'Occupied', Icon: BedDouble, style: 'text-occupied-text' },
] as const

export function StatusSummary({ counts }: { counts: Record<RoomStatus, number> }) {
  return (
    <nav aria-label="Room status summary" className="grid grid-cols-3 gap-2">
      {items.map(({ status, label, Icon, style }) => (
        <a
          className="min-h-20 rounded-card border border-border bg-surface p-3 outline-none hover:border-ink/30 focus-visible:ring-2 focus-visible:ring-ink"
          href={`#${status}`}
          key={status}
        >
          <span className={`flex items-center gap-1.5 text-caption font-semibold ${style}`}>
            <Icon aria-hidden="true" className="size-4" />
            {label}
          </span>
          <span className="mt-1 block font-display text-display font-semibold leading-none tabular-nums text-ink">
            {counts[status]}
          </span>
        </a>
      ))}
    </nav>
  )
}
