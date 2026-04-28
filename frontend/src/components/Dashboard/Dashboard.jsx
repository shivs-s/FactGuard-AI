import { useState, useCallback, useMemo, useEffect } from 'react';
import { Mic, Square, Loader2 } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { AuthenticityGauge } from './AuthenticityGauge';
import { LiveTranscript } from './LiveTranscript';
import { TopEvidenceSources } from './TopEvidenceSources';
import { useRecorder } from '../../hooks/useRecorder';

// Mock response for Demo Mode reflecting verified_sources.json precisely
const DEMO_RESPONSE = {
  score: 98,
  status: "LIKELY REAL",
  sources: [
    {
      id: 1,
      agency: "The Lancet",
      title: "Verified match found in The Lancet",
      matchScore: 9.8,
      logo: "T",
      color: "bg-blue-500/20 text-blue-500 border-blue-500/30"
    },
    {
      id: 2,
      agency: "Oxford University Press",
      title: "Verified match found in Oxford University Press",
      matchScore: 9.7,
      logo: "O",
      color: "bg-blue-500/20 text-blue-500 border-blue-500/30"
    },
    {
      id: 3,
      agency: "IEEE Standard Reference",
      title: "Verified match found in IEEE Standard Reference",
      matchScore: 9.6,
      logo: "I",
      color: "bg-blue-500/20 text-blue-500 border-blue-500/30"
    }
  ]
};

export function Dashboard({ systemMode = 'offline', setSystemMode }) {
  const [textInput, setTextInput] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [demoMode, setDemoMode] = useState(false);
  const [sourceFilter, setSourceFilter] = useState('all');
  const [analysisData, setAnalysisData] = useState({
    score: 50,
    status: "AWAITING INPUT",
    sources: []
  });

  // Utilize the custom hook for WebSocket STT streaming
  const {
    transcript, segments, currentPartial,
    isRecording, toggleRecording, wsStatus,
    latestTrustScore, latestStatus, latestVerification
  } = useRecorder(systemMode);

  // Sync gauge with real-time trust score from live STT pipeline
  useEffect(() => {
    // Only update the Authenticity Gauge if it's a finalized score
    if (latestTrustScore !== null && latestTrustScore !== undefined && latestStatus !== 'CHECKING') {
      let newSources = [...analysisData.sources];
      if (latestVerification && latestVerification.publisher) {
         newSources = [{
            id: Date.now(),
            agency: latestVerification.publisher || "Verified Source",
            title: latestVerification.explanation || "Verified via System",
            matchScore: latestTrustScore >= 80 ? 10.0 : (latestTrustScore / 10.0),
            logo: (latestVerification.publisher || "V").charAt(0).toUpperCase(),
            color: "bg-indigo-500/20 text-indigo-400 border-indigo-500/30",
            url: latestVerification.source_url
         }];
      }

      setAnalysisData(prev => ({
        ...prev,
        score: latestTrustScore,
        status: latestStatus || prev.status,
        ...(newSources.length > 0 && { sources: newSources })
      }));
    }
  }, [latestTrustScore, latestStatus, latestVerification]);

  const handleAnalyze = useCallback(async () => {
    const textToAnalyze = textInput.trim() || transcript.trim();
    if (!textToAnalyze) return;

    setIsAnalyzing(true);

    if (demoMode) {
      // Simulate network delay
      setTimeout(() => {
        setAnalysisData(DEMO_RESPONSE);
        setIsAnalyzing(false);
      }, 1500);
      return;
    }

    try {
      const response = await fetch('http://127.0.0.1:8000/api/analyze', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ text: textToAnalyze, source_filter: sourceFilter, system_mode: systemMode }),
      });

      if (!response.ok) {
        let errMsg = 'Analysis failed';
        try {
          const errData = await response.json();
          if (errData.detail) errMsg = errData.detail;
        } catch (_e) {
          // ignore json parse error
        }
        throw new Error(errMsg);
      }

      const data = await response.json();

      if (data.status === "FALLBACK_REQUIRED") {
        setAnalysisData({
          score: 50,
          status: "Verifying via General Search...",
          sources: []
        });
        const fallbackResponse = await fetch('http://127.0.0.1:8000/api/analyze_fallback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            text: textToAnalyze,
            source_filter: sourceFilter,
            best_kb_score: data.best_kb_score,
            best_kb_match: data.best_kb_match,
            category: data.category,
            fc_result: data.fc_result || {},
            system_mode: systemMode
          }),
        });
        
        if (!fallbackResponse.ok) {
           throw new Error("Fallback analysis failed");
        }
        
        const finalData = await fallbackResponse.json();
        setAnalysisData({
          score: finalData.trust_score ? Math.round(finalData.trust_score) : 0,
          status: finalData.verdict || "NEEDS VERIFICATION",
          sources: finalData.sources || []
        });
        return;
      }

      // Convert backend score (0-100) directly to gauge percentage
      const gaugeScore = data.trust_score !== undefined && data.trust_score !== null ? Math.round(data.trust_score) : 50;

      setAnalysisData({
        score: gaugeScore,
        status: data.verdict || "NEEDS VERIFICATION",
        sources: data.sources || []
      });
    } catch (error) {
      console.error("Error analyzing text:", error);
      const isTimeout = error.message.toLowerCase().includes('failed to fetch');
      setAnalysisData({
        score: 50,
        sources: [],
        status: isTimeout ? "ERROR: Connection Timeout (Models may still be loading)" : `ERROR: ${error.message}`
      });
    } finally {
      setIsAnalyzing(false);
    }
  }, [textInput, transcript, demoMode, sourceFilter, systemMode]);

  const canAnalyze = useMemo(() => {
    return !isAnalyzing && (textInput.trim().length > 0 || transcript.trim().length > 0);
  }, [isAnalyzing, textInput, transcript]);

  return (
    <div className="p-6 lg:p-8 max-w-7xl mx-auto space-y-6 lg:space-y-8">
      
      {/* Header Section */}
      <motion.div
        className="space-y-4"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="flex justify-between items-center">
          <h2 className="text-2xl font-bold tracking-tight">Analyze Information</h2>
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-3">
              <span className="text-sm text-slate-400 font-medium">System Mode</span>
              <button
                onClick={() => setSystemMode(systemMode === 'online' ? 'offline' : 'online')}
                className={`relative inline-flex h-6 w-14 items-center rounded-full transition-colors duration-300 ${systemMode === 'online' ? 'bg-indigo-500' : 'bg-slate-700'}`}
                aria-label="Toggle System Mode"
              >
                <span className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform duration-300 ${systemMode === 'online' ? 'translate-x-[34px]' : 'translate-x-1'}`} />
                <span className={`absolute left-1/2 -translate-x-1/2 text-[10px] font-bold text-white uppercase pointer-events-none transition-opacity ${systemMode === 'online' ? 'opacity-100 pr-3' : 'opacity-100 pl-3'}`}>
                  {systemMode === 'online' ? 'ON' : 'OFF'}
                </span>
              </button>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-sm text-slate-400 font-medium">Demo Mode</span>
              <button
                onClick={() => setDemoMode(!demoMode)}
                className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors duration-300 ${demoMode ? 'bg-cyan-500' : 'bg-slate-700'}`}
                aria-label="Toggle Demo Mode"
              >
                <span className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform duration-300 ${demoMode ? 'translate-x-6' : 'translate-x-1'}`} />
              </button>
            </div>
          </div>
        </div>
        
        {/* Source Filters Toggle */}
        <div className="flex justify-start">
          <div className="flex bg-slate-800/50 p-1 rounded-lg border border-white/5">
            <button
              onClick={() => setSourceFilter('all')}
              className={`px-4 py-1.5 text-xs sm:text-sm rounded-md transition-colors ${sourceFilter === 'all' ? 'bg-cyan-500 text-white font-medium shadow-sm' : 'text-slate-400 hover:text-slate-200'}`}
            >
              All Sources
            </button>
            <button
              onClick={() => setSourceFilter('academic')}
              className={`px-4 py-1.5 text-xs sm:text-sm rounded-md transition-colors ${sourceFilter === 'academic' ? 'bg-cyan-500 text-white font-medium shadow-sm' : 'text-slate-400 hover:text-slate-200'}`}
            >
              Academic Only
            </button>
            <button
              onClick={() => setSourceFilter('media')}
              className={`px-4 py-1.5 text-xs sm:text-sm rounded-md transition-colors ${sourceFilter === 'media' ? 'bg-cyan-500 text-white font-medium shadow-sm' : 'text-slate-400 hover:text-slate-200'}`}
            >
              Media Only
            </button>
          </div>
        </div>
        
        <div className="flex flex-col lg:flex-row gap-6">
          {/* Typed Claim Input */}
          <div className="glassmorphic w-full lg:w-3/5 flex flex-col relative group overflow-hidden p-6">
            <div className="absolute inset-0 bg-blue-500/10 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none" />
            
            <div className="text-xs tracking-widest uppercase font-semibold text-slate-400 mb-4 z-10">
              Typed Claim
            </div>
            <textarea
              id="claim-input"
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              placeholder="Enter text claim to analyze..."
              className="flex-1 bg-transparent border-none focus:ring-0 text-slate-200 resize-none h-24 placeholder:text-slate-600 outline-none relative z-10 text-sm leading-relaxed w-full"
            />
            <div className="flex justify-end mt-4 relative z-10">
              <button
                id="analyze-button"
                onClick={handleAnalyze}
                disabled={!canAnalyze}
                className="px-6 py-2.5 flex items-center justify-center gap-2 bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-400 transition-all font-bold tracking-widest uppercase rounded-lg disabled:opacity-40 disabled:cursor-not-allowed border border-cyan-500/20"
              >
                {isAnalyzing ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <>
                    <span className="text-sm">Analyze</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Voice Input */}
          <div className="glassmorphic p-6 w-full lg:w-2/5 flex flex-col items-center justify-center relative overflow-hidden group">
            <div className="w-full text-left text-xs tracking-widest uppercase font-semibold text-slate-400 mb-4 z-10">
              Voice Input
            </div>
            <div className="flex-1 flex flex-col items-center justify-center w-full relative z-10 gap-6">
              <div className="relative">
                {/* Simulated Waveform Background */}
                <AnimatePresence>
                  {isRecording && (
                    <motion.div
                      className="absolute inset-0 flex items-center justify-center gap-1 -m-8 pointer-events-none"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 0.2 }}
                      exit={{ opacity: 0 }}
                      transition={{ duration: 0.3 }}
                    >
                      {[...Array(20)].map((_, i) => (
                        <motion.div
                          key={i}
                          className="w-1 bg-cyan-400 rounded-full"
                          animate={{
                            height: [10, Math.random() * 40 + 10, 10],
                          }}
                          transition={{
                            duration: 0.8,
                            repeat: Infinity,
                            delay: i * 0.05,
                            ease: "easeInOut",
                          }}
                        />
                      ))}
                    </motion.div>
                  )}
                </AnimatePresence>

                <button
                  id="mic-button"
                  onClick={toggleRecording}
                  className={`relative w-20 h-20 rounded-full flex items-center justify-center shadow-[0_0_30px_rgba(34,211,238,0.4)] z-10 hover:scale-105 active:scale-95 transition-transform ${isRecording ? 'bg-red-500/80 hover:bg-red-500' : 'bg-gradient-to-br from-cyan-400 to-blue-600 pulse-ring'}`}
                  aria-label={isRecording ? 'Stop recording' : 'Start recording'}
                >
                  {isRecording ? (
                    <Square className="w-8 h-8 text-white fill-current" />
                  ) : (
                    <Mic className="w-8 h-8 text-white" />
                  )}
                </button>
              </div>
              <div className={`text-sm font-medium transition-colors duration-300 ${isRecording ? 'text-red-400 animate-pulse' : 'text-cyan-400'}`}>
                {isRecording ? 'Recording... Click to stop' : 'Speech-to-Text Analysis'}
              </div>
            </div>
            {/* WebSocket Status Indicator */}
            {wsStatus && wsStatus !== 'idle' && (
              <motion.div
                initial={{ opacity: 0, y: 5 }}
                animate={{ opacity: 1, y: 0 }}
                className={`text-[10px] mt-2 font-medium tracking-wide uppercase text-center ${
                  wsStatus === 'connected' ? 'text-green-400' :
                  wsStatus === 'connecting' ? 'text-yellow-400' :
                  'text-red-400'
                }`}
              >
                WS: {wsStatus}
              </motion.div>
            )}
          </div>
        </div>
      </motion.div>

      {/* Grid Section */}
      <motion.div
        className="grid grid-cols-1 lg:grid-cols-3 gap-6 relative z-10"
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.2 }}
      >
        <AuthenticityGauge score={analysisData.score} status={analysisData.status} />
        <LiveTranscript segments={segments} currentPartial={currentPartial} isRecording={isRecording} />
        <TopEvidenceSources sources={analysisData.sources} systemMode={systemMode} />
      </motion.div>

    </div>
  );
}
