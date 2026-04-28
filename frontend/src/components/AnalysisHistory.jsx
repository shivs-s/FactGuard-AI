import { motion } from 'framer-motion';
import { CheckCircle2, AlertTriangle, XCircle, Clock, Search, TrendingUp } from 'lucide-react';

const MOCK_HISTORY = [
  {
    id: 1,
    claim: "WHO confirms new COVID-19 variant detected in Southeast Asia with higher transmissibility rate than previous strains.",
    verdict: "LIKELY REAL",
    score: 94,
    timestamp: "2026-03-15T14:23:00Z",
    sourcesMatched: 3,
  },
  {
    id: 2,
    claim: "Indian government announces free universal healthcare for all citizens effective immediately starting next month.",
    verdict: "LIKELY FAKE",
    score: 18,
    timestamp: "2026-03-15T12:08:00Z",
    sourcesMatched: 0,
  },
  {
    id: 3,
    claim: "Recent study published in The Lancet shows green tea reduces risk of cardiovascular disease by 25%.",
    verdict: "LIKELY REAL",
    score: 96,
    timestamp: "2026-03-14T22:45:00Z",
    sourcesMatched: 2,
  },
  {
    id: 4,
    claim: "SpaceX successfully lands reusable rocket on Mars for the first time in human history.",
    verdict: "UNCERTAIN",
    score: 52,
    timestamp: "2026-03-14T18:30:00Z",
    sourcesMatched: 1,
  },
  {
    id: 5,
    claim: "Reuters reports record rainfall in Mumbai causes flooding in low-lying areas, displacing over 10,000 residents.",
    verdict: "LIKELY REAL",
    score: 91,
    timestamp: "2026-03-14T09:15:00Z",
    sourcesMatched: 4,
  },
];

function getVerdictStyle(verdict) {
  switch (verdict) {
    case "LIKELY REAL":
      return {
        bg: 'bg-green-500/10',
        border: 'border-green-500/20',
        text: 'text-green-400',
        Icon: CheckCircle2,
      };
    case "LIKELY FAKE":
      return {
        bg: 'bg-red-500/10',
        border: 'border-red-500/20',
        text: 'text-red-400',
        Icon: XCircle,
      };
    case "UNCERTAIN":
      return {
        bg: 'bg-yellow-500/10',
        border: 'border-yellow-500/20',
        text: 'text-yellow-400',
        Icon: AlertTriangle,
      };
    default:
      return {
        bg: 'bg-slate-500/10',
        border: 'border-slate-500/20',
        text: 'text-slate-400',
        Icon: Clock,
      };
  }
}

function formatTimestamp(isoString) {
  const date = new Date(isoString);
  const now = new Date();
  const diffMs = now - date;
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60));

  if (diffHours < 1) return 'Just now';
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays === 1) return 'Yesterday';
  return date.toLocaleDateString('en-IN', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

export function AnalysisHistory() {
  return (
    <div className="p-6 lg:p-8 max-w-5xl mx-auto space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold tracking-tight">Analysis History</h2>
            <p className="text-sm text-slate-400 mt-1">Review past fact-check results and verdicts</p>
          </div>
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <TrendingUp className="w-4 h-4" />
            <span>{MOCK_HISTORY.length} analyses</span>
          </div>
        </div>

        {/* Search Bar */}
        <div className="glassmorphic px-4 py-3 flex items-center gap-3 mb-6">
          <Search className="w-4 h-4 text-slate-500" />
          <input
            type="text"
            placeholder="Search past analyses..."
            className="bg-transparent border-none outline-none text-sm text-slate-200 placeholder:text-slate-600 flex-1"
          />
        </div>
      </motion.div>

      {/* History List */}
      <motion.div
        className="space-y-4"
        initial="hidden"
        animate="visible"
        variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.08 } } }}
      >
        {MOCK_HISTORY.map((item) => {
          const style = getVerdictStyle(item.verdict);
          const Icon = style.Icon;
          return (
            <motion.div
              key={item.id}
              variants={{
                hidden: { opacity: 0, y: 15 },
                visible: { opacity: 1, y: 0 },
              }}
              transition={{ duration: 0.4 }}
              className="glassmorphic p-5 hover:bg-white/[0.04] transition-colors cursor-pointer group"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-slate-200 leading-relaxed line-clamp-2 group-hover:text-white transition-colors">
                    {item.claim}
                  </p>
                  <div className="flex items-center gap-4 mt-3">
                    <div className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold tracking-wide ${style.bg} ${style.text} border ${style.border}`}>
                      <Icon className="w-3.5 h-3.5" />
                      {item.verdict}
                    </div>
                    <span className="text-xs text-slate-500">{item.sourcesMatched} sources matched</span>
                    <span className="text-xs text-slate-600">{formatTimestamp(item.timestamp)}</span>
                  </div>
                </div>
                <div className="flex flex-col items-center min-w-[60px]">
                  <span className="text-[10px] text-slate-500 uppercase font-semibold mb-1">Score</span>
                  <div className={`text-lg font-bold ${item.score > 75 ? 'text-green-400' : item.score > 40 ? 'text-yellow-400' : 'text-red-400'}`}>
                    {item.score}%
                  </div>
                </div>
              </div>
            </motion.div>
          );
        })}
      </motion.div>
    </div>
  );
}
