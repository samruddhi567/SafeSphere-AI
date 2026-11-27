import { useEffect, useRef } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'

const CENTER = [28.510, 77.215]
const ZONE_COLORS = { 'Zone-A': '#0ea5e9', 'Zone-B': '#a855f7', 'Zone-C': '#22c55e', 'Zone-D': '#f59e0b' }

function WorkerMarker({ worker }) {
  const color  = worker.has_helmet && worker.has_vest ? '#22c55e' : '#ef4444'
  const radius = worker.risk_score > 0.7 ? 10 : 7

  return (
    <CircleMarker
      center={[worker.latitude, worker.longitude]}
      radius={radius}
      pathOptions={{ fillColor: color, color: '#fff', weight: 1.5, fillOpacity: 0.9 }}
    >
      <Popup className="safesphere-popup">
        <div className="text-xs space-y-1 min-w-[160px]">
          <p className="font-bold text-sm">{worker.name || worker.worker_id}</p>
          <p>Zone: <strong>{worker.zone}</strong></p>
          <p>HR: <strong>{worker.heart_rate} bpm</strong></p>
          <p>SpO₂: <strong>{worker.spo2}%</strong></p>
          <p>Helmet: <strong className={worker.has_helmet ? 'text-green-600' : 'text-red-600'}>{worker.has_helmet ? '✓' : '✗'}</strong></p>
          <p>Vest: <strong className={worker.has_vest ? 'text-green-600' : 'text-red-600'}>{worker.has_vest ? '✓' : '✗'}</strong></p>
          <p>Risk: <strong>{(worker.risk_score * 100).toFixed(0)}%</strong></p>
        </div>
      </Popup>
    </CircleMarker>
  )
}

function IncidentMarker({ incident }) {
  return (
    <CircleMarker
      center={[28.510 + Math.random() * 0.01, 77.215 + Math.random() * 0.01]}
      radius={6}
      pathOptions={{ fillColor: '#f59e0b', color: '#fff', weight: 1, fillOpacity: 0.8 }}
    >
      <Popup>
        <div className="text-xs">
          <p className="font-bold">{incident.type}</p>
          <p>{incident.description}</p>
        </div>
      </Popup>
    </CircleMarker>
  )
}

export default function LiveMap({ workers, incidents }) {
  return (
    <div className="h-full flex flex-col gap-4">
      {/* Legend */}
      <div className="flex items-center gap-4 text-xs text-slate-400 flex-wrap">
        <LegendItem color="#22c55e" label="Worker – compliant" />
        <LegendItem color="#ef4444" label="Worker – violation" />
        <LegendItem color="#f59e0b" label="Incident" />
        {Object.entries(ZONE_COLORS).map(([z, c]) => (
          <LegendItem key={z} color={c} label={z} />
        ))}
      </div>

      {/* Map */}
      <div className="flex-1 rounded-xl overflow-hidden border border-brand-700 min-h-[400px]">
        <MapContainer center={CENTER} zoom={14} style={{ height: '100%', width: '100%' }}>
          <TileLayer
            attribution='&copy; OpenStreetMap'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {workers.map(w => <WorkerMarker key={w.worker_id} worker={w} />)}
          {incidents.slice(0, 10).filter(i => i.severity === 'CRITICAL' || i.severity === 'HIGH').map((inc, i) => (
            <IncidentMarker key={i} incident={inc} />
          ))}
        </MapContainer>
      </div>

      {/* Worker count strip */}
      <div className="grid grid-cols-4 gap-3">
        {Object.entries(ZONE_COLORS).map(([zone, color]) => {
          const count = workers.filter(w => w.zone === zone).length
          return (
            <div key={zone} className="card text-center" style={{ borderColor: color }}>
              <p className="text-lg font-bold" style={{ color }}>{count}</p>
              <p className="text-xs text-slate-400">{zone}</p>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function LegendItem({ color, label }) {
  return (
    <span className="flex items-center gap-1">
      <span className="inline-block w-3 h-3 rounded-full" style={{ background: color }} />
      {label}
    </span>
  )
}
