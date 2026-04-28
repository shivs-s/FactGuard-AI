import { useState, useEffect, useCallback } from 'react';
import { motion } from 'framer-motion';
import { Wifi, WifiOff, Shield, SlidersHorizontal, Activity, RefreshCw } from 'lucide-react';

export function Settings({ systemMode = 'offline', setSystemMode = () => {} }) {
  const [demoMode, setDemoMode] = useState(false);
  const [sensitivity, setSensitivity] = useState(82);
  const [apiStatus, setApiStatus] = useState('checking'); // checking | connected | error
  const [lastChecked, setLastChecked] = useState(null);

  const checkApiHealth = useCallback(async () => {
    setApiStatus('checking');
    try {
      const response = await fetch('http://127.0.0.1:8000/api/health');
      if (response.ok) {
        const data = await response.json();
        if (data.status === 'ok') {
          setApiStatus('connected');
        } else {
          setApiStatus('error');
        }
      } else {
        setApiStatus('error');
      }
    } catch {
      setApiStatus('error');
    }
    setLastChecked(new Date().toLocaleTimeString());
  }, []);

  useEffect(() => {
    // Disable ESLint rule locally for this effect pattern to avoid false positive
    // eslint-disable-next-line react-hooks/set-state-in-effect
    checkApiHealth();
  }, [checkApiHealth]);

  return (
    <div className="p-6 lg:p-8 max-w-3xl mx-auto space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <h2 className="text-2xl font-bold tracking-tight mb-1">Settings</h2>
        <p className="text-sm text-slate-400">Configure system behavior and connections</p>
      </motion.div>

      <motion.div
        className="space-y-5"
        initial="hidden"
        animate="visible"
        variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.1 } } }}
      >
        {/* API Connection Status */}
        <motion.div
          variants={{ hidden: { opacity: 0, y: 15 }, visible: { opacity: 1, y: 0 } }}
          className="glassmorphic p-5"
        >
          <div className="flex items-center gap-3 mb-4">
            <div className={`p-2 rounded-lg ${apiStatus === 'connected' ? 'bg-green-500/15' : apiStatus === 'error' ? 'bg-red-500/15' : 'bg-yellow-500/15'}`}>
              {apiStatus === 'connected' ? (
                <Wifi className="w-5 h-5 text-green-400" />
              ) : apiStatus === 'error' ? (
                <WifiOff className="w-5 h-5 text-red-400" />
              ) : (
                <Activity className="w-5 h-5 text-yellow-400 animate-pulse" />
              )}
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-slate-200">API Connection Status</h3>
              <p className="text-xs text-slate-500 mt-0.5">FastAPI backend at localhost:8000</p>
            </div>
            <button
              onClick={checkApiHealth}
              className="p-2 rounded-lg hover:bg-white/5 transition-colors text-slate-400 hover:text-cyan-400"
              aria-label="Refresh connection status"
            >
              <RefreshCw className={`w-4 h-4 ${apiStatus === 'checking' ? 'animate-spin' : ''}`} />
            </button>
          </div>

          <div className="flex items-center justify-between p-3 rounded-lg bg-white/[0.02] border border-white/5">
            <div className="flex items-center gap-3">
              <div className={`w-2.5 h-2.5 rounded-full ${
                apiStatus === 'connected' ? 'bg-green-400 shadow-[0_0_8px_rgba(34,197,94,0.5)]' :
                apiStatus === 'error' ? 'bg-red-400 shadow-[0_0_8px_rgba(239,68,68,0.5)]' :
                'bg-yellow-400 animate-pulse'
              }`} />
              <span className={`text-sm font-medium ${
                apiStatus === 'connected' ? 'text-green-400' :
                apiStatus === 'error' ? 'text-red-400' :
                'text-yellow-400'
              }`}>
                {apiStatus === 'connected' ? 'Connected' :
                 apiStatus === 'error' ? 'Disconnected' :
                 'Checking...'}
              </span>
            </div>
            {lastChecked && (
              <span className="text-[11px] text-slate-500">Last checked: {lastChecked}</span>
            )}
          </div>
        </motion.div>

        {/* System Intelligence Mode */}
        <motion.div
          variants={{ hidden: { opacity: 0, y: 15 }, visible: { opacity: 1, y: 0 } }}
          className="glassmorphic p-5"
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className={`p-2 rounded-lg ${systemMode === 'online' ? 'bg-indigo-500/15' : 'bg-slate-500/15'}`}>
                {systemMode === 'online' ? (
                  <Wifi className="w-5 h-5 text-indigo-400" />
                ) : (
                  <WifiOff className="w-5 h-5 text-slate-400" />
                )}
              </div>
              <div>
                <h3 className="font-semibold text-slate-200">Intelligence Mode</h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  {systemMode === 'online'
                    ? 'ONLINE — Using Groq STT + Serper + Gemini 1.5 Flash'
                    : 'OFFLINE — Using Faster-Whisper + Local NLI Knowledge Base'}
                </p>
              </div>
            </div>
            <button
              id="settings-mode-toggle"
              onClick={() => {
                const newMode = systemMode === 'online' ? 'offline' : 'online';
                setSystemMode(newMode);
                console.log(`[Settings] System mode changed to: ${newMode}`);
              }}
              className={`relative inline-flex h-7 w-14 items-center rounded-full transition-colors duration-300 ${systemMode === 'online' ? 'bg-indigo-500' : 'bg-slate-700'}`}
              aria-label="Toggle Intelligence Mode"
            >
              <span className={`inline-block h-5 w-5 transform rounded-full bg-white transition-transform duration-300 shadow-sm ${systemMode === 'online' ? 'translate-x-8' : 'translate-x-1'}`} />
              <span className={`absolute text-[9px] font-bold text-white uppercase pointer-events-none transition-all ${systemMode === 'online' ? 'left-1.5' : 'right-1'}`}>
                {systemMode === 'online' ? 'ON' : 'OFF'}
              </span>
            </button>
          </div>
          {systemMode === 'online' && (
            <div className="mt-3 p-2.5 rounded-lg bg-indigo-500/5 border border-indigo-500/20 flex items-center gap-2">
              <div className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-pulse" />
              <span className="text-[11px] text-indigo-300/80">APIs active: Groq (STT) · Serper (Search) · Gemini 1.5 Flash (Reasoning)</span>
            </div>
          )}
        </motion.div>

        {/* Demo Mode Toggle */}
        <motion.div
          variants={{ hidden: { opacity: 0, y: 15 }, visible: { opacity: 1, y: 0 } }}
          className="glassmorphic p-5"
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-lg bg-cyan-500/15">
                <Shield className="w-5 h-5 text-cyan-400" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-200">Demo Mode</h3>
                <p className="text-xs text-slate-500 mt-0.5">Use simulated data instead of live backend</p>
              </div>
            </div>
            <button
              onClick={() => setDemoMode(!demoMode)}
              className={`relative inline-flex h-7 w-12 items-center rounded-full transition-colors duration-300 ${demoMode ? 'bg-cyan-500' : 'bg-slate-700'}`}
              aria-label="Toggle Demo Mode"
            >
              <span className={`inline-block h-5 w-5 transform rounded-full bg-white transition-transform duration-300 shadow-sm ${demoMode ? 'translate-x-6' : 'translate-x-1'}`} />
            </button>
          </div>
        </motion.div>

        {/* Sensitivity Threshold */}
        <motion.div
          variants={{ hidden: { opacity: 0, y: 15 }, visible: { opacity: 1, y: 0 } }}
          className="glassmorphic p-5"
        >
          <div className="flex items-center gap-3 mb-4">
            <div className="p-2 rounded-lg bg-purple-500/15">
              <SlidersHorizontal className="w-5 h-5 text-purple-400" />
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-slate-200">Sensitivity Threshold</h3>
              <p className="text-xs text-slate-500 mt-0.5">Cosine similarity threshold for source matching</p>
            </div>
            <span className="text-sm font-bold text-purple-400 tabular-nums">{sensitivity}%</span>
          </div>

          <div className="space-y-3">
            <input
              type="range"
              min="50"
              max="99"
              value={sensitivity}
              onChange={(e) => setSensitivity(Number(e.target.value))}
              className="w-full h-1.5 bg-slate-700 rounded-full appearance-none cursor-pointer accent-purple-500 [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:h-4 [&::-webkit-slider-thumb]:w-4 [&::-webkit-slider-thumb]:rounded-full [&::-webkit-slider-thumb]:bg-purple-400 [&::-webkit-slider-thumb]:shadow-[0_0_10px_rgba(168,85,247,0.5)]"
            />
            <div className="flex justify-between text-[10px] text-slate-600 uppercase font-semibold tracking-wider">
              <span>Lenient (50%)</span>
              <span>Strict (99%)</span>
            </div>
          </div>
        </motion.div>

        {/* System Info */}
        <motion.div
          variants={{ hidden: { opacity: 0, y: 15 }, visible: { opacity: 1, y: 0 } }}
          className="glassmorphic p-5"
        >
          <h3 className="font-semibold text-slate-200 mb-4">System Information</h3>
          <div className="space-y-3">
            {[
              { label: 'STT Engine', value: 'Faster-Whisper (large-v3-turbo)' },
              { label: 'Embeddings', value: 'BAAI/bge-m3' },
              { label: 'NLP Pipeline', value: 'SpaCy (en_core_web_md) + F-Coref' },
              { label: 'Target Device', value: 'CPU (int8 quantized)' },
            ].map((item) => (
              <div key={item.label} className="flex items-center justify-between p-2.5 rounded-lg bg-white/[0.02] border border-white/5">
                <span className="text-xs text-slate-500 font-medium uppercase tracking-wide">{item.label}</span>
                <span className="text-xs text-slate-300 font-medium">{item.value}</span>
              </div>
            ))}
          </div>
        </motion.div>
      </motion.div>
    </div>
  );
}
