import { ClipboardCheck, ExternalLink } from 'lucide-react'
import { Link } from 'react-router-dom'

import { formatToday } from '../lib/format'

export function StaffHeader({ reviewCount }: { reviewCount: number }) {
  return (
    <header className="sticky top-0 z-30 border-b border-border bg-canvas">
      <div className="mx-auto flex min-h-16 max-w-page items-center justify-between gap-1 px-4 sm:gap-3 sm:px-6">
        <div className="min-w-0">
          <Link className="font-display text-emphasis font-semibold text-ink sm:text-title" to="/">
            Housekeeping
          </Link>
          <p className="text-caption text-muted">{formatToday()}</p>
        </div>
        <nav aria-label="Primary" className="flex items-center gap-1 sm:gap-2">
          <Link className="header-link gap-1 px-1.5 sm:gap-2 sm:px-3" to="/review">
            <ClipboardCheck aria-hidden="true" className="size-4" />
            <span>Review</span>
            {reviewCount > 0 ? (
              <span className="min-w-5 rounded-full bg-ink px-1.5 py-0.5 text-center text-caption font-semibold text-surface">
                {reviewCount}
              </span>
            ) : null}
          </Link>
          <Link className="header-link gap-1 px-1.5 sm:gap-2 sm:px-3" to="/guest?room=101">
            <span className="hidden sm:inline">Guest page</span>
            <span className="sm:hidden">Guest</span>
            <ExternalLink aria-hidden="true" className="size-3.5" />
          </Link>
        </nav>
      </div>
    </header>
  )
}
