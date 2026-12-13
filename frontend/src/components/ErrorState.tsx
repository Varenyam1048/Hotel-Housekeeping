import { AlertCircle, RotateCw } from 'lucide-react'

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="rounded-card border border-error/25 bg-surface p-5" role="alert">
      <div className="flex items-start gap-3">
        <AlertCircle aria-hidden="true" className="mt-0.5 size-5 shrink-0 text-error" />
        <div>
          <p className="font-semibold text-ink">Could not load this page</p>
          <p className="mt-1 text-body text-muted">{message}</p>
        </div>
      </div>
      <button className="button-secondary mt-4" onClick={onRetry} type="button">
        <RotateCw aria-hidden="true" className="size-4" />
        Retry
      </button>
    </div>
  )
}
