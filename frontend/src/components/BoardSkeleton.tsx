export function BoardSkeleton() {
  return (
    <div aria-label="Loading room board" className="animate-pulse space-y-7">
      <div className="grid grid-cols-3 gap-2">
        {[0, 1, 2].map((item) => (
          <div className="h-20 rounded-card bg-border/70" key={item} />
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-3">
        {[0, 1, 2].map((section) => (
          <div className="space-y-3" key={section}>
            <div className="h-7 w-24 rounded-control bg-border/70" />
            {[0, 1].map((card) => (
              <div className="h-44 rounded-card bg-border/70" key={card} />
            ))}
          </div>
        ))}
      </div>
    </div>
  )
}
