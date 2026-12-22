import React, { useState } from "react";
import { Search, Sparkles, Tag, Wallet, Calendar, X } from "lucide-react";

const SAMPLE_QUERIES = [
  "College essentials under ₹1,500",
  "Gaming setup accessories under ₹3,500",
  "Work from home productivity gear",
  "Fitness & workout gear under ₹2,000",
  "Travel tech organizer and power bank",
];

export default function SmartMatchmakerBar({ onSearch, onClear, parsedIntent, loading, activeQuery }) {
  const [query, setQuery] = useState(activeQuery || "");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (query.trim()) {
      onSearch(query.trim());
    }
  };

  const handleQuickChip = (q) => {
    setQuery(q);
    onSearch(q);
  };

  return (
    <div className="glass-panel rounded-3xl p-5 sm:p-6 border border-slate-800/90 relative overflow-hidden">
      <div className="absolute -top-24 right-10 w-64 h-64 bg-blue-600/10 rounded-full blur-3xl pointer-events-none" />
      <div className="relative">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-400 mb-2">
          <Sparkles className="w-4 h-4" />
          Smart Matchmaker — Natural Language Shopping Search
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-5 h-5 text-slate-400 absolute left-4 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder='Try: "College essentials under ₹1,500" or "Wireless gaming gear"'
              className="w-full pl-12 pr-10 py-3.5 rounded-2xl bg-slate-950/90 border border-slate-700/80 focus:border-cyan-400 focus:ring-2 focus:ring-cyan-500/20 text-white placeholder-slate-500 outline-none text-sm sm:text-base transition-all"
            />
            {query && (
              <button
                type="button"
                onClick={() => {
                  setQuery("");
                  onClear();
                }}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-200"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="btn-primary px-6 py-3.5 rounded-2xl text-sm font-semibold inline-flex items-center justify-center gap-2 shrink-0 disabled:opacity-50"
          >
            <Sparkles className="w-4 h-4" />
            {loading ? "Matching..." : "Match Products"}
          </button>
        </form>

        {/* Quick-try chips */}
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-500">Try:</span>
          {SAMPLE_QUERIES.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => handleQuickChip(q)}
              className="text-xs px-3 py-1.5 rounded-full bg-slate-900/90 border border-slate-800 hover:border-cyan-500/50 text-slate-300 hover:text-cyan-300 transition-colors"
            >
              {q}
            </button>
          ))}
        </div>

        {/* Parsed NLP Intent Pills */}
        {parsedIntent && (
          <div className="mt-4 pt-4 border-t border-slate-800/80 flex flex-wrap items-center gap-2.5 text-xs">
            <span className="text-slate-400 font-medium">Extracted NLP Intent:</span>
            {parsedIntent.max_budget !== null && (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300">
                <Wallet className="w-3.5 h-3.5" />
                Max ₹{parsedIntent.max_budget.toLocaleString("en-IN")}
              </span>
            )}
            {parsedIntent.min_budget !== null && (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300">
                <Wallet className="w-3.5 h-3.5" />
                Min ₹{parsedIntent.min_budget.toLocaleString("en-IN")}
              </span>
            )}
            {parsedIntent.detected_occasions?.map((occ) => (
              <span
                key={occ}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-purple-500/15 border border-purple-500/30 text-purple-300 capitalize"
              >
                <Calendar className="w-3.5 h-3.5" />
                {occ}
              </span>
            ))}
            {parsedIntent.detected_categories?.map((cat) => (
              <span
                key={cat}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-blue-500/15 border border-blue-500/30 text-blue-300"
              >
                <Tag className="w-3.5 h-3.5" />
                {cat}
              </span>
            ))}
            {parsedIntent.keywords?.slice(0, 4).map((kw) => (
              <span
                key={kw}
                className="px-2 py-1 rounded-lg bg-slate-800/80 text-slate-300 border border-slate-700/60"
              >
                #{kw}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
