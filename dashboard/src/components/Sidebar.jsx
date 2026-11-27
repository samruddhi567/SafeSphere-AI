import { LayoutDashboard, Map, Bell, Activity, Users, Wifi, WifiOff } from 'lucide-react'

const NAV_ITEMS = [
  { id: 'overview',  label: 'Overview',   icon: LayoutDashboard },
  { id: 'map',       label: 'Live Map',   icon: Map },
  { id: 'incidents', label: 'Incidents',  icon: Bell },
  { id: 'sensors',   label: 'Sensors',    icon: Activity },
  { id: 'workers',   label: 'Workers',    icon: Users },
]

const STATUS_COLORS = {
  open:       'text-green-400',
  connecting: 'text-yellow-400',
  closed:     'text-red-400',
  error:      'text-red-500',
}

export default function Sidebar({ activeView, onNavigate, wsStatus }) {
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
            <Icon size={18} />
            <span className="hidden md:inline">{label}</span>
          </button>
        ))}
      </nav>

      {/* WS Connection status */}
      <div className="p-4 border-t border-brand-700">
        <div className={`flex items-center gap-2 text-xs ${STATUS_COLORS[wsStatus] ?? 'text-slate-400'}`}>
          {wsStatus === 'open' ? <Wifi size={14} /> : <WifiOff size={14} />}
          <span className="hidden md:inline capitalize">{wsStatus}</span>
        </div>
      </div>
    </aside>
  )
}
