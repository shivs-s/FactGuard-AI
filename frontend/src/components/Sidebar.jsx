import { Shield, LayoutDashboard, History, Database, Settings, LogOut, User } from 'lucide-react';

export function Sidebar({ activeTab, setActiveTab }) {
  const navItems = [
    { name: 'Dashboard', icon: LayoutDashboard },
    { name: 'Analysis History', icon: History },
    { name: 'Sources Database', icon: Database },
  ];

  return (
    <aside className="w-64 border-r border-white/5 bg-slate-900/40 backdrop-blur-xl flex flex-col z-50 transition-all duration-300">
      {/* Logo Area */}
      <div className="p-6 flex items-center gap-3">
        <div className="p-2 bg-blue-500/20 rounded-lg border border-blue-500/30">
          <Shield className="w-6 h-6 text-blue-400" />
        </div>
        <h1 className="text-xl font-bold tracking-tight text-white">FactGuard AI</h1>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-4 py-6 space-y-2">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.name;
          return (
            <button
              key={item.name}
              onClick={() => setActiveTab(item.name)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 ${isActive
                ? 'bg-blue-500/15 text-blue-400 border border-blue-500/20 shadow-[0_0_15px_rgba(59,130,246,0.1)]'
                : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'
                }`}
            >
              <Icon className={`w-5 h-5 ${isActive ? 'text-blue-400' : ''}`} />
              <span className="font-medium">{item.name}</span>
            </button>
          );
        })}

        <div className="pt-8">
          <button
            onClick={() => setActiveTab('Settings')}
            className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 ${activeTab === 'Settings'
              ? 'bg-blue-500/15 text-blue-400 border border-blue-500/20 shadow-[0_0_15px_rgba(59,130,246,0.1)]'
              : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'
              }`}
          >
            <Settings className="w-5 h-5" />
            <span className="font-medium">Settings</span>
          </button>
        </div>
      </nav>

      {/* User Profile */}
      <div className="p-4 border-t border-white/5 mt-auto">
        <button
          onClick={() => {
            if (window.confirm('Are you sure you want to sign out?')) {
              alert('Sign out functionality would be implemented here with a real auth system.');
            }
          }}
          className="flex items-center gap-3 w-full p-2 rounded-xl hover:bg-white/5 transition-colors group"
        >
          <div className="w-10 h-10 rounded-full bg-slate-800 flex items-center justify-center text-slate-400 font-bold text-sm overflow-hidden ring-2 ring-white/10 group-hover:ring-blue-500/50 transition-all">
            <User className="w-6 h-6" />
          </div>
          <div className="flex-1 text-left">
            <div className="text-sm font-semibold text-slate-200 group-hover:text-white transition-colors">Shivn</div>
            <div className="text-xs text-slate-400">Admin</div>
          </div>
          <LogOut className="w-4 h-4 text-slate-500 group-hover:text-slate-300 transition-colors" />
        </button>
      </div>
    </aside>
  );
}
