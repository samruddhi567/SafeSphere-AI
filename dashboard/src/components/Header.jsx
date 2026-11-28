import React from 'react'
import { Shield, Wifi, WifiOff, Volume2, VolumeX, Download } from 'lucide-react'

export default function Header({ summary, backendOnline, soundEnabled, onToggleSound, onExportReport }) {
  const active  = summary?.active_incidents ?? '–'
  const workers = summary?.total_workers    ?? '–'
  const coAvg   = typeof summary?.avg_co_ppm === 'number'
    ? summary.avg_co_ppm.toFixed(1) : (summary?.avg_co_ppm ?? '–')
  const status  = summary?.system_status ?? 'OPERATIONAL'

  return (
    <header className="bg-brand-800 border-b border-brand-700 px-6 py-3 flex items-center justify-between gap-4">
      {/* Brand */}
      <div className="flex items-center gap-3 shrink-0">
        <Shield className="text-brand-500" size={26} />
        <div>
          <h1 className="text-lg font-bold leading-none text-white">SafeSphere AI</h1>
          <p className="text-xs text-slate-400">Industrial Safety Intelligence</p>
        </div>
      </div>

      {/* KPIs */}
      <div className="hidden md:flex items-center gap-6 lg:gap-10">
        <KPI label="Active Incidents" value={active}  color="text-orange-400" />
        <KPI label="Workers Online"   value={workers} color="text-brand-400"  />
        <KPI label="Avg CO (ppm)"     value={coAvg}   color="text-purple-400" />
        <KPI label="System"           value={status}
          color={status === 'OPERATIONAL' ? 'text-green-400' : 'text-red-400'} />
      </div>

      {/* Right: export + sound + backend badge + clock */}
      <div className="flex items-center gap-3 shrink-0">
        <button
          onClick={onExportReport}
          className="flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg bg-brand-700 hover:bg-brand-600 text-slate-200 border border-brand-600 transition"
          title="Download Shift Safety Audit Report (CSV)"
        >
          <Download size={13} />
          <span className="hidden lg:inline">Export Report</span>
        </button>

        <button
          onClick={onToggleSound}
          className={`flex items-center gap-1 text-xs px-2.5 py-1.5 rounded-lg border transition ${
            soundEnabled
              ? 'text-cyan-300 border-cyan-500/40 bg-cyan-500/10 hover:bg-cyan-500/20'
              : 'text-slate-400 border-brand-700 bg-brand-900/60 hover:text-white'
          }`}
          title={soundEnabled ? 'Mute Critical Siren' : 'Enable Critical Siren'}
        >
          {soundEnabled ? <Volume2 size={14} /> : <VolumeX size={14} />}
          <span className="hidden xl:inline">{soundEnabled ? 'Siren On' : 'Muted'}</span>
        </button>

        {/* Backend connection badge */}
        <div className={`hidden sm:flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full border
          ${backendOnline
            ? 'text-green-400 border-green-500/40 bg-green-500/10'
            : 'text-yellow-400 border-yellow-500/40 bg-yellow-500/10'}`}>
          {backendOnline
            ? <><Wifi size={12} /> Live API</>
            : <><WifiOff size={12} /> Demo Mode</>}
        </div>
        <div className="text-right">
          <p className="text-xs text-slate-400">
            {new Date().toLocaleDateString('en-IN', { dateStyle: 'medium' })}
          </p>
          <LiveClock />
        </div>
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

function LiveClock() {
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
