import { motion } from 'framer-motion';
import { ExternalLink, Shield, Star, Globe } from 'lucide-react';

const SOURCES = [
  {
    id: 1,
    name: "The Lancet",
    rating: 9.8,
    category: "Medical Research",
    description: "Peer-reviewed general medical journal. One of the world's oldest and most prestigious medical journals.",
    logo: "T",
    gradient: "from-blue-600 to-cyan-500",
    color: "text-blue-400",
    articles: "2.3M+",
  },
  {
    id: 2,
    name: "Oxford University Press",
    rating: 9.7,
    category: "Academic Publishing",
    description: "World's largest university press by number of publications. Covers science, medicine, and humanities.",
    logo: "O",
    gradient: "from-indigo-600 to-purple-500",
    color: "text-indigo-400",
    articles: "4.1M+",
  },
  {
    id: 3,
    name: "IEEE Standard Reference",
    rating: 9.6,
    category: "Technology & Engineering",
    description: "Leading standards body in electrical engineering and computer science with global reach.",
    logo: "I",
    gradient: "from-cyan-600 to-teal-500",
    color: "text-cyan-400",
    articles: "5.8M+",
  },
  {
    id: 4,
    name: "Reuters India",
    rating: 9.5,
    category: "News Wire Service",
    description: "International news organization providing trusted, unbiased reporting across India and global affairs.",
    logo: "R",
    gradient: "from-orange-600 to-amber-500",
    color: "text-orange-400",
    articles: "1.7M+",
  },
  {
    id: 5,
    name: "Press Trust of India",
    rating: 9.4,
    category: "News Wire Service",
    description: "India's premier news agency providing comprehensive coverage of domestic and international events.",
    logo: "P",
    gradient: "from-emerald-600 to-green-500",
    color: "text-emerald-400",
    articles: "890K+",
  },
  {
    id: 6,
    name: "The Hindu",
    rating: 9.3,
    category: "National Newspaper",
    description: "One of India's most respected English-language daily newspapers with rigorous editorial standards.",
    logo: "H",
    gradient: "from-rose-600 to-pink-500",
    color: "text-rose-400",
    articles: "1.2M+",
  },
  {
    id: 7,
    name: "The Indian Express",
    rating: 9.2,
    category: "National Newspaper",
    description: "Award-winning Indian daily renowned for investigative journalism and editorial independence.",
    logo: "E",
    gradient: "from-violet-600 to-fuchsia-500",
    color: "text-violet-400",
    articles: "980K+",
  },
];

export function SourcesDatabase() {
  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold tracking-tight">Sources Database</h2>
            <p className="text-sm text-slate-400 mt-1">Verified and trusted sources used for fact-checking</p>
          </div>
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <Globe className="w-4 h-4" />
            <span>{SOURCES.length} verified sources</span>
          </div>
        </div>
      </motion.div>

      {/* Source Cards Grid */}
      <motion.div
        className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5"
        initial="hidden"
        animate="visible"
        variants={{ hidden: {}, visible: { transition: { staggerChildren: 0.06 } } }}
      >
        {SOURCES.map((source) => (
          <motion.div
            key={source.id}
            variants={{
              hidden: { opacity: 0, y: 20, scale: 0.95 },
              visible: { opacity: 1, y: 0, scale: 1 },
            }}
            transition={{ duration: 0.4 }}
            className="glassmorphic p-5 hover:bg-white/[0.04] transition-all cursor-pointer group relative overflow-hidden"
          >
            {/* Subtle gradient accent */}
            <div className={`absolute top-0 right-0 w-24 h-24 bg-gradient-to-bl ${source.gradient} opacity-5 rounded-full -translate-y-1/2 translate-x-1/2 group-hover:opacity-10 transition-opacity`} />

            <div className="relative z-10">
              <div className="flex items-start justify-between gap-3 mb-4">
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${source.gradient} flex items-center justify-center text-white font-bold text-sm shadow-lg`}>
                    {source.logo}
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-200 flex items-center gap-1.5 group-hover:text-white transition-colors">
                      {source.name}
                      <ExternalLink className="w-3 h-3 opacity-0 group-hover:opacity-100 transition-opacity text-slate-500" />
                    </h3>
                    <span className="text-[11px] text-slate-500 font-medium tracking-wide uppercase">{source.category}</span>
                  </div>
                </div>
              </div>

              <p className="text-xs text-slate-400 leading-relaxed mb-4 line-clamp-2">{source.description}</p>

              <div className="flex items-center justify-between pt-3 border-t border-white/5">
                <div className="flex items-center gap-1">
                  <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400" />
                  <span className="text-sm font-bold text-amber-400">{source.rating}</span>
                  <span className="text-[10px] text-slate-500 ml-1">/ 10</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <Shield className="w-3 h-3 text-green-500" />
                  <span className="text-[11px] text-slate-500 font-medium">{source.articles} articles</span>
                </div>
              </div>
            </div>
          </motion.div>
        ))}
      </motion.div>
    </div>
  );
}
