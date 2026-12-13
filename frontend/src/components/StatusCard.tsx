import { CircleCheck, CircleX, LoaderCircle } from 'lucide-react'

type StatusCardProps = {
  isPending: boolean
  isError: boolean
}

export function StatusCard({ isPending, isError }: StatusCardProps) {
  if (isPending) {
    return (
      <div className="flex items-center gap-3 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
        <LoaderCircle aria-hidden="true" className="size-6 animate-spin text-slate-500" />
        <p className="font-medium text-slate-700">Checking the API…</p>
      </div>
    )
  }

  if (isError) {
    return (
      <div className="flex items-center gap-3 rounded-2xl bg-red-50 p-5 ring-1 ring-red-200">
        <CircleX aria-hidden="true" className="size-6 text-red-600" />
        <p className="font-medium text-red-800">API unavailable</p>
      </div>
    )
  }

  return (
    <div className="flex items-center gap-3 rounded-2xl bg-emerald-50 p-5 ring-1 ring-emerald-200">
      <CircleCheck aria-hidden="true" className="size-6 text-emerald-600" />
      <p className="font-medium text-emerald-800">API connected</p>
    </div>
  )
}
