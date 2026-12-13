import { useMutation, useQuery } from '@tanstack/react-query'
import { CheckCircle2, Send } from 'lucide-react'
import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import { api } from '../api/client'
import { roomsQuery } from '../api/queries'
import { ErrorState } from '../components/ErrorState'
import { RefreshBanner } from '../components/RefreshBanner'

const examples = [
  'Could I have extra towels?',
  'The AC is making a loud noise.',
  'Please skip cleaning today.',
]

export function GuestPage() {
  const rooms = useQuery(roomsQuery)
  const [searchParams, setSearchParams] = useSearchParams()
  const [roomNumber, setRoomNumber] = useState(searchParams.get('room') ?? '')
  const [message, setMessage] = useState('')

  const submit = useMutation({
    mutationFn: () => api.submitGuestRequest(roomNumber, message),
  })

  const selectRoom = (value: string) => {
    setRoomNumber(value)
    setSearchParams(value ? { room: value } : {})
  }

  return (
    <div className="min-h-screen bg-canvas">
      {rooms.isRefetchError && rooms.data ? (
        <RefreshBanner updatedAt={rooms.dataUpdatedAt} />
      ) : null}
      <main className="px-4 py-8 sm:px-6 sm:py-14">
        <div className="mx-auto max-w-guest">
        <header className="mb-7 text-center">
          <p className="text-body font-semibold text-muted">Guest services</p>
          <h1 className="mt-1 font-display text-display font-semibold text-ink">
            What can we help with?
          </h1>
          <p className="mx-auto mt-3 max-w-md text-body leading-relaxed text-muted">
            Send a request to the hotel team. A staff member will review anything that needs a
            closer look.
          </p>
        </header>

        <section className="rounded-card border border-border bg-surface p-5 sm:p-7">
          {rooms.isPending ? <GuestFormSkeleton /> : null}
          {rooms.isError && !rooms.data ? (
            <ErrorState message={rooms.error.message} onRetry={() => rooms.refetch()} />
          ) : null}
          {rooms.data && submit.isSuccess ? (
            <div className="py-6 text-center" role="status">
              <CheckCircle2 aria-hidden="true" className="mx-auto size-10 text-ink" />
              <h2 className="mt-4 font-display text-title font-semibold text-ink">Request sent</h2>
              <p className="mx-auto mt-2 max-w-sm text-body leading-relaxed text-muted">
                {submit.data.message}
              </p>
              <button
                className="button-primary mt-6"
                onClick={() => {
                  submit.reset()
                  setMessage('')
                }}
                type="button"
              >
                Send another
              </button>
            </div>
          ) : null}
          {rooms.data && !submit.isSuccess ? (
            <form
              onSubmit={(event) => {
                event.preventDefault()
                submit.mutate()
              }}
            >
              <label className="field-label">
                Your room
                <select
                  className="field-control"
                  onChange={(event) => selectRoom(event.target.value)}
                  required
                  value={roomNumber}
                >
                  <option value="">Choose your room</option>
                  {[...rooms.data]
                    .sort((a, b) => a.number.localeCompare(b.number, undefined, { numeric: true }))
                    .map((room) => (
                      <option key={room.number} value={room.number}>
                        Room {room.number}
                      </option>
                    ))}
                </select>
              </label>

              <label className="field-label mt-5">
                How can we help?
                <textarea
                  className="field-control min-h-40 resize-y text-emphasis leading-relaxed"
                  maxLength={500}
                  onChange={(event) => setMessage(event.target.value)}
                  placeholder="Tell us exactly what you need"
                  required
                  value={message}
                />
              </label>
              <p className="mt-1 text-right text-caption tabular-nums text-muted">
                {message.length}/500
              </p>

              <div className="mt-4">
                <p className="text-caption font-semibold text-muted">Examples</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {examples.map((example) => (
                    <button
                      className="min-h-11 rounded-full border border-border px-3 py-2 text-left text-caption font-semibold text-ink hover:border-ink/35 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink"
                      key={example}
                      onClick={() => setMessage(example)}
                      type="button"
                    >
                      {example}
                    </button>
                  ))}
                </div>
              </div>

              <button
                className="button-primary mt-6 w-full"
                disabled={submit.isPending}
                type="submit"
              >
                <Send aria-hidden="true" className="size-4" />
                {submit.isPending ? 'Sending…' : 'Send request'}
              </button>
              {submit.isError ? <p className="action-error">{submit.error.message}</p> : null}
            </form>
          ) : null}
        </section>
        <p className="mt-5 text-center text-caption text-muted">
          For emergencies, contact the front desk directly.
        </p>
        </div>
      </main>
    </div>
  )
}

function GuestFormSkeleton() {
  return (
    <div aria-label="Loading guest request form" className="animate-pulse space-y-5">
      <div className="h-14 rounded-control bg-border/70" />
      <div className="h-40 rounded-control bg-border/70" />
      <div className="h-12 rounded-control bg-border/70" />
    </div>
  )
}
