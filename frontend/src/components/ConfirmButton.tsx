import { useEffect, useRef, useState } from 'react'

type ConfirmButtonProps = {
  label: string
  confirmLabel: string
  busyLabel: string
  busy: boolean
  onConfirm: () => void
  className?: string
}

export function ConfirmButton({
  label,
  confirmLabel,
  busyLabel,
  busy,
  onConfirm,
  className = 'button-primary',
}: ConfirmButtonProps) {
  const [armed, setArmed] = useState(false)
  const wrapperRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!armed) return
    const timeout = window.setTimeout(() => setArmed(false), 4_000)
    const handleOutside = (event: PointerEvent) => {
      if (!wrapperRef.current?.contains(event.target as Node)) setArmed(false)
    }
    document.addEventListener('pointerdown', handleOutside)
    return () => {
      window.clearTimeout(timeout)
      document.removeEventListener('pointerdown', handleOutside)
    }
  }, [armed])

  return (
    <div ref={wrapperRef}>
      <button
        className={`${className} w-full`}
        disabled={busy}
        onClick={() => {
          if (armed) {
            setArmed(false)
            onConfirm()
          } else {
            setArmed(true)
          }
        }}
        type="button"
      >
        {busy ? busyLabel : armed ? confirmLabel : label}
      </button>
    </div>
  )
}
