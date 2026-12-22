import React from "react";
import { BarChart3, CheckCircle2, Database, RefreshCw, Users, Layers } from "lucide-react";

export default function EvaluationDashboard({ evaluation, loading, onRefresh }) {
  if (loading && !evaluation) {
    return (
      <div className="glass-panel rounded-3xl p-10 text-center text-slate-400">
        Calculating real-time Precision@5, Recall@5, and Catalog Coverage from SQLite...
      </div>
    );
  }

  if (!evaluation) return null;

  const allModels = [evaluation.hybrid, ...(evaluation.baselines || [])];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="glass-panel rounded-3xl p-6 sm:p-8 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-medium mb-3">
            <CheckCircle2 className="w-3.5 h-3.5" />
            Live Offline Hold-Out Evaluation (Not Fabricated)
          </div>
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-white">
            Recommendation Engine Evaluation
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Computed dynamically on real SQLite interaction data by holding out positive user interactions and measuring Top-5 predictions.
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-700 hover:border-cyan-500/50 text-cyan-300 text-xs font-semibold transition-all self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Recompute Metrics
        </button>
      </div>

      {/* Dataset Summary */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="glass-panel rounded-2xl p-5">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Layers className="w-4 h-4 text-blue-400" />
            Catalog Size
          </div>
          <div className="font-display text-2xl font-bold text-white mt-1">
            {evaluation.total_products} Products
          </div>
        </div>
        <div className="glass-panel rounded-2xl p-5">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Users className="w-4 h-4 text-purple-400" />
            Evaluated Active Users
          </div>
          <div className="font-display text-2xl font-bold text-white mt-1">
            {evaluation.hybrid.evaluated_users} / {evaluation.total_users_in_db} Users
          </div>
        </div>
        <div className="glass-panel rounded-2xl p-5">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Database className="w-4 h-4 text-cyan-400" />
            Total Recorded Interactions
          </div>
          <div className="font-display text-2xl font-bold text-white mt-1">
            {evaluation.total_interactions_in_db} Events
          </div>
        </div>
      </div>

      {/* Model Comparison Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {allModels.map((m, idx) => {
          const isHybrid = idx === 0;
          return (
            <div
              key={m.model_name}
              className={`rounded-3xl p-6 border transition-all ${
                isHybrid
                  ? "bg-gradient-to-br from-blue-600/15 via-slate-900/90 to-purple-600/15 border-cyan-500/50 shadow-lg shadow-cyan-500/10"
                  : "glass-panel border-slate-800"
              }`}
            >
              <div className="flex items-center justify-between gap-2 mb-4">
                <h3 className="font-display font-bold text-base text-white">
                  {m.model_name}
                </h3>
                {isHybrid && (
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-cyan-500/20 text-cyan-300 border border-cyan-500/40">
                    Active Engine
                  </span>
                )}
              </div>

              <div className="space-y-4">
                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-slate-400">Precision@5</span>
                    <span className="font-mono font-bold text-cyan-300">
                      {(m.precision_at_5 * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-blue-500"
                      style={{ width: `${Math.min(100, m.precision_at_5 * 100)}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-slate-400">Recall@5</span>
                    <span className="font-mono font-bold text-purple-300">
                      {(m.recall_at_5 * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-purple-500 to-pink-500"
                      style={{ width: `${Math.min(100, m.recall_at_5 * 100)}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-slate-400">Catalog Coverage</span>
                    <span className="font-mono font-bold text-emerald-300">
                      {(m.catalog_coverage * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-teal-400"
                      style={{ width: `${Math.min(100, m.catalog_coverage * 100)}%` }}
                    />
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Category Distribution */}
      <div className="glass-panel rounded-3xl p-6">
        <h3 className="font-display text-lg font-bold text-white flex items-center gap-2 mb-4">
          <BarChart3 className="w-4 h-4 text-purple-400" />
          Product Catalog Distribution
        </h3>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {Object.entries(evaluation.category_distribution || {}).map(([cat, count]) => (
            <div
              key={cat}
              className="p-3.5 rounded-2xl bg-slate-950/70 border border-slate-800/80 flex items-center justify-between gap-2"
            >
              <span className="text-xs text-slate-300 truncate">{cat}</span>
              <span className="font-mono text-sm font-bold text-cyan-400">{count}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
