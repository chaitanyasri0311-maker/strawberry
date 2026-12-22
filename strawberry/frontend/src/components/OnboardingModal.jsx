import React, { useState } from "react";
import {
  Sparkles,
  Smartphone,
  Gamepad2,
  GraduationCap,
  Headphones,
  Dumbbell,
  Laptop,
  Home,
  Compass,
  Check,
  ArrowRight,
} from "lucide-react";

const ICON_MAP = {
  smartphone: Smartphone,
  gamepad: Gamepad2,
  "graduation-cap": GraduationCap,
  headphones: Headphones,
  dumbbell: Dumbbell,
  laptop: Laptop,
  home: Home,
  compass: Compass,
};

export default function OnboardingModal({ interests, onComplete, loading }) {
  const [selected, setSelected] = useState([]);

  const toggle = (id) => {
    setSelected((prev) =>
      prev.includes(id)
        ? prev.filter((item) => item !== id)
        : prev.length < 6
        ? [...prev, id]
        : prev
    );
  };

  const canSubmit = selected.length >= 3 && !loading;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-md p-4 overflow-y-auto">
      <div className="relative w-full max-w-3xl rounded-3xl bg-slate-950 border border-slate-800 shadow-2xl shadow-blue-500/10 p-6 sm:p-8 my-8">
        <div className="absolute -top-20 -right-20 w-56 h-56 bg-purple-600/20 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-20 -left-20 w-56 h-56 bg-cyan-500/20 rounded-full blur-3xl pointer-events-none" />

        <div className="relative">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 text-xs font-medium mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            Cold-Start Personalization
          </div>
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-white">
            Tell us what excites you
          </h2>
          <p className="text-slate-400 mt-1.5 text-sm sm:text-base">
            Select <span className="text-cyan-400 font-semibold">at least 3 interests</span> so our hybrid AI engine can personalize your feed from your very first visit.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-6">
            {interests.map((item) => {
              const Icon = ICON_MAP[item.icon] || Sparkles;
              const isSelected = selected.includes(item.id);
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => toggle(item.id)}
                  className={`group flex items-start gap-3.5 p-4 rounded-2xl border text-left transition-all duration-200 ${
                    isSelected
                      ? "bg-gradient-to-br from-blue-600/20 via-purple-600/15 to-cyan-500/10 border-cyan-400/70 shadow-lg shadow-cyan-500/10"
                      : "bg-slate-900/60 border-slate-800 hover:border-slate-700 hover:bg-slate-900"
                  }`}
                >
                  <div
                    className={`p-2.5 rounded-xl shrink-0 transition-colors ${
                      isSelected
                        ? "bg-cyan-500/20 text-cyan-300"
                        : "bg-slate-800 text-slate-400 group-hover:text-slate-200"
                    }`}
                  >
                    <Icon className="w-5 h-5" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-sm text-white truncate">
                        {item.label}
                      </span>
                      <span
                        className={`w-5 h-5 rounded-full flex items-center justify-center border transition-all ${
                          isSelected
                            ? "bg-cyan-500 border-cyan-400 text-slate-950"
                            : "border-slate-700 bg-slate-950"
                        }`}
                      >
                        {isSelected && <Check className="w-3 h-3 stroke-[3]" />}
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 mt-1 line-clamp-2">
                      {item.description}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>

          <div className="mt-7 flex flex-col sm:flex-row items-center justify-between gap-4 pt-5 border-t border-slate-800/80">
            <div className="text-sm text-slate-400">
              Selected:{" "}
              <span className={selected.length >= 3 ? "text-cyan-400 font-semibold" : "text-amber-400 font-semibold"}>
                {selected.length} / 3 minimum
              </span>
            </div>
            <button
              type="button"
              disabled={!canSubmit}
              onClick={() => onComplete(selected)}
              className={`w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl font-semibold text-sm transition-all ${
                canSubmit
                  ? "btn-primary cursor-pointer"
                  : "bg-slate-800 text-slate-500 cursor-not-allowed"
              }`}
            >
              {loading ? "Initializing AI Feed..." : "Launch My Smart Feed"}
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
