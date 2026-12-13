import { useQuery } from '@tanstack/react-query'
import { useLocation, useNavigate, useParams } from 'react-router-dom'

import type { RoomStatus } from '../api/client'
import { cleanersQuery, reviewQueueQuery, roomsQuery } from '../api/queries'
import { BoardSkeleton } from '../components/BoardSkeleton'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { RefreshBanner } from '../components/RefreshBanner'
import { RoomCard } from '../components/RoomCard'
import { RoomDetailSheet } from '../components/RoomDetailSheet'
import { StaffHeader } from '../components/StaffHeader'
import { StatusSummary } from '../components/StatusSummary'

const sections: { status: RoomStatus; title: string; empty: string }[] = [
  { status: 'dirty', title: 'Dirty', empty: 'No rooms need cleaning.' },
  { status: 'ready', title: 'Ready', empty: 'No rooms are ready right now.' },
  { status: 'occupied', title: 'Occupied', empty: 'No rooms are occupied.' },
]

export function BoardPage() {
  const rooms = useQuery(roomsQuery)
  const cleaners = useQuery(cleanersQuery)
  const reviews = useQuery(reviewQueueQuery)
  const { number } = useParams<{ number: string }>()
  const navigate = useNavigate()
  const location = useLocation()

  const counts = {
    dirty: rooms.data?.filter((room) => room.status === 'dirty').length ?? 0,
    ready: rooms.data?.filter((room) => room.status === 'ready').length ?? 0,
    occupied: rooms.data?.filter((room) => room.status === 'occupied').length ?? 0,
  }

  const closeRoom = () => {
    const scrollY = (location.state as { scrollY?: number } | null)?.scrollY
    navigate('/', { replace: true })
    if (scrollY !== undefined) {
      window.requestAnimationFrame(() => window.requestAnimationFrame(() => window.scrollTo(0, scrollY)))
    }
  }

  return (
    <div className="min-h-screen bg-canvas">
      <StaffHeader reviewCount={reviews.data?.length ?? 0} />
      {rooms.isRefetchError && rooms.data ? <RefreshBanner updatedAt={rooms.dataUpdatedAt} /> : null}
      <main className="mx-auto max-w-page px-4 py-6 sm:px-6 sm:py-8">
        {rooms.isPending ? <BoardSkeleton /> : null}
        {rooms.isError && !rooms.data ? (
          <ErrorState message={rooms.error.message} onRetry={() => rooms.refetch()} />
        ) : null}
        {rooms.data ? (
          <>
            <StatusSummary counts={counts} />
            <div className="mt-8 grid items-start gap-8 lg:grid-cols-3 lg:gap-5">
              {sections.map((section) => {
                const sectionRooms = rooms.data
                  .filter((room) => room.status === section.status)
                  .sort((a, b) => {
                    if (a.arriving_today !== b.arriving_today) return a.arriving_today ? -1 : 1
                    return a.number.localeCompare(b.number, undefined, { numeric: true })
                  })
                return (
                  <section className="scroll-mt-24" id={section.status} key={section.status}>
                    <div className="mb-3 flex items-baseline justify-between border-b border-border pb-2">
                      <h2 className="font-display text-title font-semibold text-ink">{section.title}</h2>
                      <span className="text-caption tabular-nums text-muted">{sectionRooms.length} rooms</span>
                    </div>
                    {sectionRooms.length === 0 ? (
                      <EmptyState>{section.empty}</EmptyState>
                    ) : (
                      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-1">
                        {sectionRooms.map((room) => (
                          <RoomCard
                            cleaners={cleaners.data?.cleaners ?? []}
                            key={room.number}
                            onOpen={() =>
                              navigate(`/rooms/${room.number}`, {
                                state: { scrollY: window.scrollY },
                              })
                            }
                            room={room}
                          />
                        ))}
                      </div>
                    )}
                  </section>
                )
              })}
            </div>
          </>
        ) : null}
      </main>
      {number ? (
        <RoomDetailSheet
          cleaners={cleaners.data?.cleaners ?? []}
          onClose={closeRoom}
          roomNumber={number}
        />
      ) : null}
    </div>
  )
}
