import { useState, useEffect, useCallback, useRef } from 'react'
import Header from './components/Header.jsx'
import Sidebar from './components/Sidebar.jsx'
import Overview from './components/Overview.jsx'
import LiveMap from './components/LiveMap.jsx'
import IncidentFeed from './components/IncidentFeed.jsx'
import SensorPanel from './components/SensorPanel.jsx'
import WorkerStatus from './components/WorkerStatus.jsx'
import AlertBanner from './components/AlertBanner.jsx'
import AICopilot from './components/AICopilot.jsx'
import { playCriticalSiren } from './utils/soundAlert.js'
import { exportShiftSafetyReport } from './utils/exportReport.js'
import { useWebSocket } from './hooks/useWebSocket.js'
import {
  getDashboardSummary, getWorkers, getIncidents,
  getSensorReadings, simulateIncident, resolveIncident,
} from './services/api.js'
import {
  DEFAULT_SUMMARY, DEFAULT_WORKERS, DEFAULT_INCIDENTS, DEFAULT_SENSORS,
} from './services/mockData.js'

const POLL_MS    = 10_000   // Backend poll interval
const SIM_MS     = 6_000    // Client-side simulation tick (when backend offline)

// ── Simulation presets (client-side, runs on Vercel without backend) ───────────
const INCIDENT_POOL = [
  {
    type: 'FALLEN_WORKER', severity: 'CRITICAL', camera_id: 'CAM02', worker_id: 'W004',
    description: 'CRITICAL: Worker Deepak Verma fallen posture detected in Zone-B. Zero mobility and elevated pulse (185 bpm).',
    ai_recommendation: 'OSHA 1910.151 Standard: 1. Deploy on-site medical team with cervical collar. 2. Verify worker airway and pulse. 3. Halt crane activity within 25m perimeter.',
  },
  {
    type: 'PPE_VIOLATION', severity: 'HIGH', camera_id: 'CAM01', worker_id: 'W002',
    description: 'HIGH: Worker Amit Singh missing mandatory hard hat and safety vest in active crane operating zone.',
    ai_recommendation: 'OSHA 1910.135 Head Protection Directive: 1. Alert Zone-A safety supervisor. 2. Trigger wearable vibration beacon. 3. Restrict entry to heavy-equipment staging area.',
  },
  {
    type: 'GAS_LEAK', severity: 'HIGH', sensor_id: 'GAS03',
    description: 'HIGH: H₂S concentration 28.4 ppm detected in Zone-C chemical storage (OSHA PEL: 20 ppm).',
    ai_recommendation: 'OSHA 1910.120 HAZWOPER: 1. Evacuate Zone-C immediately. 2. Activate emergency ventilation scrubbers. 3. SCBA required for entry.',
  },
  {
    type: 'CARDIAC_DISTRESS', severity: 'HIGH', worker_id: 'W006',
    description: 'HIGH: Worker Manoj Tiwari sustained heart rate 142 bpm with SpO₂ at 91.5% in chemical area.',
    ai_recommendation: 'OSHA Heat Stress Protocol: 1. Direct worker to Zone-C cooling station. 2. Administer oral hydration. 3. Alert site nurse.',
  },
  {
    type: 'SENSOR_ANOMALY', severity: 'MEDIUM', sensor_id: 'GAS06',
    description: 'MEDIUM: XGBoost model (AUC 0.9976, trained on UCI 13,910 samples) flagged sensor GAS06 drift anomaly (score: 94%).',
    ai_recommendation: 'Sensor Integrity Protocol: 1. Mark GAS06 uncalibrated. 2. Cross-validate with adjacent sensors GAS05 and GAS07.',
  },
]

function makeSimulatedSensor() {
  const sensors = ['GAS01','GAS02','GAS03','GAS04','GAS05','GAS06','GAS07']
  const sid = sensors[Math.floor(Math.random() * sensors.length)]
  const isAnom = Math.random() < 0.12
  return {
    sensor_id:     sid,
    co_ppm:        isAnom ? +(60 + Math.random()*60).toFixed(1) : +(8 + Math.random()*20).toFixed(1),
    h2s_ppm:       isAnom ? +(18 + Math.random()*20).toFixed(1) : +(1 + Math.random()*6).toFixed(1),
    ch4_fraction:  isAnom ? +(1.2 + Math.random()*2).toFixed(3) : +(0.05 + Math.random()*0.1).toFixed(3),
    temperature_c: isAnom ? +(58 + Math.random()*30).toFixed(1) : +(26 + Math.random()*12).toFixed(1),
    humidity_pct:  +(42 + Math.random()*30).toFixed(1),
    is_anomaly:    isAnom,
    anomaly_score: isAnom ? +(0.78 + Math.random()*0.2).toFixed(4) : +(0.02 + Math.random()*0.15).toFixed(4),
    timestamp:     new Date().toISOString(),
  }
}

export default function App() {
  const [view,           setView]          = useState('overview')
  const [summary,        setSummary]       = useState(DEFAULT_SUMMARY)
  const [workers,        setWorkers]       = useState(DEFAULT_WORKERS)
  const [incidents,      setIncidents]     = useState(DEFAULT_INCIDENTS)
  const [sensorReadings, setSensorReadings] = useState(DEFAULT_SENSORS)
  const [criticalAlert,  setCriticalAlert] = useState(null)
  const [backendOnline,  setBackendOnline] = useState(false)
  const [soundEnabled,   setSoundEnabled]  = useState(true)

  const { events, status, lastEvent } = useWebSocket(200)
  const simTickRef = useRef(null)

  // ── Backend polling ────────────────────────────────────────────────────────
  const fetchAll = useCallback(async () => {
    try {
      const [sum, wrk, inc, sens] = await Promise.all([
        getDashboardSummary(),
        getWorkers(),
        getIncidents({ limit: 100 }),
        getSensorReadings({ limit: 200 }),
      ])
      if (sum)                setSummary(sum)
      if (wrk?.length)        setWorkers(wrk)
      if (inc?.length)        setIncidents(inc)
      if (sens?.length)       setSensorReadings(sens)
      setBackendOnline(true)
    } catch {
      setBackendOnline(false)
      // keep existing demo data — no blank screen
    }
  }, [])

  useEffect(() => {
    fetchAll()
    const t = setInterval(fetchAll, POLL_MS)
    return () => clearInterval(t)
  }, [fetchAll])

  // ── Client-side live simulation (runs always, enriches data on Vercel) ─────
  useEffect(() => {
    if (backendOnline) return   // backend WebSocket handles this

    let incidentTimer = 0
    simTickRef.current = setInterval(() => {
      // Always generate sensor readings
      const reading = makeSimulatedSensor()
      setSensorReadings(prev => [reading, ...prev].slice(0, 300))

      // Occasionally generate incidents (every ~5 ticks)
      incidentTimer++
      if (incidentTimer % 5 === 0) {
        const preset = INCIDENT_POOL[Math.floor(Math.random() * INCIDENT_POOL.length)]
        const inc = { ...preset, id: Date.now(), resolved: false, timestamp: new Date().toISOString() }
        setIncidents(prev => [inc, ...prev].slice(0, 200))
        if (inc.severity === 'CRITICAL') setCriticalAlert(inc)
        // Update summary
        setSummary(prev => ({
          ...prev,
          active_incidents: (prev.active_incidents || 0) + 1,
        }))
      }
    }, SIM_MS)

    return () => clearInterval(simTickRef.current)
  }, [backendOnline])

  // ── WebSocket live events (when backend is running) ────────────────────────
  useEffect(() => {
    if (!lastEvent) return
    const { event_type, payload } = lastEvent
    if (event_type === 'incident' && payload) {
      setIncidents(prev => [{ ...payload, id: payload.id || Date.now() }, ...prev].slice(0, 200))
      if (payload.severity === 'CRITICAL') setCriticalAlert(payload)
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

  // ── Manual simulation trigger ──────────────────────────────────────────────
  const handleTriggerSimulation = useCallback(async (type) => {
    try {
      const inc = await simulateIncident(type)
      setIncidents(prev => [inc, ...prev])
      if (inc.severity === 'CRITICAL') setCriticalAlert(inc)
      fetchAll()
    } catch {
      // Client-side fallback
      const preset = INCIDENT_POOL.find(p => p.type === type) ?? INCIDENT_POOL[0]
      const inc = { ...preset, id: Date.now(), resolved: false, timestamp: new Date().toISOString() }
      setIncidents(prev => [inc, ...prev])
      if (inc.severity === 'CRITICAL') setCriticalAlert(inc)
    }
  }, [fetchAll])

  // ── Trigger siren when critical alert becomes active ───────────────────────
  useEffect(() => {
    if (criticalAlert && soundEnabled) {
      playCriticalSiren()
    }
  }, [criticalAlert, soundEnabled])

  // ── Acknowledge & resolve ──────────────────────────────────────────────────
  const handleAcknowledgeAlert = useCallback(async () => {
    if (criticalAlert?.id) {
      try {
        await resolveIncident(criticalAlert.id)
        setIncidents(prev => prev.map(i =>
          i.id === criticalAlert.id ? { ...i, resolved: true } : i
        ))
      } catch { /* ignore if backend offline */ }
    }
    setCriticalAlert(null)
  }, [criticalAlert])

  return (
    <div className="flex h-screen overflow-hidden bg-brand-900">
      <Sidebar activeView={view} onNavigate={setView} wsStatus={status} backendOnline={backendOnline} />

      <div className="flex-1 flex flex-col overflow-hidden">
        <Header
          summary={summary}
          backendOnline={backendOnline}
          soundEnabled={soundEnabled}
          onToggleSound={() => setSoundEnabled(s => !s)}
          onExportReport={() => exportShiftSafetyReport({ summary, workers, incidents, sensorReadings })}
        />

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
          {view === 'copilot'   && <AICopilot />}
        </main>
      </div>

      {criticalAlert && (
        <AlertBanner alert={criticalAlert} onDismiss={handleAcknowledgeAlert} />
      )}
    </div>
  )
}
