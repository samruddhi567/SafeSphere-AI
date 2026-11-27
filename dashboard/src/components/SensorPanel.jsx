import { useEffect, useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, ReferenceLine,
} from 'recharts'
import { Activity } from 'lucide-react'

const SENSORS = ['GAS01','GAS02','GAS03','GAS04','GAS05','GAS06','GAS07']
const THRESHOLDS = { co_ppm: 50, h2s_ppm: 20, temperature_c: 75 }
const CHART_COLORS = ['#0ea5e9','#a855f7','#22c55e','#f59e0b','#ef4444','#06b6d4','#8b5cf6']

function GaugeCard({ label, value, unit, max, warnAt, critAt }) {
  const pct = Math.min((value / max) * 100, 100)
  const color = value >= critAt ? '#ef4444' : value >= warnAt ? '#f59e0b' : '#22c55e'
  return (
    <div className="card">
      <p className="text-xs text-slate-400 mb-2">{label}</p>
      <div className="flex items-end gap-2">
        <p className="text-2xl font-bold" style={{ color }}>{value?.toFixed(1) ?? '–'}</p>
        <p className="text-xs text-slate-500 mb-1">{unit}</p>
      </div>
      <div className="h-1.5 rounded-full bg-brand-700 mt-2 overflow-hidden">
        <div className="h-full rounded-full transition-all" style={{ width: `${pct}%`, background: color }} />
      </div>
      <p className="text-xs text-slate-500 mt-1">Threshold: {warnAt} {unit}</p>
    </div>
  )
}

function SensorChart({ title, dataKey, data, threshold, color, unit }) {
  const chartData = data.slice(-60).map((r, i) => ({
    name: `t-${data.length - 60 + i}`,
    value: r[dataKey] ?? 0,
    sensor: r.sensor_id,
  }))
  return (
    <div className="card">
      <p className="text-sm font-semibold text-slate-200 mb-3">{title}</p>
      <ResponsiveContainer width="100%" height={200}>
        <LineChart data={chartData} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="name" tick={false} />
          <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
          <Tooltip
            contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, fontSize: 12 }}
            labelStyle={{ color: '#94a3b8' }}
          />
          <ReferenceLine y={threshold} stroke="#f59e0b" strokeDasharray="4 2" label={{ value: `Limit: ${threshold}`, fill: '#f59e0b', fontSize: 10 }} />
          <Line type="monotone" dataKey="value" stroke={color} dot={false} strokeWidth={2} name={unit} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export default function SensorPanel({ readings }) {
  const [selectedSensor, setSelectedSensor] = useState('ALL')

  const filtered = selectedSensor === 'ALL'
    ? readings
    : readings.filter(r => r.sensor_id === selectedSensor)

  // Latest values per sensor (for gauges)
  const latestBySensor = {}
  for (const r of readings) {
    latestBySensor[r.sensor_id] = r
  }
  const allLatest = Object.values(latestBySensor)
  const avgCo   = allLatest.reduce((s, r) => s + (r.co_ppm || 0), 0) / Math.max(allLatest.length, 1)
  const avgH2s  = allLatest.reduce((s, r) => s + (r.h2s_ppm || 0), 0) / Math.max(allLatest.length, 1)
  const avgTemp = allLatest.reduce((s, r) => s + (r.temperature_c || 0), 0) / Math.max(allLatest.length, 1)
  const anomalies = readings.filter(r => r.is_anomaly).length

  return (
    <div className="flex flex-col gap-4 h-full overflow-y-auto">
      {/* Summary gauges */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <GaugeCard label="Avg CO"    value={avgCo}   unit="ppm" max={200}  warnAt={35}  critAt={50} />
        <GaugeCard label="Avg H₂S"  value={avgH2s}  unit="ppm" max={60}   warnAt={10}  critAt={20} />
        <GaugeCard label="Avg Temp" value={avgTemp}  unit="°C"  max={150}  warnAt={65}  critAt={75} />
        <div className="card text-center">
          <p className="text-xs text-slate-400 mb-2">Anomalies Detected</p>
          <p className={`text-2xl font-bold ${anomalies > 0 ? 'text-red-500' : 'text-green-400'}`}>{anomalies}</p>
          <p className="text-xs text-slate-500 mt-1">last {readings.length} readings</p>
        </div>
      </div>

      {/* Sensor filter */}
      <div className="flex items-center gap-2 flex-wrap">
        {['ALL', ...SENSORS].map(s => (
          <button
            key={s}
            onClick={() => setSelectedSensor(s)}
            className={`px-2.5 py-1 rounded-full text-xs font-medium transition-colors
              ${selectedSensor === s ? 'bg-brand-500 text-white' : 'bg-brand-700 text-slate-300 hover:bg-brand-600'}`}
          >
            {s}
          </button>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        <SensorChart title="CO Concentration (ppm)"   dataKey="co_ppm"       data={filtered} threshold={50}  color="#ef4444" unit="ppm" />
        <SensorChart title="H₂S Concentration (ppm)"  dataKey="h2s_ppm"      data={filtered} threshold={20}  color="#a855f7" unit="ppm" />
        <SensorChart title="Temperature (°C)"          dataKey="temperature_c" data={filtered} threshold={75}  color="#f59e0b" unit="°C" />
        <SensorChart title="Humidity (%)"              dataKey="humidity_pct"  data={filtered} threshold={95}  color="#0ea5e9" unit="%" />
        <SensorChart title="CH₄ Fraction"              dataKey="ch4_fraction"  data={filtered} threshold={1.0} color="#22c55e" unit="LEL" />
      </div>

      {/* Anomaly table */}
      {anomalies > 0 && (
        <div className="card">
          <p className="text-sm font-semibold text-red-400 mb-2">⚠ Anomalous Readings</p>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-slate-400 border-b border-brand-700">
                  <th className="text-left py-1.5 pr-3">Sensor</th>
                  <th className="text-right pr-3">CO</th>
                  <th className="text-right pr-3">H₂S</th>
                  <th className="text-right pr-3">Temp</th>
                  <th className="text-right">Score</th>
                </tr>
              </thead>
              <tbody>
                {readings.filter(r => r.is_anomaly).slice(0, 10).map((r, i) => (
                  <tr key={i} className="border-b border-brand-700/50 text-slate-300">
                    <td className="py-1 pr-3 font-mono">{r.sensor_id}</td>
                    <td className="text-right pr-3 text-red-400">{r.co_ppm?.toFixed(1)}</td>
                    <td className="text-right pr-3 text-purple-400">{r.h2s_ppm?.toFixed(1)}</td>
                    <td className="text-right pr-3 text-yellow-400">{r.temperature_c?.toFixed(1)}</td>
                    <td className="text-right font-bold text-red-400">{(r.anomaly_score * 100).toFixed(0)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
