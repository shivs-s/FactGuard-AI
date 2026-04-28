import { motion, AnimatePresence } from 'framer-motion';
import { ExternalLink, Search } from 'lucide-react';

export function TopEvidenceSources({ sources = [], systemMode = 'offline' }) {
  return (
    <div className="glassmorphic p-6 flex flex-col relative flex-1 min-h-[300px]">
      <div className="flex justify-between items-center mb-6 z-10">
        <div className="text-xs tracking-widest uppercase font-semibold text-slate-400">
          Top Evidence Sources
        </div>

        {systemMode === 'online' && (
          <div className="flex items-center gap-1.5 bg-indigo-500/10 border border-indigo-500/30 px-2.5 py-1 rounded-full shadow-[0_0_15px_rgba(99,102,241,0.15)]">
            <div className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-pulse"></div>
            <span className="text-[9px] font-bold text-indigo-400 tracking-wider uppercase">Verified via Google Cloud</span>
          </div>
        )}
      </div>
      
      <div className="flex-1 flex flex-col gap-3 overflow-y-auto no-scrollbar">
        <AnimatePresence mode="wait">
          {sources.length === 0 ? (
            <motion.div
              key="empty"
              className="flex-1 flex flex-col items-center justify-center text-center gap-4"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            >
              <div className="w-16 h-16 rounded-full bg-white/5 flex items-center justify-center">
                <Search className="w-7 h-7 text-slate-600" />
              </div>
              <div>
                <p className="text-sm text-slate-500 font-medium">No sources matched yet</p>
                <p className="text-xs text-slate-600 mt-1">Analyze a claim to find matching verified sources</p>
              </div>
            </motion.div>
          ) : (
            <motion.div
              key="sources"
              initial="hidden"
              animate="visible"
              variants={{
                hidden: {},
                visible: { transition: { staggerChildren: 0.1 } }
              }}
              className="flex flex-col gap-3"
            >
              {sources.map((source) => {
                const CardTag = source.url ? 'a' : 'div';
                const cardProps = source.url
                  ? { href: source.url, target: '_blank', rel: 'noopener noreferrer' }
                  : {};
                const domain = source.url
                  ? (() => { try { return new URL(source.url).hostname.replace('www.', ''); } catch { return source.url.substring(0, 30); } })()
                  : null;
                return (
                  <motion.div
                    key={source.id}
                    variants={{
                      hidden: { opacity: 0, x: 20 },
                      visible: { opacity: 1, x: 0 }
                    }}
                    transition={{ duration: 0.4 }}
                    className="p-3 rounded-lg bg-white/5 border border-white/5 hover:bg-white/10 transition-colors group"
                  >
                    <CardTag {...cardProps} className="block no-underline">
                      <div className="flex justify-between items-start gap-4">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <span className={`w-5 h-5 rounded text-[10px] font-bold flex items-center justify-center border ${source.color}`}>
                              {source.logo}
                            </span>
                            <span className="text-xs text-slate-400 font-medium tracking-wide flex items-center gap-1 group-hover:text-cyan-400 transition-colors">
                              {source.agency}
                              {source.url && <ExternalLink className="w-3 h-3 opacity-0 group-hover:opacity-100 transition-opacity" />}
                            </span>
                          </div>
                          <h4 className="text-sm font-medium text-slate-200 line-clamp-2 leading-snug">
                            {source.title}
                          </h4>
                          {domain && (
                            <div className="mt-1.5 flex items-center gap-1">
                              <ExternalLink className="w-2.5 h-2.5 text-cyan-500/60" />
                              <span className="text-[10px] text-cyan-500/60 font-mono truncate max-w-[140px]" title={source.url}>
                                {domain}
                              </span>
                            </div>
                          )}
                        </div>
                        
                        <div className="flex flex-col items-center justify-center min-w-[60px]">
                          <span className="text-[10px] text-slate-500 uppercase font-semibold mb-1">Match</span>
                          <div className="px-2.5 py-1 rounded-full bg-cyan-500/20 border border-cyan-500/30 text-cyan-400 font-bold text-xs shadow-[0_0_10px_rgba(34,211,238,0.2)]">
                            {source.matchScore.toFixed(1)}
                          </div>
                        </div>
                      </div>
                    </CardTag>
                  </motion.div>
                );
              })}
            </motion.div>
          )}
        </AnimatePresence>

        <button className="mt-auto w-full py-2 text-xs font-semibold tracking-widest uppercase text-slate-400 hover:text-cyan-400 hover:bg-white/5 rounded-lg transition-colors border border-transparent hover:border-white/10">
          VIEW ALL SOURCES
        </button>
      </div>
    </div>
  );
}
