import { useEffect } from 'react'
import { AlertOctagon, X, Phone } from 'lucide-react'

/**
 * Full-screen critical alert overlay.
 * Auto-dismisses after 30 seconds.
 */
export default function AlertBanner({ alert, onDismiss }) {
  useEffect(() => {
    const timer = setTimeout(onDismiss, 30_000)
    return () => clearTimeout(timer)
  }, [onDismiss])

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-6"
      style={{ background: 'rgba(15,23,42,0.92)', backdropFilter: 'blur(8px)' }}>
      <div className="bg-red-950 border-2 border-red-500 rounded-2xl p-8 max-w-lg w-full shadow-2xl shadow-red-900/50 relative">
        {/* Dismiss button */}
        <button
          onClick={onDismiss}
          className="absolute top-4 right-4 text-slate-400 hover:text-white"
        >
          <X size={20} />
        </button>

        {/* Icon + title */}
        <div className="flex items-center gap-4 mb-4">
          <div className="relative">
            <AlertOctagon size={40} className="text-red-500" />
            <span className="pulse-ring text-red-500 absolute inset-0 rounded-full" />
          </div>
          <div>
            <p className="text-xs font-bold text-red-400 tracking-widest uppercase">Critical Alert</p>
            <h2 className="text-xl font-bold text-white">{alert.type?.replace(/_/g, ' ')}</h2>
          </div>
        </div>

        <p className="text-slate-300 text-sm mb-4">{alert.description}</p>

        {/* Details */}
        <div className="grid grid-cols-2 gap-2 text-xs mb-4">
          {alert.camera_id  && <Detail label="Camera"   value={alert.camera_id} />}
          {alert.sensor_id  && <Detail label="Sensor"   value={alert.sensor_id} />}
          {alert.worker_id  && <Detail label="Worker"   value={alert.worker_id} />}
          <Detail label="Time" value={
            alert.timestamp
              ? (isNaN(Date.parse(alert.timestamp))
                  ? alert.timestamp
                  : new Date(alert.timestamp).toLocaleTimeString())
              : 'Now'
          } />
        </div>

        {/* Emergency contacts */}
        <div className="bg-red-900/40 rounded-lg p-3 mb-4 text-xs">
          <p className="font-semibold text-red-300 flex items-center gap-1 mb-1.5">
            <Phone size={12} /> Emergency Contacts
          </p>
          <div className="grid grid-cols-2 gap-1 text-slate-300">
            <span>Medical:</span>   <span className="font-mono">ext. 911</span>
            <span>Hazmat:</span>   <span className="font-mono">ext. 555</span>
            <span>Safety Officer:</span> <span className="font-mono">ext. 201</span>
            <span>Security:</span> <span className="font-mono">ext. 100</span>
          </div>
        </div>

        <button
          onClick={onDismiss}
          className="w-full py-2.5 rounded-lg bg-red-600 hover:bg-red-500 text-white font-semibold text-sm transition-colors"
        >
          Acknowledge & Dismiss
        </button>
      </div>
    </div>
  )
}

function Detail({ label, value }) {
  return (
    <div className="bg-red-900/30 rounded px-2 py-1.5">
      <p className="text-red-400">{label}</p>
      <p className="text-white font-mono">{value}</p>
    </div>
  )
}
