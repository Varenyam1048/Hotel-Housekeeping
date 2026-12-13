import { ClipboardList, StickyNote, User, UserCheck } from 'lucide-react'
import { useState } from 'react'

import type { RoomSummary } from '../api/client'
import { useRoomActions } from '../hooks/useRoomActions'
import { ConfirmButton } from './ConfirmButton'
import { StatusBadge } from './StatusBadge'

const edgeStyles = {
  dirty: 'border-l-dirty-edge',
  ready: 'border-l-ready-edge',
  occupied: 'border-l-occupied-edge',
} satisfies Record<RoomSummary['status'], string>

type RoomCardProps = {
  room: RoomSummary
  cleaners: string[]
  onOpen: () => void
}

export function RoomCard({ room, cleaners, onOpen }: RoomCardProps) {
  const [showCleaners, setShowCleaners] = useState(false)
  const actions = useRoomActions(room.number)

  return (
    <article
      className={`overflow-hidden rounded-card border border-l-4 border-border bg-surface ${edgeStyles[room.status]}`}
    >
      <button
        aria-label={`Open details for room ${room.number}`}
        className="block w-full px-4 py-4 text-left outline-none transition-colors hover:bg-canvas focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ink motion-reduce:transition-none"
        onClick={onOpen}
        type="button"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            {room.arriving_today ? (
              <span className="mb-2 inline-flex rounded-full border border-border bg-canvas px-2 py-1 text-caption font-semibold text-ink">
                Arriving today
              </span>
            ) : null}
            <p className="font-display text-display font-semibold leading-none tabular-nums text-ink">
              {room.number}
            </p>
            {room.guest_name ? (
              <p className="mt-2 flex items-start gap-2 text-body text-ink">
                <User aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-muted" />
                <span className="min-w-0 break-words">{room.guest_name}</span>
              </p>
            ) : null}
          </div>
          <StatusBadge status={room.status} />
        </div>

        <div className="mt-4 grid grid-cols-2 gap-x-3 gap-y-2 text-caption text-muted">
          <span className="flex min-w-0 items-center gap-2">
            <UserCheck aria-hidden="true" className="size-4 shrink-0" />
            <span className="truncate">{room.assignee ?? 'Unassigned'}</span>
          </span>
          <span className="flex items-center gap-2">
            <ClipboardList aria-hidden="true" className="size-4 shrink-0" />
            {room.open_task_count} open {room.open_task_count === 1 ? 'task' : 'tasks'}
          </span>
          <span className="col-span-2 flex items-center gap-2">
            <StickyNote aria-hidden="true" className="size-4 shrink-0" />
            {room.note_count > 0
              ? `${room.note_count} active ${room.note_count === 1 ? 'note' : 'notes'}`
              : 'No active notes'}
          </span>
        </div>
      </button>

      {room.status !== 'ready' ? (
        <div className="border-t border-border px-4 py-3">
          {room.status === 'dirty' ? (
            <div className="grid grid-cols-2 gap-2">
              <button
                className="button-secondary w-full"
                disabled={actions.assign.isPending}
                onClick={() => setShowCleaners((value) => !value)}
                type="button"
              >
                Assign
              </button>
              <ConfirmButton
                busy={actions.markCleaned.isPending}
                busyLabel="Saving…"
                confirmLabel="Confirm cleaned"
                label="Mark cleaned"
                onConfirm={() => actions.markCleaned.mutate()}
              />
            </div>
          ) : (
            <ConfirmButton
              busy={actions.checkout.isPending}
              busyLabel="Checking out…"
              confirmLabel="Confirm check out"
              label="Check out"
              onConfirm={() => actions.checkout.mutate()}
            />
          )}

          {showCleaners && room.status === 'dirty' ? (
            <div className="mt-3 rounded-control border border-border bg-canvas p-2">
              <p className="px-2 pb-1 text-caption font-semibold text-muted">Choose a cleaner</p>
              <div className="grid grid-cols-2 gap-1">
                {cleaners.map((cleaner) => (
                  <button
                    className="min-h-11 rounded-control px-3 text-left text-body font-semibold text-ink hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink"
                    key={cleaner}
                    onClick={() => {
                      actions.assign.mutate(cleaner, {
                        onSuccess: () => setShowCleaners(false),
                      })
                    }}
                    disabled={actions.assign.isPending}
                    type="button"
                  >
                    {actions.assign.isPending && actions.assign.variables === cleaner
                      ? 'Assigning…'
                      : cleaner}
                  </button>
                ))}
              </div>
            </div>
          ) : null}

          {actions.error ? <p className="action-error">{actions.error}</p> : null}
          {actions.message ? <p className="action-success">{actions.message}</p> : null}
        </div>
      ) : null}
    </article>
  )
}
