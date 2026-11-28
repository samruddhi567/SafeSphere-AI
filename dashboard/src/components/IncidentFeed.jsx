import { useState, useEffect } from 'react'
import { Bell, CheckCircle, AlertTriangle, AlertOctagon, Info } from 'lucide-react'
import { resolveIncident } from '../services/api.js'

const SEVERITY_CONFIG = {
  CRITICAL: { icon: AlertOctagon,  color: 'text-red-500',    bg: 'bg-red-500/10 border-red-500/30',    badge: 'badge-critical' },
  HIGH:     { icon: AlertTriangle, color: 'text-orange-400', bg: 'bg-orange-400/10 border-orange-400/30', badge: 'badge-high' },
  MEDIUM:   { icon: AlertTriangle, color: 'text-yellow-400', bg: 'bg-yellow-400/10 border-yellow-400/30', badge: 'badge-medium' },
  LOW:      { icon: Info,          color: 'text-green-400',  bg: 'bg-green-400/10 border-green-400/30',  badge: 'badge-low' },
}

function IncidentCard({ incident, onResolve }) {
  const cfg  = SEVERITY_CONFIG[incident.severity] ?? SEVERITY_CONFIG.LOW
  const Icon = cfg.icon

  return (
    <div className={`border rounded-lg p-3 flex items-start gap-3 transition-all ${cfg.bg}`}>
      <Icon size={18} className={`mt-0.5 flex-shrink-0 ${cfg.color}`} />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <span className={cfg.badge}>{incident.severity}</span>
          <span className="text-xs font-semibold text-slate-300">{incident.type?.replace(/_/g, ' ')}</span>
          {incident.camera_id && <span className="text-xs text-slate-500">{incident.camera_id}</span>}
          {incident.sensor_id && <span className="text-xs text-slate-500">{incident.sensor_id}</span>}
        </div>
        <p className="text-sm text-slate-300 mt-1 truncate">{incident.description}</p>
        {incident.ai_recommendation && (
          <details className="mt-2">
            <summary className="text-xs text-brand-400 cursor-pointer hover:underline">AI Recommendation</summary>
            <pre className="text-xs text-slate-300 mt-1 whitespace-pre-wrap font-sans">{incident.ai_recommendation}</pre>
          </details>
        )}
        <p className="text-xs text-slate-500 mt-1">
          {incident.timestamp
            ? (isNaN(Date.parse(incident.timestamp))
                ? incident.timestamp
                : new Date(incident.timestamp).toLocaleTimeString())
            : 'just now'}
        </p>
      </div>
      {incident.id && !incident.resolved && (
        <button
          onClick={() => onResolve(incident.id)}
          className="flex-shrink-0 text-xs text-green-400 hover:text-green-300 flex items-center gap-1"
          title="Mark resolved"
        >
          <CheckCircle size={14} />
        </button>
      )}
    </div>
  )
}

export default function IncidentFeed({ incidents, wsEvents }) {
  const [filter, setFilter] = useState('ALL')
  const [list,   setList]   = useState(incidents)

  useEffect(() => setList(incidents), [incidents])

  // Merge in live WS incident events
  useEffect(() => {
    const livIncidents = wsEvents
      .filter(e => e.event_type === 'incident' && e.payload)
      .map(e => ({ ...e.payload, id: null }))
    if (livIncidents.length) {
      setList(prev => [...livIncidents, ...prev].slice(0, 200))
    }
  }, [wsEvents])

  const handleResolve = async (id) => {
    try {
      await resolveIncident(id)
      setList(prev => prev.map(i => i.id === id ? { ...i, resolved: true } : i))
    } catch { /* ignore */ }
  }

  const filtered = filter === 'ALL'
    ? list
    : list.filter(i => i.severity === filter)

  const counts = ['CRITICAL','HIGH','MEDIUM','LOW'].reduce((acc, s) => {
    acc[s] = list.filter(i => i.severity === s).length
    return acc
  }, {})

  return (
    <div className="flex flex-col h-full gap-4">
      {/* Filter tabs */}
      <div className="flex items-center gap-2 flex-wrap">
        {['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(s => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors
              ${filter === s ? 'bg-brand-500 text-white' : 'bg-brand-700 text-slate-300 hover:bg-brand-600'}`}
          >
            {s} {s !== 'ALL' && counts[s] ? `(${counts[s]})` : ''}
          </button>
        ))}
        <span className="ml-auto text-xs text-slate-400">{filtered.length} incidents</span>
      </div>

      {/* Feed */}
      <div className="flex-1 overflow-y-auto space-y-2 pr-1">
        {filtered.length === 0 ? (
          <div className="text-center text-slate-500 mt-16">
            <Bell size={32} className="mx-auto mb-2 opacity-30" />
            <p className="text-sm">No incidents to display</p>
          </div>
        ) : (
          filtered.map((inc, i) => (
            <IncidentCard key={inc.id ?? i} incident={inc} onResolve={handleResolve} />
          ))
        )}
      </div>
    </div>
  )
}
