import React, { useEffect, useState, useCallback } from "react";
import {
  Sparkles,
  Bookmark,
  Brain,
  BarChart3,
  Compass,
  AlertCircle,
  Loader2,
  CheckCircle2,
  SlidersHorizontal,
} from "lucide-react";
import { api } from "./api/client";
import OnboardingModal from "./components/OnboardingModal";
import ProductCard from "./components/ProductCard";
import SmartMatchmakerBar from "./components/SmartMatchmakerBar";
import PreferenceProfilePanel from "./components/PreferenceProfilePanel";
import EvaluationDashboard from "./components/EvaluationDashboard";

const STORAGE_KEY = "smartshop_anon_user_id";

const CATEGORIES = [
  "All",
  "Smartphones & Tech",
  "Gaming & Esports",
  "College & Study",
  "Audio & Music",
  "Fitness & Wellness",
  "Work & Productivity",
  "Home & Smart Living",
  "Travel & Everyday Carry",
];

export default function App() {
  const [userId, setUserId] = useState(null);
  const [needsOnboarding, setNeedsOnboarding] = useState(false);
  const [availableInterests, setAvailableInterests] = useState([]);
  const [onboardingLoading, setOnboardingLoading] = useState(false);

  const [activeTab, setActiveTab] = useState("feed"); // feed | saved | profile | evaluation
  const [selectedCategory, setSelectedCategory] = useState("All");

  const [recommendations, setRecommendations] = useState([]);
  const [savedProducts, setSavedProducts] = useState([]);
  const [profile, setProfile] = useState(null);
  const [evaluation, setEvaluation] = useState(null);

  // Smart Matchmaker state
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResult, setSearchResult] = useState(null);
  const [searchLoading, setSearchLoading] = useState(false);

  const [loadingFeed, setLoadingFeed] = useState(true);
  const [evalLoading, setEvalLoading] = useState(false);
  const [busyProductId, setBusyProductId] = useState(null);
  const [resetting, setResetting] = useState(false);
  const [error, setError] = useState(null);
  const [toast, setToast] = useState(null);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3200);
  };

  const refreshFeedAndProfile = useCallback(async (uid, cat = selectedCategory) => {
    if (!uid) return;
    try {
      const [recs, saved, prof] = await Promise.all([
        api.getRecommendations(uid, 12, cat),
        api.getSavedProducts(uid),
        api.getProfile(uid),
      ]);
      setRecommendations(recs);
      setSavedProducts(saved);
      setProfile(prof);
    } catch (err) {
      setError(err.message);
    }
  }, [selectedCategory]);

  // Initialize anonymous session
  useEffect(() => {
    let mounted = true;
    async function init() {
      setLoadingFeed(true);
      setError(null);
      try {
        const storedId = localStorage.getItem(STORAGE_KEY);
        const [session, interestsRes] = await Promise.all([
          api.getOrCreateSession(storedId),
          api.getInterests(),
        ]);
        if (!mounted) return;
        localStorage.setItem(STORAGE_KEY, session.id);
        setUserId(session.id);
        setAvailableInterests(interestsRes.interests || []);
        setNeedsOnboarding(!session.onboarding_completed);
        await refreshFeedAndProfile(session.id, "All");
      } catch (err) {
        if (mounted) setError(err.message || "Failed to connect to backend API.");
      } finally {
        if (mounted) setLoadingFeed(false);
      }
    }
    init();
    return () => {
      mounted = false;
    };
  }, [refreshFeedAndProfile]);

  const handleOnboardingComplete = async (selectedInterests) => {
    setOnboardingLoading(true);
    setError(null);
    try {
      await api.completeOnboarding(userId, selectedInterests);
      setNeedsOnboarding(false);
      await refreshFeedAndProfile(userId, selectedCategory);
      showToast("AI feed personalized to your 3+ interests!");
    } catch (err) {
      setError(err.message);
    } finally {
      setOnboardingLoading(false);
    }
  };

  const handleCategoryChange = async (cat) => {
    setSelectedCategory(cat);
    setLoadingFeed(true);
    try {
      const recs = await api.getRecommendations(userId, 12, cat);
      setRecommendations(recs);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingFeed(false);
    }
  };

  const handleInteract = async (product, action) => {
    setBusyProductId(product.id);
    setError(null);
    try {
      await api.recordInteraction(userId, product.id, action, searchQuery || null);
      await refreshFeedAndProfile(userId, selectedCategory);

      if (searchResult && searchQuery) {
        const updatedSearch = await api.smartSearch(userId, searchQuery, 12);
        setSearchResult(updatedSearch);
      }

      if (action === "love") {
        showToast(`Loved "${product.title}" — Live Learning Engine boosted ${product.category}!`);
      } else if (action === "save") {
        showToast(`Saved "${product.title}" for later.`);
      } else if (action === "unsave") {
        showToast(`Removed "${product.title}" from saved.`);
      } else if (action === "not_interested") {
        showToast(`Skipped "${product.title}" — Feed adapted immediately.`);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyProductId(null);
    }
  };

  const handleSmartSearch = async (query) => {
    setSearchQuery(query);
    setSearchLoading(true);
    setError(null);
    try {
      const res = await api.smartSearch(userId, query, 12);
      setSearchResult(res);
      setActiveTab("feed");
    } catch (err) {
      setError(err.message);
    } finally {
      setSearchLoading(false);
    }
  };

  const handleClearSearch = () => {
    setSearchQuery("");
    setSearchResult(null);
  };

  const loadEvaluation = async () => {
    setEvalLoading(true);
    setError(null);
    try {
      const ev = await api.getEvaluation(5);
      setEvaluation(ev);
    } catch (err) {
      setError(err.message);
    } finally {
      setEvalLoading(false);
    }
  };

  const handleTabChange = (tab) => {
    setActiveTab(tab);
    if (tab === "evaluation" && !evaluation) {
      loadEvaluation();
    }
  };

  const handleResetProfile = async () => {
    setResetting(true);
    try {
      await api.resetProfile(userId);
      setSearchResult(null);
      setSearchQuery("");
      setNeedsOnboarding(true);
      await refreshFeedAndProfile(userId, "All");
      showToast("Profile reset! Select 3 new interests.");
    } catch (err) {
      setError(err.message);
    } finally {
      setResetting(false);
    }
  };

  const displayedProducts = searchResult ? searchResult.products : recommendations;

  return (
    <div className="min-h-screen bg-[#050814] text-slate-100 flex flex-col">
      {/* Ambient background glow */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute -top-40 left-1/4 w-[500px] h-[500px] bg-blue-600/10 rounded-full blur-[120px]" />
        <div className="absolute top-1/3 -right-32 w-[420px] h-[420px] bg-purple-600/10 rounded-full blur-[120px]" />
      </div>

      {/* Onboarding Modal */}
      {needsOnboarding && availableInterests.length > 0 && (
        <OnboardingModal
          interests={availableInterests}
          onComplete={handleOnboardingComplete}
          loading={onboardingLoading}
        />
      )}

      {/* Toast Notification */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 flex items-center gap-2.5 px-4 py-3 rounded-2xl bg-slate-900/95 border border-cyan-500/40 text-cyan-200 text-xs sm:text-sm shadow-2xl shadow-cyan-500/20 backdrop-blur-xl animate-bounce">
          <CheckCircle2 className="w-4 h-4 text-cyan-400 shrink-0" />
          <span>{toast}</span>
        </div>
      )}

      {/* Top Navigation */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#050814]/85 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-cyan-500 via-blue-600 to-purple-600 flex items-center justify-center shadow-lg shadow-blue-500/25">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="font-display font-bold text-base sm:text-lg text-white leading-tight">
                  Smart Personalized <span className="gradient-text">Product Recommender</span>
                </h1>
                <p className="text-[11px] sm:text-xs text-slate-400">
                  Not Just Recommendations. Intelligent Shopping That Evolves With You.
                </p>
              </div>
            </div>
          </div>

          {/* Nav Tabs */}
          <nav className="flex items-center gap-1.5 overflow-x-auto pb-1 lg:pb-0">
            <button
              type="button"
              onClick={() => handleTabChange("feed")}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all shrink-0 ${
                activeTab === "feed"
                  ? "bg-blue-600/20 text-cyan-300 border border-cyan-500/40"
                  : "text-slate-400 hover:text-white hover:bg-slate-900"
              }`}
            >
              <Compass className="w-3.5 h-3.5" />
              For You
            </button>

            <button
              type="button"
              onClick={() => handleTabChange("saved")}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all shrink-0 ${
                activeTab === "saved"
                  ? "bg-blue-600/20 text-cyan-300 border border-cyan-500/40"
                  : "text-slate-400 hover:text-white hover:bg-slate-900"
              }`}
            >
              <Bookmark className="w-3.5 h-3.5" />
              Saved ({savedProducts.length})
            </button>

            <button
              type="button"
              onClick={() => handleTabChange("profile")}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all shrink-0 ${
                activeTab === "profile"
                  ? "bg-purple-600/20 text-purple-300 border border-purple-500/40"
                  : "text-slate-400 hover:text-white hover:bg-slate-900"
              }`}
            >
              <Brain className="w-3.5 h-3.5" />
              AI Profile
              {profile && profile.interaction_count > 0 && (
                <span className="px-1.5 py-0.2 rounded-full bg-purple-500/30 text-[10px]">
                  {profile.interaction_count}
                </span>
              )}
            </button>

            <button
              type="button"
              onClick={() => handleTabChange("evaluation")}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all shrink-0 ${
                activeTab === "evaluation"
                  ? "bg-emerald-600/20 text-emerald-300 border border-emerald-500/40"
                  : "text-slate-400 hover:text-white hover:bg-slate-900"
              }`}
            >
              <BarChart3 className="w-3.5 h-3.5" />
              ML Evaluation
            </button>
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="relative z-10 flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 space-y-6">
        {error && (
          <div className="flex items-center gap-3 p-4 rounded-2xl bg-rose-500/10 border border-rose-500/40 text-rose-200 text-sm">
            <AlertCircle className="w-5 h-5 text-rose-400 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {activeTab === "feed" && (
          <>
            {/* Smart Matchmaker NLP Search */}
            <SmartMatchmakerBar
              onSearch={handleSmartSearch}
              onClear={handleClearSearch}
              parsedIntent={searchResult?.intent || null}
              loading={searchLoading}
              activeQuery={searchQuery}
            />

            {/* Category Filter Pills (shown when not in search mode) */}
            {!searchResult && (
              <div className="flex items-center gap-2 overflow-x-auto pb-1">
                <span className="inline-flex items-center gap-1.5 text-xs text-slate-400 mr-1 shrink-0">
                  <SlidersHorizontal className="w-3.5 h-3.5" />
                  Filter:
                </span>
                {CATEGORIES.map((cat) => (
                  <button
                    key={cat}
                    type="button"
                    onClick={() => handleCategoryChange(cat)}
                    className={`px-3.5 py-1.5 rounded-full text-xs font-medium transition-all shrink-0 ${
                      selectedCategory === cat
                        ? "bg-gradient-to-r from-blue-600 to-purple-600 text-white shadow-md shadow-blue-500/20"
                        : "bg-slate-900/70 border border-slate-800 text-slate-300 hover:border-slate-700"
                    }`}
                  >
                    {cat}
                  </button>
                ))}
              </div>
            )}

            {/* Section Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <h2 className="font-display text-xl font-bold text-white">
                  {searchResult
                    ? `Smart Matchmaker Results (${searchResult.total_matches})`
                    : "Personalized For You"}
                </h2>
                <p className="text-xs text-slate-400">
                  {searchResult
                    ? searchResult.intent.intent_summary
                    : profile
                    ? `Active Persona: ${profile.top_persona_label} • Hybrid TF-IDF + Collaborative + Diversity Ranking`
                    : "Hybrid AI Recommendations"}
                </p>
              </div>
              {searchResult && (
                <button
                  type="button"
                  onClick={handleClearSearch}
                  className="text-xs text-cyan-400 hover:text-cyan-300 font-semibold self-start sm:self-auto"
                >
                  ← Back to Personalized Feed
                </button>
              )}
            </div>

            {/* Product Grid */}
            {loadingFeed || searchLoading ? (
              <div className="flex flex-col items-center justify-center py-20 text-slate-400 gap-3">
                <Loader2 className="w-8 h-8 animate-spin text-cyan-400" />
                <span className="text-sm">Running Hybrid ML Recommendation Engine...</span>
              </div>
            ) : displayedProducts.length === 0 ? (
              <div className="glass-panel rounded-3xl p-12 text-center">
                <p className="text-slate-300 font-medium">
                  No products matched your exact budget or filters.
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Try increasing your budget or clearing the search query.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
                {displayedProducts.map((p) => (
                  <ProductCard
                    key={p.id}
                    product={p}
                    onInteract={handleInteract}
                    busyId={busyProductId}
                  />
                ))}
              </div>
            )}
          </>
        )}

        {activeTab === "saved" && (
          <div className="space-y-5">
            <div>
              <h2 className="font-display text-2xl font-bold text-white">
                Saved for Later ({savedProducts.length})
              </h2>
              <p className="text-xs text-slate-400 mt-1">
                Products you bookmarked are factored into your Live Learning preference profile.
              </p>
            </div>
            {savedProducts.length === 0 ? (
              <div className="glass-panel rounded-3xl p-12 text-center text-slate-400">
                <Bookmark className="w-10 h-10 mx-auto text-slate-600 mb-3" />
                <p className="font-medium text-slate-300">No saved products yet</p>
                <p className="text-xs text-slate-500 mt-1">
                  Click "Save" on any product card to bookmark it here.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
                {savedProducts.map((p) => (
                  <ProductCard
                    key={p.id}
                    product={p}
                    onInteract={handleInteract}
                    busyId={busyProductId}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === "profile" && (
          <PreferenceProfilePanel
            profile={profile}
            onReset={handleResetProfile}
            resetting={resetting}
          />
        )}

        {activeTab === "evaluation" && (
          <EvaluationDashboard
            evaluation={evaluation}
            loading={evalLoading}
            onRefresh={loadEvaluation}
          />
        )}
      </main>
    </div>
  );
}
