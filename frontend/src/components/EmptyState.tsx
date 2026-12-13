import type { ReactNode } from 'react'

export function EmptyState({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-card border border-dashed border-border bg-surface px-4 py-8 text-center text-body text-muted">
      {children}
    </div>
  )
}
