import { queryOptions, type QueryClient } from '@tanstack/react-query'

import { api } from './client'

export const roomsQuery = queryOptions({
  queryKey: ['rooms'],
  queryFn: api.rooms,
  refetchInterval: 10_000,
})

export const roomQuery = (number: string) =>
  queryOptions({
    queryKey: ['rooms', number],
    queryFn: () => api.room(number),
    refetchInterval: 10_000,
  })

export const cleanersQuery = queryOptions({
  queryKey: ['cleaners'],
  queryFn: api.cleaners,
  staleTime: 5 * 60_000,
})

export const reviewQueueQuery = queryOptions({
  queryKey: ['review-queue'],
  queryFn: api.reviewQueue,
  refetchInterval: 10_000,
})

export async function refreshOperationsData(queryClient: QueryClient, roomNumber?: string) {
  const invalidations = [
    queryClient.invalidateQueries({ queryKey: ['rooms'] }),
    queryClient.invalidateQueries({ queryKey: ['review-queue'] }),
  ]
  if (roomNumber) {
    invalidations.push(queryClient.invalidateQueries({ queryKey: ['rooms', roomNumber] }))
  }
  await Promise.all(invalidations)
}
