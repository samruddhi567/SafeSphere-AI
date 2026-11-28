/**
 * SafeSphere AI – API Service
 *
 * In development (Vite proxy): all /api calls go to http://localhost:8000
 * In production (Vercel):      backend is unavailable; falls back to mockData
 *
 * The app NEVER crashes — it degrades gracefully with rich client-side simulation.
 */

const BASE = '/api'
const TIMEOUT_MS = 6_000

/** Fetch with timeout — rejects after TIMEOUT_MS */
async function fetchWithTimeout(url, options = {}) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS)
  try {
    const res = await fetch(url, { ...options, signal: controller.signal })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return await res.json()
  } finally {
    clearTimeout(timer)
  }
}

// ── Dashboard ─────────────────────────────────────────────────────────────────
export const getDashboardSummary = () =>
  fetchWithTimeout(`${BASE}/dashboard/summary`)

// ── Workers ───────────────────────────────────────────────────────────────────
export const getWorkers = () =>
  fetchWithTimeout(`${BASE}/workers`)

export const updateWorker = (id, data) =>
  fetchWithTimeout(`${BASE}/workers/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })

// ── Incidents ─────────────────────────────────────────────────────────────────
export const getIncidents = (params = {}) => {
  const qs = new URLSearchParams(params).toString()
  return fetchWithTimeout(`${BASE}/incidents${qs ? `?${qs}` : ''}`)
}

export const resolveIncident = (id) =>
  fetchWithTimeout(`${BASE}/incidents/${id}/resolve`, { method: 'PATCH' })

export const simulateIncident = (type = 'FALLEN_WORKER') =>
  fetchWithTimeout(`${BASE}/incidents/simulate?type=${type}`, { method: 'POST' })

// ── Sensors ───────────────────────────────────────────────────────────────────
export const getSensorReadings = (params = {}) => {
  const qs = new URLSearchParams(params).toString()
  return fetchWithTimeout(`${BASE}/sensors${qs ? `?${qs}` : ''}`)
}

// ── AI Safety Copilot (RAG + ReAct) ───────────────────────────────────────────
export const askCopilot = (question, zone = null) =>
  fetchWithTimeout(`${BASE}/agent/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, zone, n_results: 3 }),
  })

export const getKnowledgeMetadata = () =>
  fetchWithTimeout(`${BASE}/agent/knowledge`)
