import React from "react";
import {
  Brain,
  Heart,
  Bookmark,
  ThumbsDown,
  RotateCcw,
  Sparkles,
  Activity,
  Wallet,
} from "lucide-react";

export default function PreferenceProfilePanel({ profile, onReset, resetting }) {
  if (!profile) {
    return (
      <div className="glass-panel rounded-3xl p-8 text-center text-slate-400">
        Loading your dynamic preference profile...
      </div>
    );
  }

  const categoryEntries = Object.entries(profile.category_weights || {}).sort((a, b) => b[1] - a[1]);
  const maxCatWeight = categoryEntries.length > 0 ? Math.max(...categoryEntries.map(([, v]) => Math.abs(v)), 1) : 1;

  const tagEntries = Object.entries(profile.tag_weights || {})
    .filter(([, v]) => v > 0)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 12);

  return (
    <div className="space-y-6">
      {/* Header Persona Card */}
      <div className="glass-panel rounded-3xl p-6 sm:p-8 relative overflow-hidden">
        <div className="absolute -top-20 -right-20 w-72 h-72 bg-purple-600/15 rounded-full blur-3xl pointer-events-none" />
        <div className="relative flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-purple-500/15 border border-purple-500/30 text-purple-300 text-xs font-medium mb-3">
              <Brain className="w-3.5 h-3.5" />
              Anonymous ID: <span className="font-mono">{profile.user_id}</span>
            </div>
            <h2 className="font-display text-2xl sm:text-3xl font-bold text-white">
              {profile.top_persona_label}
            </h2>
            <p className="text-sm text-slate-400 mt-1">
              Your profile evolves in real time with every Love It, Save, and Skip interaction.
            </p>
          </div>
          <button
            type="button"
            disabled={resetting}
            onClick={onReset}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-700 hover:border-rose-500/50 hover:text-rose-300 text-slate-300 text-xs font-semibold transition-all self-start"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            {resetting ? "Resetting..." : "Reset & Re-test Cold Start"}
          </button>
        </div>

        {/* Stat tiles */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6">
          <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800/80">
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Activity className="w-4 h-4 text-cyan-400" />
              Interactions
            </div>
            <div className="font-display text-2xl font-bold text-white mt-1">
              {profile.interaction_count}
            </div>
          </div>
          <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800/80">
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Heart className="w-4 h-4 text-pink-400" />
              Loved Items
            </div>
            <div className="font-display text-2xl font-bold text-white mt-1">
              {profile.loved_count}
            </div>
          </div>
          <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800/80">
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Bookmark className="w-4 h-4 text-blue-400" />
              Saved Items
            </div>
            <div className="font-display text-2xl font-bold text-white mt-1">
              {profile.saved_count}
            </div>
          </div>
          <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800/80">
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Wallet className="w-4 h-4 text-emerald-400" />
              Avg Price Affinity
            </div>
            <div className="font-display text-2xl font-bold text-white mt-1">
              {profile.avg_price_affinity
                ? `₹${Math.round(profile.avg_price_affinity).toLocaleString("en-IN")}`
                : "Learning..."}
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Category Affinity Weights */}
        <div className="glass-panel rounded-3xl p-6">
          <h3 className="font-display text-lg font-bold text-white flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-cyan-400" />
            Live Category Affinity Weights
          </h3>
          <p className="text-xs text-slate-400 mt-1 mb-5">
            Positive weights boost recommendations; negative weights suppress categories.
          </p>

          {categoryEntries.length === 0 ? (
            <div className="text-sm text-slate-500 py-6 text-center">
              Interact with products to build category weights.
            </div>
          ) : (
            <div className="space-y-3.5">
              {categoryEntries.map(([cat, weight]) => {
                const pct = Math.min(100, Math.round((Math.abs(weight) / maxCatWeight) * 100));
                const isNeg = weight < 0;
                return (
                  <div key={cat}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-200 font-medium">{cat}</span>
                      <span className={`font-mono font-semibold ${isNeg ? "text-rose-400" : "text-cyan-400"}`}>
                        {weight > 0 ? `+${weight.toFixed(2)}` : weight.toFixed(2)}
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          isNeg
                            ? "bg-gradient-to-r from-rose-600 to-rose-400"
                            : "bg-gradient-to-r from-blue-500 via-cyan-400 to-purple-500"
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Learned Tags & Recent Activity */}
        <div className="glass-panel rounded-3xl p-6 flex flex-col gap-6">
          <div>
            <h3 className="font-display text-lg font-bold text-white mb-2">
              Learned Attribute Signals
            </h3>
            {tagEntries.length === 0 ? (
              <p className="text-xs text-slate-500">
                Love or Save products to extract your favorite product tags.
              </p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {tagEntries.map(([tag, w]) => (
                  <span
                    key={tag}
                    className="px-2.5 py-1 rounded-full text-xs bg-cyan-500/10 border border-cyan-500/30 text-cyan-300"
                  >
                    #{tag} <span className="text-slate-400 font-mono">+{w.toFixed(1)}</span>
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="border-t border-slate-800 pt-4">
            <h3 className="font-display text-sm font-bold text-white mb-3">
              Recent Live Learning Events
            </h3>
            {profile.recent_interactions.length === 0 ? (
              <p className="text-xs text-slate-500">No interactions recorded yet.</p>
            ) : (
              <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                {profile.recent_interactions.map((ev, i) => (
                  <div
                    key={`${ev.product_id}-${i}`}
                    className="flex items-center justify-between gap-2 p-2.5 rounded-xl bg-slate-950/70 border border-slate-800/70 text-xs"
                  >
                    <div className="min-w-0">
                      <div className="text-slate-200 font-medium truncate">{ev.product_title}</div>
                      <div className="text-[11px] text-slate-500">{ev.category}</div>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded-md font-semibold capitalize shrink-0 ${
                        ev.action === "love"
                          ? "bg-pink-500/15 text-pink-300"
                          : ev.action === "save"
                          ? "bg-cyan-500/15 text-cyan-300"
                          : ev.action === "not_interested"
                          ? "bg-rose-500/15 text-rose-300"
                          : "bg-slate-800 text-slate-300"
                      }`}
                    >
                      {ev.action.replace("_", " ")}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
