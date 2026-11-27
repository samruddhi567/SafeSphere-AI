import { Shield, Wifi, WifiOff } from 'lucide-react'

const SEVERITY_COLOR = {
  CRITICAL: 'text-red-500',
  HIGH:     'text-orange-400',
  MEDIUM:   'text-yellow-400',
  LOW:      'text-green-400',
}

export default function Header({ summary }) {
  const active   = summary?.active_incidents ?? '–'
  const workers  = summary?.total_workers    ?? '–'
  const coAvg    = summary?.avg_co_ppm       ?? '–'
  const status   = summary?.system_status    ?? 'LOADING'

  return (
    <header className="bg-brand-800 border-b border-brand-700 px-6 py-3 flex items-center justify-between">
      {/* Left – brand */}
      <div className="flex items-center gap-3">
        <Shield className="text-brand-500" size={26} />
        <div>
          <h1 className="text-lg font-bold leading-none text-white">SafeSphere AI</h1>
          <p className="text-xs text-slate-400">Industrial Safety Intelligence</p>
        </div>
      </div>

      {/* Center – KPIs */}
      <div className="hidden md:flex items-center gap-8">
        <KPI label="Active Incidents" value={active} color="text-orange-400" />
        <KPI label="Workers Online"   value={workers} color="text-brand-400" />
        <KPI label="Avg CO (ppm)"     value={coAvg}   color="text-purple-400" />
        <KPI
          label="System"
          value={status}
          color={status === 'OPERATIONAL' ? 'text-green-400' : 'text-red-400'}
        />
      </div>

      {/* Right – time */}
      <div className="text-right">
        <p className="text-xs text-slate-400">{new Date().toLocaleDateString('en-IN', { dateStyle: 'medium' })}</p>
        <Clock />
      </div>
    </header>
  )
}

function KPI({ label, value, color }) {
  return (
    <div className="text-center">
      <p className={`text-xl font-bold ${color}`}>{value}</p>
      <p className="text-xs text-slate-400 leading-none mt-0.5">{label}</p>
    </div>
  )
}

function Clock() {
  const [time, setTime] = React.useState(new Date())
  React.useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000)
    return () => clearInterval(t)
  }, [])
  return (
    <p className="text-sm font-mono text-brand-400">
      {time.toLocaleTimeString('en-IN', { hour12: false })}
    </p>
  )
}

// React needed for Clock
import React from 'react'
