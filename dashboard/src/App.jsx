import { useState, useEffect, useCallback } from 'react'
import Header from './components/Header.jsx'
import Sidebar from './components/Sidebar.jsx'
import Overview from './components/Overview.jsx'
import LiveMap from './components/LiveMap.jsx'
import IncidentFeed from './components/IncidentFeed.jsx'
import SensorPanel from './components/SensorPanel.jsx'
import WorkerStatus from './components/WorkerStatus.jsx'
import AlertBanner from './components/AlertBanner.jsx'
import { useWebSocket } from './hooks/useWebSocket.js'
import {
  getDashboardSummary, getWorkers, getIncidents,
  getSensorReadings, simulateIncident, resolveIncident
} from './services/api.js'

const POLL_MS = 10_000

export default function App() {
  const [view,          setView]          = useState('overview')
  const [summary,       setSummary]       = useState(null)
  const [workers,       setWorkers]       = useState([])
  const [incidents,     setIncidents]     = useState([])
  const [sensorReadings, setSensorReadings] = useState([])
  const [criticalAlert, setCriticalAlert] = useState(null)

  const { events, status, lastEvent } = useWebSocket(200)

  // ── Polling ──────────────────────────────────────────────────────────────────
  const fetchAll = useCallback(async () => {
    try {
      const [sum, wrk, inc, sens] = await Promise.all([
        getDashboardSummary(),
        getWorkers(),
        getIncidents({ limit: 50 }),
        getSensorReadings({ limit: 100 }),
      ])
      setSummary(sum)
      setWorkers(wrk)
      setIncidents(inc)
      setSensorReadings(sens)
    } catch (e) {
      console.warn('API poll failed:', e.message)
    }
  }, [])

  useEffect(() => {
    fetchAll()
    const timer = setInterval(fetchAll, POLL_MS)
    return () => clearInterval(timer)
  }, [fetchAll])

  // ── React to live WS events ───────────────────────────────────────────────
  useEffect(() => {
    if (!lastEvent) return
    const { event_type, payload } = lastEvent

    if (event_type === 'incident' && payload) {
      setIncidents(prev => [{ ...payload, id: payload.id || Date.now() }, ...prev].slice(0, 200))
      if (payload.severity === 'CRITICAL') {
        setCriticalAlert(payload)
      }
    }
    if (event_type === 'sensor' && payload) {
      setSensorReadings(prev => [payload, ...prev].slice(0, 300))
    }
    if (event_type === 'worker_update' && payload) {
      setWorkers(prev => prev.map(w =>
        w.worker_id === payload.worker_id ? { ...w, ...payload } : w
      ))
    }
  }, [lastEvent])

  // ── Manual simulation trigger (for report screenshots & demos) ────────────
  const handleTriggerSimulation = async (type) => {
    try {
      const inc = await simulateIncident(type)
      setIncidents(prev => [inc, ...prev])
      if (inc.severity === 'CRITICAL') {
        setCriticalAlert(inc)
      }
      fetchAll()
    } catch (e) {
      console.error('Failed to trigger simulation:', e)
    }
  }

  // ── Acknowledge & resolve handler ─────────────────────────────────────────
  const handleAcknowledgeAlert = async () => {
    if (criticalAlert && criticalAlert.id) {
      try {
        await resolveIncident(criticalAlert.id)
        setIncidents(prev => prev.map(i => i.id === criticalAlert.id ? { ...i, resolved: true } : i))
      } catch (e) {
        console.warn('Failed to resolve incident:', e)
      }
    }
    setCriticalAlert(null)
  }

  return (
    <div className="flex h-screen overflow-hidden bg-brand-900">
      <Sidebar activeView={view} onNavigate={setView} wsStatus={status} />

      <div className="flex-1 flex flex-col overflow-hidden">
        <Header summary={summary} />

        <main className="flex-1 overflow-auto p-4">
          {view === 'overview'  && (
            <Overview
              summary={summary}
              workers={workers}
              incidents={incidents}
              onNavigate={setView}
              onTriggerSimulation={handleTriggerSimulation}
            />
          )}
          {view === 'map'       && <LiveMap workers={workers} incidents={incidents} />}
          {view === 'incidents' && <IncidentFeed incidents={incidents} wsEvents={events} />}
          {view === 'sensors'   && <SensorPanel readings={sensorReadings} />}
          {view === 'workers'   && <WorkerStatus workers={workers} />}
        </main>
      </div>

      {criticalAlert && (
        <AlertBanner alert={criticalAlert} onDismiss={handleAcknowledgeAlert} />
      )}
    </div>
  )
}
