import { Heart, MapPin, Shield, ShieldOff, User } from 'lucide-react'

function WorkerCard({ worker }) {
  const compliant = worker.has_helmet && worker.has_vest
  const hrColor   = worker.heart_rate > 150 || worker.heart_rate < 45
    ? 'text-red-500'
    : worker.heart_rate > 120
    ? 'text-yellow-400'
    : 'text-green-400'

  const riskPct = Math.round((worker.risk_score ?? 0) * 100)
  const riskColor = riskPct > 70 ? 'text-red-500' : riskPct > 40 ? 'text-yellow-400' : 'text-green-400'

  return (
    <div className={`card border ${compliant ? 'border-brand-700' : 'border-red-500/50 bg-red-500/5'}`}>
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className={`w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-bold
            ${compliant ? 'bg-brand-600' : 'bg-red-600'}`}>
            {(worker.name || worker.worker_id)?.[0]?.toUpperCase() ?? 'W'}
          </div>
          <div>
            <p className="font-semibold text-sm text-white leading-none">{worker.name || worker.worker_id}</p>
            <p className="text-xs text-slate-400">{worker.worker_id}</p>
          </div>
        </div>
        <span className={`text-xs font-semibold px-2 py-0.5 rounded-full
          ${compliant ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`}>
          {compliant ? 'Compliant' : 'Violation'}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 text-xs">
        <Stat icon={<Heart size={12} />} label="Heart Rate" value={`${worker.heart_rate} bpm`} color={hrColor} />
        <Stat icon={<span className="text-xs">SpO₂</span>} label="Blood Oxygen" value={`${worker.spo2}%`}
          color={worker.spo2 < 94 ? 'text-red-500' : 'text-green-400'} />
        <Stat icon={<MapPin size={12} />} label="Zone" value={worker.zone} color="text-brand-400" />
        <Stat icon={<Shield size={12} />} label="Risk Score" value={`${riskPct}%`} color={riskColor} />
      </div>

      <div className="flex gap-3 mt-3 pt-2 border-t border-brand-700 text-xs">
        <PPEBadge label="Helmet" active={worker.has_helmet} />
        <PPEBadge label="Vest"   active={worker.has_vest} />
      </div>
    </div>
  )
}

function Stat({ icon, label, value, color }) {
  return (
    <div className="flex items-start gap-1">
      <span className="text-slate-500 mt-0.5">{icon}</span>
      <div>
        <p className="text-slate-500">{label}</p>
        <p className={`font-semibold ${color}`}>{value}</p>
      </div>
    </div>
  )
}

function PPEBadge({ label, active }) {
  return (
    <span className={`flex items-center gap-1 px-2 py-0.5 rounded-full
      ${active ? 'bg-green-500/15 text-green-400' : 'bg-red-500/15 text-red-400'}`}>
      {active ? <Shield size={10} /> : <ShieldOff size={10} />}
      {label}
    </span>
  )
}

export default function WorkerStatus({ workers }) {
  const violations  = workers.filter(w => !w.has_helmet || !w.has_vest)
  const highRisk    = workers.filter(w => (w.risk_score ?? 0) > 0.7)
  const hrAnomalies = workers.filter(w => w.heart_rate > 150 || w.heart_rate < 45)

  return (
    <div className="flex flex-col gap-4 h-full overflow-y-auto">
      {/* Summary strip */}
      <div className="grid grid-cols-3 md:grid-cols-4 gap-3">
        <SummaryCard label="Total Workers"    value={workers.length}    color="text-brand-400" />
        <SummaryCard label="PPE Violations"   value={violations.length}  color={violations.length  > 0 ? 'text-orange-400' : 'text-green-400'} />
        <SummaryCard label="High Risk"        value={highRisk.length}   color={highRisk.length    > 0 ? 'text-red-500'    : 'text-green-400'} />
        <SummaryCard label="Cardiac Alerts"   value={hrAnomalies.length} color={hrAnomalies.length > 0 ? 'text-red-500'    : 'text-green-400'} />
      </div>

      {/* Grid of worker cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
        {workers.length === 0
          ? <p className="text-slate-500 text-sm col-span-full text-center mt-8">No worker data available.</p>
          : workers.map(w => <WorkerCard key={w.worker_id} worker={w} />)
        }
      </div>
    </div>
  )
}

function SummaryCard({ label, value, color }) {
  return (
    <div className="card text-center">
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
      <p className="text-xs text-slate-400 mt-0.5">{label}</p>
    </div>
  )
}
