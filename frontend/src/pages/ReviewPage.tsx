import { useQuery } from '@tanstack/react-query'

import { reviewQueueQuery } from '../api/queries'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { RefreshBanner } from '../components/RefreshBanner'
import { ReviewCard } from '../components/ReviewCard'
import { StaffHeader } from '../components/StaffHeader'

export function ReviewPage() {
  const reviews = useQuery(reviewQueueQuery)

  return (
    <div className="min-h-screen bg-canvas">
      <StaffHeader reviewCount={reviews.data?.length ?? 0} />
      {reviews.isRefetchError && reviews.data ? (
        <RefreshBanner updatedAt={reviews.dataUpdatedAt} />
      ) : null}
      <main className="mx-auto max-w-content px-4 py-7 sm:px-6 sm:py-10">
        <div className="mb-6">
          <h1 className="font-display text-display font-semibold text-ink">Review queue</h1>
          <p className="mt-1 text-body text-muted">
            Requests that need a person’s judgment, oldest first.
          </p>
        </div>

        {reviews.isPending ? <ReviewSkeleton /> : null}
        {reviews.isError && !reviews.data ? (
          <ErrorState message={reviews.error.message} onRetry={() => reviews.refetch()} />
        ) : null}
        {reviews.data?.length === 0 ? (
          <EmptyState>
            Nothing to review. Guest requests that need a person will appear here.
          </EmptyState>
        ) : null}
        {reviews.data ? (
          <div className="space-y-4">
            {reviews.data.map((request) => (
              <ReviewCard key={request.id} request={request} />
            ))}
          </div>
        ) : null}
      </main>
    </div>
  )
}

function ReviewSkeleton() {
  return (
    <div aria-label="Loading review queue" className="animate-pulse space-y-4">
      {[0, 1].map((item) => (
        <div className="h-72 rounded-card bg-border/70" key={item} />
      ))}
    </div>
  )
}
