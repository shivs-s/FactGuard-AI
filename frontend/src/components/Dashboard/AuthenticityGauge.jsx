import { useMemo } from 'react';
import { motion } from 'framer-motion';
import { CheckCircle2, AlertTriangle, XCircle, Clock } from 'lucide-react';

export function AuthenticityGauge({ score = 0, status = "AWAITING INPUT" }) {
  // Calculate SVG arc parameters
  const radius = 90;
  const circumference = radius * Math.PI; // Semi-circle
  const strokeDashoffset = circumference - (score / 100) * circumference;

  // Colors and icon based on score
  const { primaryColor, badgeBg, badgeBorder, StatusIcon } = useMemo(() => {
    if (status === "AWAITING INPUT" || (score === 0 && !status.includes('FAKE'))) return {
      primaryColor: '#64748b',
      badgeBg: 'bg-slate-500/10',
      badgeBorder: 'border-slate-500/20',
      StatusIcon: Clock
    };
    if (score > 75) return {
      primaryColor: '#22c55e',
      badgeBg: 'bg-green-500/10',
      badgeBorder: 'border-green-500/20',
      StatusIcon: CheckCircle2
    };
    if (score > 40) return {
      primaryColor: '#eab308',
      badgeBg: 'bg-yellow-500/10',
      badgeBorder: 'border-yellow-500/20',
      StatusIcon: AlertTriangle
    };
    return {
      primaryColor: '#ef4444',
      badgeBg: 'bg-red-500/10',
      badgeBorder: 'border-red-500/20',
      StatusIcon: XCircle
    };
  }, [score]);

  const gradientId = "gauge-gradient";

  return (
    <div className="glassmorphic p-6 flex flex-col relative z-10 flex-1">
      <div className="text-xs tracking-widest uppercase font-semibold text-slate-400 mb-6">
        Authenticity Gauge
      </div>
      
      <div className="flex-1 flex flex-col items-center justify-center relative">
        <div className="relative w-[280px] h-[160px] flex items-end justify-center overflow-hidden">
          {/* Background Arc */}
          <svg className="absolute top-0 w-full h-[280px]" viewBox="0 0 200 200">
            <defs>
              <linearGradient id={gradientId} x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#ef4444" /> {/* Red */}
                <stop offset="50%" stopColor="#eab308" /> {/* Yellow */}
                <stop offset="100%" stopColor="#22c55e" /> {/* Green */}
              </linearGradient>
            </defs>
            <path
              d="M 10 100 A 90 90 0 0 1 190 100"
              fill="none"
              stroke="rgba(255,255,255,0.05)"
              strokeWidth="15"
              strokeLinecap="round"
            />
            {/* Foreground Arc — key forces re-animation on score change */}
            <motion.path
              key={`arc-${score}`}
              d="M 10 100 A 90 90 0 0 1 190 100"
              fill="none"
              stroke={`url(#${gradientId})`}
              strokeWidth="15"
              strokeLinecap="round"
              strokeDasharray={circumference}
              initial={{ strokeDashoffset: circumference }}
              animate={{ strokeDashoffset }}
              transition={{ duration: 1.5, ease: "easeOut", delay: 0.2 }}
            />
            {/* Marks */}
            <text x="5" y="115" className="text-[8px] fill-slate-500" textAnchor="start">0</text>
            <text x="100" y="5" className="text-[8px] fill-slate-500" textAnchor="middle">50</text>
            <text x="195" y="115" className="text-[8px] fill-slate-500" textAnchor="end">100</text>
          </svg>

          {/* Needle */}
          <div className="absolute bottom-[-10px] w-full flex justify-center origin-bottom">
            <motion.div
              key={`needle-${score}`}
              className="w-[120px] h-[4px] bg-gradient-to-r from-cyan-400 to-transparent rounded-full shadow-[0_0_10px_rgba(34,211,238,0.8)] origin-left"
              style={{ left: '50%', position: 'absolute' }}
              initial={{ rotate: 180 }}
              animate={{ rotate: 180 + (score / 100) * 180 }}
              transition={{ duration: 1.5, ease: "easeOut", delay: 0.2 }}
            >
              <div className="w-4 h-4 rounded-full bg-cyan-400 border-2 border-slate-900 absolute -left-2 -top-1.5 shadow-[0_0_15px_rgba(34,211,238,1)]" />
            </motion.div>
          </div>
          
          {/* Center Value */}
          <div className="absolute bottom-4 flex flex-col items-center">
            <motion.span 
              key={`score-${score}`}
              className="text-5xl font-bold tracking-tighter"
              style={{ color: primaryColor, textShadow: `0 0 20px ${primaryColor}40` }}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 1 }}
            >
              {score}%
            </motion.span>
          </div>
        </div>

        {/* Status Text — dynamically colored */}
        <motion.div 
          key={`status-${status}`}
          className={`mt-6 flex items-center gap-2 px-4 py-2 rounded-full ${badgeBg} border ${badgeBorder}`}
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 1.2 }}
        >
          <StatusIcon className="w-5 h-5" style={{ color: primaryColor }} />
          <span className="text-lg font-bold tracking-wide" style={{ color: primaryColor }}>{status}</span>
        </motion.div>
        
        <p className="mt-8 text-[11px] text-slate-500 font-medium tracking-wide uppercase text-center absolute bottom-4">
          Based on multi-source verification and linguistic analysis
        </p>
      </div>
    </div>
  );
}
