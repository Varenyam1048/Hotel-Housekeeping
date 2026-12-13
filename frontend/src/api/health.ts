export type HealthResponse = {
  status: 'ok'
}

export async function getHealth(): Promise<HealthResponse> {
  const response = await fetch('/api/health')

  if (!response.ok) {
    throw new Error('The housekeeping API is unavailable.')
  }

  return response.json() as Promise<HealthResponse>
}
