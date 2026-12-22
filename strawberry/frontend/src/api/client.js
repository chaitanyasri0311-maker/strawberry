const API_BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err.detail) {
        detail = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => request("/health"),
  getInterests: () => request("/interests"),
  getOrCreateSession: (userId) =>
    request(`/users/session${userId ? `?user_id=${encodeURIComponent(userId)}` : ""}`, {
      method: "POST",
    }),
  completeOnboarding: (userId, interests) =>
    request("/users/onboarding", {
      method: "POST",
      body: JSON.stringify({ user_id: userId, interests }),
    }),
  getRecommendations: (userId, limit = 12, category = "All") => {
    const params = new URLSearchParams({ user_id: userId, limit: String(limit) });
    if (category && category !== "All") params.append("category", category);
    return request(`/recommendations?${params.toString()}`);
  },
  smartSearch: (userId, query, limit = 12) =>
    request("/search/smart", {
      method: "POST",
      body: JSON.stringify({ user_id: userId, query, limit }),
    }),
  recordInteraction: (userId, productId, action, contextQuery = null) =>
    request("/interactions", {
      method: "POST",
      body: JSON.stringify({
        user_id: userId,
        product_id: productId,
        action,
        context_query: contextQuery,
      }),
    }),
  getSavedProducts: (userId) => request(`/users/${encodeURIComponent(userId)}/saved`),
  getProfile: (userId) => request(`/users/${encodeURIComponent(userId)}/profile`),
  resetProfile: (userId) =>
    request(`/users/${encodeURIComponent(userId)}/reset`, { method: "POST" }),
  getProducts: (userId, category = "All") => {
    const params = new URLSearchParams();
    if (userId) params.append("user_id", userId);
    if (category && category !== "All") params.append("category", category);
    return request(`/products?${params.toString()}`);
  },
  getEvaluation: (k = 5) => request(`/evaluation?k=${k}`),
};
