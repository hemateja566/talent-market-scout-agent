const API_BASE = import.meta.env.VITE_API_BASE || "/api"

export async function startSearch(body: any) {
  const res = await fetch(`${API_BASE}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function resumeSearch(runId: string, answers: Record<string, string>) {
  const res = await fetch(`${API_BASE}/search/${runId}/resume`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answers }),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function getStatus(runId: string) {
  const res = await fetch(`${API_BASE}/search/${runId}/status`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function getReport(runId: string) {
  const res = await fetch(`${API_BASE}/search/${runId}/report`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}
