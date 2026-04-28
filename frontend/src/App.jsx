import { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Sidebar } from './components/Sidebar';
import { Dashboard } from './components/Dashboard/Dashboard';
import { AnalysisHistory } from './components/AnalysisHistory';
import { SourcesDatabase } from './components/SourcesDatabase';
import { Settings } from './components/Settings';

function App() {
  const [activeTab, setActiveTab] = useState('Dashboard');
  // ── P3 Fix: Lift systemMode to App level so Settings & Dashboard share one state ──
  const [systemMode, setSystemMode] = useState('offline');

  const pageProps = { systemMode, setSystemMode };

  const PAGE_COMPONENTS = {
    Dashboard: () => <Dashboard {...pageProps} />,
    'Analysis History': AnalysisHistory,
    'Sources Database': SourcesDatabase,
    Settings: () => <Settings {...pageProps} />,
  };

  const ActivePage = PAGE_COMPONENTS[activeTab] || Dashboard;

  return (
    <div className="flex h-screen w-full overflow-hidden bg-slate-950 text-slate-100 font-sans selection:bg-cyan-500/30">
      {/* Dynamic Background Effects */}
      <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full bg-blue-900/20 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[30%] h-[30%] rounded-full bg-cyan-900/20 blur-[100px] pointer-events-none" />
      
      {/* Sidebar */}
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
      
      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto relative z-10">
        <AnimatePresence mode="wait">
          <motion.div
            key={activeTab}
            initial={{ opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -12 }}
            transition={{ duration: 0.25 }}
          >
            <ActivePage />
          </motion.div>
        </AnimatePresence>
      </main>
    </div>
  );
}

export default App;
