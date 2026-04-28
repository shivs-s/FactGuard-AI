import { useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Loader2 } from 'lucide-react';

export function LiveTranscript({ segments = [], currentPartial = '', isRecording }) {
  const scrollRef = useRef(null);

  // Auto-scroll to bottom when transcript updates
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [segments, currentPartial]);

  const hasContent = segments.length > 0 || currentPartial;

  return (
    <div className="glassmorphic p-6 flex flex-col relative flex-1 min-h-[300px]">
      <div className="text-xs tracking-widest uppercase font-semibold text-slate-400 mb-6 z-10">
        Live Transcript
      </div>
      
      <div
        ref={scrollRef}
        className="flex-1 pl-4 pr-2 overflow-y-auto no-scrollbar relative"
      >
        {/* Animated listening indicator on the left side */}
        <div className="absolute left-0 h-full w-[2px] bg-white/5 top-0 flex flex-col items-center justify-center">
          <AnimatePresence>
            {isRecording && (
              <motion.div
                className="w-1.5 h-16 bg-cyan-400 rounded-full shadow-[0_0_10px_rgba(34,211,238,0.5)]"
                initial={{ opacity: 0, scaleY: 0 }}
                animate={{ opacity: 1, scaleY: 1 }}
                exit={{ opacity: 0, scaleY: 0 }}
                transition={{ duration: 0.3 }}
                style={{ animation: 'pulse 2s ease-in-out infinite' }}
              />
            )}
          </AnimatePresence>
        </div>
        
        <div className="text-lg leading-relaxed text-slate-200 font-light whitespace-pre-wrap min-h-full flex flex-wrap items-start content-start gap-x-1">
          {hasContent ? (
            <>
              {/* Finalized segments with trust-score coloring */}
              {segments.map((seg, i) => {
                if (seg.isChecking) {
                  // Segment currently being fact-checked — pulsing icon
                  return (
                    <span key={`checking-${i}`} className="inline-flex items-center gap-1.5 text-cyan-300/80 italic">
                      <span>{seg.text}</span>
                      <motion.span
                        className="inline-flex"
                        animate={{ opacity: [0.4, 1, 0.4] }}
                        transition={{ duration: 1.2, repeat: Infinity, ease: "easeInOut" }}
                      >
                        <Loader2 className="w-4 h-4 animate-spin text-cyan-400 drop-shadow-[0_0_6px_rgba(34,211,238,0.8)]" />
                      </motion.span>
                    </span>
                  );
                }

                if (!seg.is_final) return null;

                // Red-flag logic: trust_score < 40
                const isRedFlag = seg.trust_score !== null && seg.trust_score < 40;
                
                return (
                  <motion.span
                    key={`seg-${i}`}
                    initial={{ opacity: 0.6 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.3 }}
                    className={
                      isRedFlag
                        ? 'text-red-500 font-bold bg-red-500/10 rounded px-1'
                        : ''
                    }
                    title={seg.trust_score !== null ? `Trust: ${seg.trust_score}%` : ''}
                  >
                    {seg.text}{' '}
                  </motion.span>
                );
              })}

              {/* Current partial (not yet finalized) */}
              {currentPartial && (
                <motion.span
                  key={`partial-${currentPartial.length}`}
                  className="text-slate-400"
                  initial={{ opacity: 0.5 }}
                  animate={{ opacity: 0.8 }}
                  transition={{ duration: 0.2 }}
                >
                  {currentPartial}
                </motion.span>
              )}
            </>
          ) : (
            <span className="text-slate-500 italic">
              {isRecording ? 'Listening...' : 'Waiting for audio input...'}
            </span>
          )}
          
          {/* Typing cursor effect */}
          <AnimatePresence>
            {isRecording && (
              <motion.span
                className="w-[3px] h-5 bg-cyan-400 ml-1 inline-block rounded-full"
                initial={{ opacity: 0 }}
                animate={{ opacity: [0, 1, 0] }}
                transition={{ duration: 1, repeat: Infinity }}
              />
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}
