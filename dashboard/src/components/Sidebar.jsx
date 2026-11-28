import { LayoutDashboard, Map, Bell, Activity, Users, Bot, Wifi, WifiOff, Server } from 'lucide-react'

const NAV_ITEMS = [
  { id: 'overview',  label: 'Overview',   icon: LayoutDashboard },
  { id: 'map',       label: 'Live Map',   icon: Map },
  { id: 'incidents', label: 'Incidents',  icon: Bell },
  { id: 'sensors',   label: 'Sensors',    icon: Activity },
  { id: 'workers',   label: 'Workers',    icon: Users },
  { id: 'copilot',   label: 'AI Copilot', icon: Bot },
]

export default function Sidebar({ activeView, onNavigate, wsStatus, backendOnline }) {
  return (
    <aside className="w-16 md:w-52 bg-brand-800 border-r border-brand-700 flex flex-col">
      {/* Navigation */}
      <nav className="flex-1 py-4">
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => onNavigate(id)}
            className={`
              w-full flex items-center gap-3 px-4 py-3 text-sm font-medium transition-colors
              ${activeView === id
                ? 'bg-brand-700 text-brand-400 border-r-2 border-brand-400'
                : 'text-slate-400 hover:text-white hover:bg-brand-700/50'}
            `}
          >
            <Icon size={18} className="shrink-0" />
            <span className="hidden md:inline truncate">{label}</span>
          </button>
        ))}
      </nav>

      {/* Status footer */}
      <div className="p-3 border-t border-brand-700 space-y-2">
        {/* WebSocket status */}
        <div className={`flex items-center gap-2 text-xs rounded-lg px-2 py-1.5
          ${wsStatus === 'open' ? 'text-green-400' : 'text-slate-500'}`}>
          {wsStatus === 'open'
            ? <Wifi size={13} className="shrink-0" />
            : <WifiOff size={13} className="shrink-0" />}
          <span className="hidden md:inline capitalize">{wsStatus === 'open' ? 'WebSocket Live' : `WS ${wsStatus}`}</span>
        </div>

        {/* Backend API status */}
        <div className={`flex items-center gap-2 text-xs rounded-lg px-2 py-1.5
          ${backendOnline ? 'text-green-400' : 'text-yellow-500'}`}>
          <Server size={13} className="shrink-0" />
          <span className="hidden md:inline">{backendOnline ? 'API Online' : 'Demo Mode'}</span>
        </div>
      </div>
    </aside>
  )
}
