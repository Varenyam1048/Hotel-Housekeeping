export type RoomStatus = 'occupied' | 'dirty' | 'ready'
export type TaskStatus = 'open' | 'done' | 'cancelled'
export type TaskKind = 'cleaning' | 'request'
export type TaskSource = 'system' | 'guest' | 'staff'
export type ReviewStatus = 'pending' | 'processed' | 'needs_review' | 'resolved' | 'dismissed'

export type Task = {
  id: number
  room_number: string
  kind: TaskKind
  title: string
  detail: string
  status: TaskStatus
  assignee: string | null
  source: TaskSource
  request_id: number | null
  created_at: string
  completed_at: string | null
  cancel_reason: string | null
}

export type Note = {
  id: number
  room_number: string
  text: string
  active: boolean
  request_id: number | null
  created_at: string
}

export type RoomSummary = {
  number: string
  status: RoomStatus
  guest_name: string | null
  arrival_date: string | null
  last_booking_at: string | null
  open_task_count: number
  assignee: string | null
  note_count: number
  arriving_today: boolean
}

export type RoomDetail = Pick<
  RoomSummary,
  'number' | 'status' | 'guest_name' | 'arrival_date' | 'last_booking_at'
> & {
  tasks: Task[]
  notes: Note[]
}

export type ReviewRequest = {
  id: number
  room_number: string
  message: string
  status: ReviewStatus
  review_reason: string | null
  created_at: string
  updated_at: string
}

export type StaffItem = {
  kind: 'task' | 'note'
  title: string
  detail: string
}

type ErrorResponse = {
  error?: {
    code?: string
    message?: string
  }
}

export class ApiError extends Error {
  status: number
  code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  })

  if (!response.ok) {
    let body: ErrorResponse = {}
    try {
      body = (await response.json()) as ErrorResponse
    } catch {
      // The fallback below keeps non-JSON server failures understandable.
    }
    throw new ApiError(
      response.status,
      body.error?.code ?? 'request_failed',
      body.error?.message ?? 'The request could not be completed.',
    )
  }

  return response.json() as Promise<T>
}

export const api = {
  rooms: () => request<RoomSummary[]>('/rooms'),
  room: (number: string) => request<RoomDetail>(`/rooms/${number}`),
  cleaners: () => request<{ cleaners: string[] }>('/cleaners'),
  reviewQueue: () => request<ReviewRequest[]>('/review-queue'),
  checkout: (number: string) =>
    request<RoomDetail>(`/rooms/${number}/checkout`, { method: 'POST' }),
  assign: (number: string, cleaner: string) =>
    request<Task>(`/rooms/${number}/assign`, {
      method: 'POST',
      body: JSON.stringify({ cleaner }),
    }),
  markCleaned: (number: string) =>
    request<Task>(`/rooms/${number}/mark-cleaned`, { method: 'POST' }),
  completeTask: (id: number) => request<Task>(`/tasks/${id}/complete`, { method: 'POST' }),
  submitGuestRequest: (roomNumber: string, message: string) =>
    request<{ request_id: number; message: string }>('/guest-requests', {
      method: 'POST',
      body: JSON.stringify({ room_number: roomNumber, message }),
    }),
  retryReview: (id: number) =>
    request<ReviewRequest>(`/review-queue/${id}/retry`, { method: 'POST' }),
  resolveReview: (id: number, items: StaffItem[]) =>
    request<ReviewRequest>(`/review-queue/${id}/resolve`, {
      method: 'POST',
      body: JSON.stringify({ items }),
    }),
  dismissReview: (id: number, reason: string) =>
    request<ReviewRequest>(`/review-queue/${id}/dismiss`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),
}
