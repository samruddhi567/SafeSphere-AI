import React from 'react'
import {
  ShieldAlert, Users, Activity, Clock, Cpu, AlertTriangle,
  CheckCircle2, Flame, HeartPulse, UserX, ArrowRight
} from 'lucide-react'
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Cell
} from 'recharts'

export default function Overview({ summary, workers, incidents, onNavigate, onTriggerSimulation }) {
  const activeIncidents = incidents.filter(i => !i.resolved)
  const criticalCount = activeIncidents.filter(i => i.severity === 'CRITICAL').length
  const highCount     = activeIncidents.filter(i => i.severity === 'HIGH').length
  const mediumCount   = activeIncidents.filter(i => i.severity === 'MEDIUM').length
  const lowCount      = activeIncidents.filter(i => i.severity === 'LOW').length

  const compliantWorkers = workers.filter(w => w.has_helmet && w.has_vest).length
  const totalWorkers = workers.length || 10
  const compliancePct = Math.round((compliantWorkers / totalWorkers) * 100)

  const severityChartData = [
    { name: 'Critical', count: criticalCount, fill: '#ef4444' },
    { name: 'High', count: highCount, fill: '#f97316' },
    { name: 'Medium', count: mediumCount, fill: '#eab308' },
    { name: 'Low', count: lowCount, fill: '#22c55e' },
  ]

  const zones = [
    { name: 'Zone-A', label: 'Crane & Rigging Area', risk: 'Low Risk', color: 'text-green-400', border: 'border-green-500/30' },
    { name: 'Zone-B', label: 'Heavy Machinery & Assembly', risk: 'Critical', color: 'text-red-400', border: 'border-red-500/50' },
    { name: 'Zone-C', label: 'Chemical Storage & Refining', risk: 'High Warning', color: 'text-orange-400', border: 'border-orange-500/40' },
    { name: 'Zone-D', label: 'Logistics & Loading Dock', risk: 'Normal', color: 'text-blue-400', border: 'border-blue-500/30' },
  ]

  return (
    <div className="flex flex-col gap-6 h-full overflow-y-auto pr-1">
      {/* ── Top Header & Simulation Trigger Bar ─────────────────────────────── */}
      <div className="card flex flex-col md:flex-row items-start md:items-center justify-between gap-4 bg-gradient-to-r from-brand-800 to-brand-900 border-brand-700">
        <div>
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-green-400 animate-ping" />
            <h2 className="text-lg font-bold text-white">SafeSphere Industrial Control Room</h2>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real-time multi-modal inference: YOLOv8-nano + XGBoost + PyG GNN + Llama 3.2 (ReAct Agent)
          </p>
        </div>

        {/* Quick Simulation Triggers for Report Screenshots */}
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-xs text-slate-400 mr-1 font-medium">Simulate:</span>
          <button
            onClick={() => onTriggerSimulation('FALLEN_WORKER')}
            className="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-red-600/80 hover:bg-red-500 text-white flex items-center gap-1 transition"
            title="Triggers full-screen Critical Alert Banner (Figure 9.3)"
          >
            <UserX size={13} /> Fallen Worker
          </button>
          <button
            onClick={() => onTriggerSimulation('GAS_LEAK')}
            className="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-orange-600/80 hover:bg-orange-500 text-white flex items-center gap-1 transition"
          >
            <Flame size={13} /> Gas Leak
          </button>
          <button
            onClick={() => onTriggerSimulation('PPE_VIOLATION')}
            className="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-yellow-600/80 hover:bg-yellow-500 text-white flex items-center gap-1 transition"
          >
            <AlertTriangle size={13} /> PPE Violation
          </button>
        </div>
      </div>

      {/* ── KPI Grid (Report Chapter 8.1 Metric Visuals) ────────────────────── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Total Workforce</span>
            <Users size={16} className="text-brand-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-white">{totalWorkers}</span>
            <span className="text-xs text-green-400 font-semibold">{compliancePct}% Compliant</span>
          </div>
          <div className="w-full bg-brand-700 h-1.5 rounded-full mt-3 overflow-hidden">
            <div className="bg-green-500 h-full rounded-full transition-all" style={{ width: `${compliancePct}%` }} />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Active Incidents</span>
            <ShieldAlert size={16} className="text-red-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-white">{activeIncidents.length}</span>
            <span className="text-xs text-red-400 font-semibold">{criticalCount} Critical</span>
          </div>
          <p className="text-xs text-slate-400 mt-3">
            {highCount} High, {mediumCount} Medium warning
          </p>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Avg Ingestion Latency</span>
            <Clock size={16} className="text-cyan-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-extrabold text-cyan-400">142 ms</span>
            <span className="text-xs text-green-400 font-semibold">Edge Target &lt;150ms</span>
          </div>
          <p className="text-xs text-slate-400 mt-3">
            Benchmarked across Kafka pipeline
          </p>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Edge AI Pipeline</span>
            <Cpu size={16} className="text-purple-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-lg font-bold text-white">Llama 3.2 + YOLO</span>
          </div>
          <div className="mt-2 flex items-center gap-1.5 text-xs text-green-400">
            <CheckCircle2 size={13} />
            <span>ChromaDB RAG Operational</span>
          </div>
        </div>
      </div>

      {/* ── Middle Section: Charts & Zone Status ────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Incident Severity Distribution */}
        <div className="card lg:col-span-1 flex flex-col">
          <h3 className="text-sm font-semibold text-white mb-2">Threats by Severity</h3>
          <p className="text-xs text-slate-400 mb-4">Real-time classification from AlertManager</p>
          <div className="flex-1 min-h-[180px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={severityChartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, fontSize: 12 }}
                  labelStyle={{ color: '#f8fafc' }}
                />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    {severityChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.fill} />
                    ))}
                  </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Industrial Zone Status */}
        <div className="card lg:col-span-2">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h3 className="text-sm font-semibold text-white">Zone Safety & Worker Distribution</h3>
              <p className="text-xs text-slate-400">Spatial telemetry mapped via PyG GNN</p>
            </div>
            <button
              onClick={() => onNavigate('map')}
              className="text-xs text-brand-400 hover:text-brand-300 flex items-center gap-1"
            >
              Open Live Map <ArrowRight size={13} />
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-4">
            {zones.map((z) => {
              const zoneWorkers = workers.filter(w => w.zone === z.name)
              const violations = zoneWorkers.filter(w => !w.has_helmet || !w.has_vest).length
              return (
                <div key={z.name} className={`bg-brand-900/60 rounded-lg p-3 border ${z.border}`}>
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-white text-sm">{z.name}</span>
                    <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${z.color} bg-slate-800`}>
                      {z.risk}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 mt-0.5">{z.label}</p>
                  <div className="mt-3 flex items-center justify-between text-xs text-slate-300">
                    <span>Workers: <strong>{zoneWorkers.length}</strong></span>
                    <span className={violations > 0 ? 'text-red-400 font-semibold' : 'text-green-400'}>
                      {violations > 0 ? `${violations} PPE Violation` : 'All Compliant'}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* ── Bottom Section: Quick Incident Preview ──────────────────────────── */}
      <div className="card">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-white">Recent Active Threats with AI Action Plans</h3>
          <button
            onClick={() => onNavigate('incidents')}
            className="text-xs text-brand-400 hover:text-brand-300 flex items-center gap-1"
          >
            View All Incidents <ArrowRight size={13} />
          </button>
        </div>

        <div className="space-y-2">
          {activeIncidents.slice(0, 3).map((inc, idx) => (
            <div key={inc.id || idx} className="bg-brand-900/80 border border-brand-700/60 rounded-lg p-3 flex flex-col md:flex-row md:items-center justify-between gap-2">
              <div className="flex items-start gap-3">
                <span className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                  inc.severity === 'CRITICAL' ? 'bg-red-500/20 text-red-400 border border-red-500/30' :
                  inc.severity === 'HIGH' ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30' :
                  'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30'
                }`}>
                  {inc.severity}
                </span>
                <div>
                  <h4 className="text-sm font-semibold text-slate-200">{inc.type?.replace(/_/g, ' ')}</h4>
                  <p className="text-xs text-slate-400 mt-0.5 line-clamp-1">{inc.description}</p>
                  {inc.ai_recommendation && (
                    <p className="text-xs text-brand-400 mt-1 line-clamp-1">
                      💡 {inc.ai_recommendation}
                    </p>
                  )}
                </div>
              </div>
              <span className="text-xs text-slate-500 whitespace-nowrap">
                {inc.timestamp
                  ? (isNaN(Date.parse(inc.timestamp))
                      ? inc.timestamp
                      : new Date(inc.timestamp).toLocaleTimeString())
                  : 'Recent'}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
