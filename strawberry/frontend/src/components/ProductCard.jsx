import React, { useState } from "react";
import {
  Heart,
  Bookmark,
  ThumbsDown,
  Star,
  Sparkles,
  ChevronDown,
  ChevronUp,
} from "lucide-react";

export default function ProductCard({ product, onInteract, busyId }) {
  const [showScores, setShowScores] = useState(false);
  const [imgError, setImgError] = useState(false);

  const isBusy = busyId === product.id;
  const discount =
    product.original_price && product.original_price > product.price
      ? Math.round(((product.original_price - product.price) / product.original_price) * 100)
      : null;

  return (
    <div className="glass-card rounded-2xl overflow-hidden flex flex-col group">
      {/* Image */}
      <div className="relative h-48 bg-slate-900 overflow-hidden">
        {!imgError ? (
          <img
            src={product.image_url}
            alt={product.title}
            onError={() => setImgError(true)}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
            loading="lazy"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-slate-800 to-slate-950 text-slate-500 text-xs">
            {product.category}
          </div>
        )}
        <div className="absolute inset-0 bg-gradient-to-t from-slate-950/90 via-transparent to-transparent" />

        {/* Top badges */}
        <div className="absolute top-3 left-3 right-3 flex items-center justify-between gap-2">
          <span className="px-2.5 py-1 rounded-full text-[11px] font-medium bg-slate-950/80 backdrop-blur-md text-cyan-300 border border-cyan-500/30 truncate">
            {product.category}
          </span>
          {discount && (
            <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-purple-600/90 text-white shadow">
              -{discount}%
            </span>
          )}
        </div>

        {/* Bottom brand & rating */}
        <div className="absolute bottom-2.5 left-3 right-3 flex items-center justify-between text-xs">
          <span className="font-medium text-slate-200 bg-slate-950/70 px-2 py-0.5 rounded-md backdrop-blur-sm">
            {product.brand}
          </span>
          <span className="inline-flex items-center gap-1 bg-slate-950/75 px-2 py-0.5 rounded-md text-amber-400 font-semibold backdrop-blur-sm">
            <Star className="w-3.5 h-3.5 fill-amber-400" />
            {product.rating.toFixed(1)}
            <span className="text-slate-400 font-normal">({product.review_count})</span>
          </span>
        </div>
      </div>

      {/* Body */}
      <div className="p-4 flex-1 flex flex-col">
        <h3 className="font-display font-semibold text-base text-white leading-snug line-clamp-2 group-hover:text-cyan-300 transition-colors">
          {product.title}
        </h3>
        <p className="text-xs text-slate-400 mt-1.5 line-clamp-2 flex-1">
          {product.description}
        </p>

        {/* AI Reason Pill */}
        {product.reason && (
          <div className="mt-3 flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-xl bg-blue-500/10 border border-blue-500/20 text-[11px] text-blue-300">
            <span className="inline-flex items-center gap-1.5 truncate">
              <Sparkles className="w-3 h-3 text-cyan-400 shrink-0" />
              <span className="truncate">{product.reason}</span>
            </span>
            {product.score_breakdown && (
              <button
                type="button"
                onClick={() => setShowScores((s) => !s)}
                className="text-cyan-400 hover:text-cyan-300 shrink-0 inline-flex items-center gap-0.5 font-medium"
                title="View Hybrid ML Score Breakdown"
              >
                {Math.round(product.score_breakdown.final_score * 100)}%
                {showScores ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              </button>
            )}
          </div>
        )}

        {/* Expandable ML Score Breakdown */}
        {showScores && product.score_breakdown && (
          <div className="mt-2 p-2.5 rounded-xl bg-slate-950/90 border border-slate-800 text-[11px] space-y-1 text-slate-300">
            <div className="flex justify-between">
              <span className="text-slate-400">Content (TF-IDF):</span>
              <span className="font-mono text-cyan-400">{product.score_breakdown.content_score}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Collaborative (CF):</span>
              <span className="font-mono text-purple-400">{product.score_breakdown.collaborative_score}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Preference Boost:</span>
              <span className="font-mono text-blue-400">{product.score_breakdown.preference_boost}</span>
            </div>
            {product.score_breakdown.intent_match_score > 0 && (
              <div className="flex justify-between">
                <span className="text-slate-400">NLP Intent Match:</span>
                <span className="font-mono text-emerald-400">{product.score_breakdown.intent_match_score}</span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-slate-400">Diversity Penalty:</span>
              <span className="font-mono text-amber-400">-{product.score_breakdown.diversity_penalty}</span>
            </div>
          </div>
        )}

        {/* Price */}
        <div className="mt-3.5 flex items-baseline gap-2">
          <span className="font-display text-xl font-bold text-white">
            ₹{product.price.toLocaleString("en-IN")}
          </span>
          {product.original_price && product.original_price > product.price && (
            <span className="text-xs text-slate-500 line-through">
              ₹{product.original_price.toLocaleString("en-IN")}
            </span>
          )}
        </div>

        {/* Live Learning Action Buttons */}
        <div className="mt-3.5 pt-3 border-t border-slate-800/80 grid grid-cols-3 gap-2">
          <button
            type="button"
            disabled={isBusy}
            onClick={() => onInteract(product, "love")}
            className={`flex items-center justify-center gap-1.5 py-2 px-2 rounded-xl text-xs font-medium border transition-all ${
              product.is_loved
                ? "bg-pink-500/20 border-pink-500/60 text-pink-300 shadow-sm shadow-pink-500/20"
                : "bg-slate-900/80 border-slate-800 text-slate-300 hover:border-pink-500/40 hover:text-pink-300"
            }`}
          >
            <Heart className={`w-3.5 h-3.5 ${product.is_loved ? "fill-pink-400 text-pink-400" : ""}`} />
            <span>Love It</span>
          </button>

          <button
            type="button"
            disabled={isBusy}
            onClick={() => onInteract(product, product.is_saved ? "unsave" : "save")}
            className={`flex items-center justify-center gap-1.5 py-2 px-2 rounded-xl text-xs font-medium border transition-all ${
              product.is_saved
                ? "bg-cyan-500/20 border-cyan-500/60 text-cyan-300 shadow-sm shadow-cyan-500/20"
                : "bg-slate-900/80 border-slate-800 text-slate-300 hover:border-cyan-500/40 hover:text-cyan-300"
            }`}
          >
            <Bookmark className={`w-3.5 h-3.5 ${product.is_saved ? "fill-cyan-400 text-cyan-400" : ""}`} />
            <span>{product.is_saved ? "Saved" : "Save"}</span>
          </button>

          <button
            type="button"
            disabled={isBusy}
            onClick={() => onInteract(product, "not_interested")}
            className="flex items-center justify-center gap-1.5 py-2 px-2 rounded-xl text-xs font-medium border bg-slate-900/80 border-slate-800 text-slate-400 hover:border-rose-500/40 hover:text-rose-300 hover:bg-rose-500/10 transition-all"
            title="Not Interested (adapts your recommendations immediately)"
          >
            <ThumbsDown className="w-3.5 h-3.5" />
            <span>Skip</span>
          </button>
        </div>
      </div>
    </div>
  );
}
