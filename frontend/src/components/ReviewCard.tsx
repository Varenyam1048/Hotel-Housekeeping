import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, RotateCw, Trash2, X } from 'lucide-react'
import { useState } from 'react'

import { api, ApiError, type ReviewRequest, type StaffItem } from '../api/client'
import { refreshOperationsData } from '../api/queries'
import { formatAge } from '../lib/format'

type FormMode = 'resolve' | 'dismiss' | null

const blankItem = (): StaffItem => ({ kind: 'task', title: '', detail: '' })

export function ReviewCard({ request }: { request: ReviewRequest }) {
  const queryClient = useQueryClient()
  const [mode, setMode] = useState<FormMode>(null)
  const [items, setItems] = useState<StaffItem[]>([blankItem()])
  const [dismissReason, setDismissReason] = useState('')
  const [error, setError] = useState<string | null>(null)

  const handleError = async (caught: Error) => {
    setError(caught.message)
    if (caught instanceof ApiError && caught.status === 409) {
      await refreshOperationsData(queryClient, request.room_number)
    }
  }
  const handleSuccess = async () => {
    setError(null)
    await refreshOperationsData(queryClient, request.room_number)
  }

  const retry = useMutation({
    mutationFn: () => api.retryReview(request.id),
    onSuccess: handleSuccess,
    onError: handleError,
  })
  const resolve = useMutation({
    mutationFn: () => api.resolveReview(request.id, items),
    onSuccess: handleSuccess,
    onError: handleError,
  })
  const dismiss = useMutation({
    mutationFn: () => api.dismissReview(request.id, dismissReason),
    onSuccess: handleSuccess,
    onError: handleError,
  })

  const updateItem = (index: number, field: keyof StaffItem, value: string) => {
    setItems((current) =>
      current.map((item, itemIndex) => (itemIndex === index ? { ...item, [field]: value } : item)),
    )
  }

  return (
    <article className="rounded-card border border-border bg-surface p-4 sm:p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-display text-title font-semibold tabular-nums text-ink">
            Room {request.room_number}
          </p>
          <p className="text-caption text-muted">Received {formatAge(request.created_at)}</p>
        </div>
        <span className="rounded-full border border-border bg-canvas px-2.5 py-1 text-caption font-semibold text-ink">
          Needs review
        </span>
      </div>

      <blockquote className="mt-5 break-words border-l-2 border-ink pl-4 text-emphasis font-semibold leading-relaxed text-ink">
        “{request.message}”
      </blockquote>
      <div className="mt-4 rounded-control bg-canvas p-3">
        <p className="text-caption font-semibold text-muted">Why it needs a person</p>
        <p className="mt-1 break-words text-body text-ink">
          {request.review_reason ?? 'AI processing did not finish.'}
        </p>
      </div>

      <div className="mt-5 grid gap-2 sm:grid-cols-3">
        <button
          className="button-secondary w-full"
          disabled={retry.isPending}
          onClick={() => retry.mutate()}
          type="button"
        >
          <RotateCw aria-hidden="true" className={`size-4 ${retry.isPending ? 'animate-spin' : ''}`} />
          {retry.isPending ? 'Retrying…' : 'Retry AI'}
        </button>
        <button
          className="button-primary w-full"
          onClick={() => setMode(mode === 'resolve' ? null : 'resolve')}
          type="button"
        >
          {mode === 'resolve' ? <X aria-hidden="true" className="size-4" /> : <Plus aria-hidden="true" className="size-4" />}
          {mode === 'resolve' ? 'Close form' : 'Add task or note'}
        </button>
        <button
          className="button-secondary w-full"
          onClick={() => setMode(mode === 'dismiss' ? null : 'dismiss')}
          type="button"
        >
          {mode === 'dismiss' ? 'Cancel dismiss' : 'Dismiss'}
        </button>
      </div>

      {mode === 'resolve' ? (
        <form
          className="mt-5 space-y-4 border-t border-border pt-5"
          onSubmit={(event) => {
            event.preventDefault()
            resolve.mutate()
          }}
        >
          {items.map((item, index) => (
            <fieldset className="rounded-control border border-border p-3" key={index}>
              <legend className="px-1 text-caption font-semibold text-muted">Item {index + 1}</legend>
              <div className="grid gap-3 sm:grid-cols-[120px_1fr]">
                <label className="field-label">
                  Kind
                  <select
                    className="field-control"
                    onChange={(event) => updateItem(index, 'kind', event.target.value)}
                    value={item.kind}
                  >
                    <option value="task">Task</option>
                    <option value="note">Note</option>
                  </select>
                </label>
                <label className="field-label">
                  Title
                  <input
                    className="field-control"
                    maxLength={200}
                    onChange={(event) => updateItem(index, 'title', event.target.value)}
                    required
                    value={item.title}
                  />
                </label>
              </div>
              <label className="field-label mt-3">
                Detail
                <textarea
                  className="field-control min-h-20 resize-y"
                  maxLength={1000}
                  onChange={(event) => updateItem(index, 'detail', event.target.value)}
                  required
                  value={item.detail}
                />
              </label>
              {items.length > 1 ? (
                <button
                  className="button-text mt-2 text-error"
                  onClick={() => setItems((current) => current.filter((_, itemIndex) => itemIndex !== index))}
                  type="button"
                >
                  <Trash2 aria-hidden="true" className="size-4" />
                  Remove item
                </button>
              ) : null}
            </fieldset>
          ))}
          <button
            className="button-secondary"
            onClick={() => setItems((current) => [...current, blankItem()])}
            type="button"
          >
            <Plus aria-hidden="true" className="size-4" />
            Add another item
          </button>
          <button className="button-primary w-full" disabled={resolve.isPending} type="submit">
            {resolve.isPending ? 'Saving…' : 'Create items and resolve'}
          </button>
        </form>
      ) : null}

      {mode === 'dismiss' ? (
        <form
          className="mt-5 border-t border-border pt-5"
          onSubmit={(event) => {
            event.preventDefault()
            dismiss.mutate()
          }}
        >
          <label className="field-label">
            Reason for dismissing
            <textarea
              className="field-control min-h-20 resize-y"
              maxLength={1000}
              onChange={(event) => setDismissReason(event.target.value)}
              required
              value={dismissReason}
            />
          </label>
          <button className="button-primary mt-3 w-full" disabled={dismiss.isPending} type="submit">
            {dismiss.isPending ? 'Dismissing…' : 'Dismiss request'}
          </button>
        </form>
      ) : null}

      {error ? <p className="action-error">{error}</p> : null}
    </article>
  )
}
