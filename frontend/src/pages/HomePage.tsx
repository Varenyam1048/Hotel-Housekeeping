import { useQuery } from '@tanstack/react-query'

import { getHealth } from '../api/health'
import { StatusCard } from '../components/StatusCard'

export function HomePage() {
  const healthQuery = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    retry: false,
  })

  return (
    <main className="mx-auto min-h-screen max-w-md px-5 py-12">
      <p className="text-sm font-semibold uppercase tracking-wider text-blue-700">Housekeeping</p>
      <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">Room board</h1>
      <p className="mb-8 mt-3 text-slate-600">The room board will appear here in the next phase.</p>
      <StatusCard isPending={healthQuery.isPending} isError={healthQuery.isError} />
    </main>
  )
}
