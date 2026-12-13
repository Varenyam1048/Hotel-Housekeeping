import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ClipboardList, StickyNote, User, UserCheck } from 'lucide-react'
import { useMemo, useState } from 'react'

import { api, ApiError, type RoomDetail, type RoomStatus, type Task } from '../api/client'
import { refreshOperationsData, roomQuery } from '../api/queries'
import { useRoomActions } from '../hooks/useRoomActions'
import { formatUpdatedAt } from '../lib/format'
import { ConfirmButton } from './ConfirmButton'
import { EmptyState } from './EmptyState'
import { ErrorState } from './ErrorState'
import { Sheet } from './Sheet'
import { StatusBadge } from './StatusBadge'

type RoomDetailSheetProps = {
  roomNumber: string
  cleaners: string[]
  onClose: () => void
}

export function RoomDetailSheet({ roomNumber, cleaners, onClose }: RoomDetailSheetProps) {
  const room = useQuery(roomQuery(roomNumber))

  return (
    <Sheet
      footer={
        room.data ? (
          <RoomMainAction roomNumber={roomNumber} status={room.data.status} />
        ) : undefined
      }
      onClose={onClose}
      title={`Room ${roomNumber}`}
    >
      {room.isPending ? <RoomDetailSkeleton /> : null}
      {room.isError && !room.data ? (
        <ErrorState message={room.error.message} onRetry={() => room.refetch()} />
      ) : null}
      {room.isRefetchError && room.data ? (
        <p className="mb-4 rounded-control bg-error/5 px-3 py-2 text-caption font-semibold text-error">
          Could not refresh. Showing information from {formatUpdatedAt(room.dataUpdatedAt)}.
        </p>
      ) : null}
      {room.data ? <RoomDetailContent cleaners={cleaners} room={room.data} /> : null}
    </Sheet>
  )
}

function RoomDetailContent({
  room,
  cleaners,
}: {
  room: RoomDetail
  cleaners: string[]
}) {
  const [showCleaners, setShowCleaners] = useState(false)
  const queryClient = useQueryClient()
  const actions = useRoomActions(room.number)
  const [taskError, setTaskError] = useState<string | null>(null)

  const tasks = useMemo(
    () => [...room.tasks].sort((a, b) => Number(b.status === 'open') - Number(a.status === 'open')),
    [room.tasks],
  )
  const cleaner = room.tasks.find(
    (task) => task.kind === 'cleaning' && task.status === 'open',
  )?.assignee

  const completeTask = useMutation({
    mutationFn: (task: Task) => api.completeTask(task.id),
    onSuccess: async () => {
      setTaskError(null)
      await refreshOperationsData(queryClient, room.number)
    },
    onError: async (error: Error) => {
      setTaskError(error.message)
      if (error instanceof ApiError && error.status === 409) {
        await refreshOperationsData(queryClient, room.number)
      }
    },
  })

  return (
    <div className="space-y-7">
      <section>
        <div className="flex items-center justify-between gap-3">
          <p className="font-display text-display font-semibold tabular-nums text-ink">{room.number}</p>
          <StatusBadge status={room.status} />
        </div>
        <dl className="mt-4 space-y-3 text-body">
          <div className="flex items-start gap-3">
            <User aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-muted" />
            <div>
              <dt className="text-caption text-muted">Guest</dt>
              <dd className="break-words font-semibold text-ink">{room.guest_name ?? 'No guest'}</dd>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <UserCheck aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-muted" />
            <div className="min-w-0 flex-1">
              <dt className="text-caption text-muted">Cleaner</dt>
              <dd className="break-words font-semibold text-ink">{cleaner ?? 'Unassigned'}</dd>
            </div>
            {room.status === 'dirty' ? (
              <button
                className="button-text min-h-11"
                onClick={() => setShowCleaners((value) => !value)}
                type="button"
              >
                Assign
              </button>
            ) : null}
          </div>
        </dl>

        {showCleaners ? (
          <div className="mt-3 grid grid-cols-2 gap-1 rounded-control border border-border bg-canvas p-2">
            {cleaners.map((name) => (
              <button
                className="min-h-11 rounded-control px-3 text-left text-body font-semibold hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink"
                disabled={actions.assign.isPending}
                key={name}
                onClick={() => {
                  actions.assign.mutate(name, {
                    onSuccess: () => setShowCleaners(false),
                  })
                }}
                type="button"
              >
                {actions.assign.isPending && actions.assign.variables === name ? 'Assigning…' : name}
              </button>
            ))}
          </div>
        ) : null}
        {actions.error ? <p className="action-error">{actions.error}</p> : null}
        {actions.message ? <p className="action-success">{actions.message}</p> : null}
      </section>

      <section>
        <h2 className="flex items-center gap-2 text-emphasis font-semibold text-ink">
          <ClipboardList aria-hidden="true" className="size-5 text-muted" />
          Tasks
        </h2>
        {tasks.length === 0 ? (
          <div className="mt-3">
            <EmptyState>No tasks for this room.</EmptyState>
          </div>
        ) : (
          <ul className="mt-3 space-y-2">
            {tasks.map((task) => (
              <li className="rounded-control border border-border p-3" key={task.id}>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="break-words font-semibold text-ink">{task.title}</p>
                    <p className="mt-1 break-words text-caption text-muted">{task.detail}</p>
                    <p className="mt-2 text-caption font-semibold capitalize text-muted">
                      {task.status} · {task.kind}
                    </p>
                  </div>
                  {task.kind === 'request' && task.status === 'open' ? (
                    <button
                      className="button-secondary shrink-0"
                      disabled={completeTask.isPending && completeTask.variables?.id === task.id}
                      onClick={() => completeTask.mutate(task)}
                      type="button"
                    >
                      {completeTask.isPending && completeTask.variables?.id === task.id
                        ? 'Saving…'
                        : 'Done'}
                    </button>
                  ) : null}
                </div>
              </li>
            ))}
          </ul>
        )}
        {taskError ? <p className="action-error">{taskError}</p> : null}
      </section>

      <section>
        <h2 className="flex items-center gap-2 text-emphasis font-semibold text-ink">
          <StickyNote aria-hidden="true" className="size-5 text-muted" />
          Notes
        </h2>
        {room.notes.length === 0 ? (
          <div className="mt-3">
            <EmptyState>No active notes for this room.</EmptyState>
          </div>
        ) : (
          <ul className="mt-3 space-y-2">
            {room.notes.map((note) => (
              <li className="break-words rounded-control border border-border p-3 text-body text-ink" key={note.id}>
                {note.text}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}

function RoomMainAction({ roomNumber, status }: { roomNumber: string; status: RoomStatus }) {
  const actions = useRoomActions(roomNumber)
  if (status === 'dirty') {
    return (
      <>
        <ConfirmButton
          busy={actions.markCleaned.isPending}
          busyLabel="Saving…"
          confirmLabel="Confirm cleaned"
          label="Mark cleaned"
          onConfirm={() => actions.markCleaned.mutate()}
        />
        {actions.error ? <p className="action-error">{actions.error}</p> : null}
        {actions.message ? <p className="action-success">{actions.message}</p> : null}
      </>
    )
  }
  if (status === 'occupied') {
    return (
      <>
        <ConfirmButton
          busy={actions.checkout.isPending}
          busyLabel="Checking out…"
          confirmLabel="Confirm check out"
          label="Check out"
          onConfirm={() => actions.checkout.mutate()}
        />
        {actions.error ? <p className="action-error">{actions.error}</p> : null}
        {actions.message ? <p className="action-success">{actions.message}</p> : null}
      </>
    )
  }
  return <p className="text-center text-body font-semibold text-ready-text">Room is ready</p>
}

function RoomDetailSkeleton() {
  return (
    <div aria-label="Loading room details" className="animate-pulse space-y-6">
      <div className="h-16 rounded-card bg-border/70" />
      <div className="h-44 rounded-card bg-border/70" />
      <div className="h-28 rounded-card bg-border/70" />
    </div>
  )
}
