import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { api, ApiError } from '../api/client'
import { refreshOperationsData } from '../api/queries'

export function useRoomActions(roomNumber: string) {
  const queryClient = useQueryClient()
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const handleError = async (caught: Error) => {
    setMessage(null)
    setError(caught.message)
    if (caught instanceof ApiError && caught.status === 409) {
      await refreshOperationsData(queryClient, roomNumber)
    }
  }

  const handleSuccess = async (successMessage: string) => {
    setError(null)
    setMessage(successMessage)
    await refreshOperationsData(queryClient, roomNumber)
  }

  const checkout = useMutation({
    mutationFn: () => api.checkout(roomNumber),
    onSuccess: () => handleSuccess(`Room ${roomNumber} is checked out and needs cleaning.`),
    onError: handleError,
  })

  const markCleaned = useMutation({
    mutationFn: () => api.markCleaned(roomNumber),
    onSuccess: () => handleSuccess(`Room ${roomNumber} is ready.`),
    onError: handleError,
  })

  const assign = useMutation({
    mutationFn: (cleaner: string) => api.assign(roomNumber, cleaner),
    onSuccess: (_, cleaner) => handleSuccess(`${cleaner} is assigned to room ${roomNumber}.`),
    onError: handleError,
  })

  return { checkout, markCleaned, assign, message, error }
}
