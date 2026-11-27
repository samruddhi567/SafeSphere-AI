import axios from 'axios'

const BASE = '/api'

const api = axios.create({ baseURL: BASE, timeout: 10_000 })

// ── Incidents ─────────────────────────────────────────────────────────────────
export const getIncidents = (params = {}) =>
  api.get('/incidents', { params }).then(r => r.data)

export const resolveIncident = (id) =>
  api.patch(`/incidents/${id}/resolve`).then(r => r.data)

export const simulateIncident = (type = 'FALLEN_WORKER') =>
  api.post(`/incidents/simulate?type=${type}`).then(r => r.data)

// ── Workers ───────────────────────────────────────────────────────────────────
export const getWorkers = () =>
  api.get('/workers').then(r => r.data)

export const updateWorker = (id, data) =>
  api.patch(`/workers/${id}`, data).then(r => r.data)

// ── Sensors ───────────────────────────────────────────────────────────────────
export const getSensorReadings = (params = {}) =>
  api.get('/sensors', { params }).then(r => r.data)

// ── Dashboard ─────────────────────────────────────────────────────────────────
export const getDashboardSummary = () =>
  api.get('/dashboard/summary').then(r => r.data)
