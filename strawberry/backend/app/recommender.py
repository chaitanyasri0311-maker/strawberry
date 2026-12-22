from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from .models import (
    AnonymousUser,
    Product,
    SavedProduct,
    UserInteraction,
    UserInterest,
    UserPreferenceProfile,
)
from .nlp_intent import extract_intent
from .schemas import ProductOut, ScoreBreakdown, SmartSearchResponse


def _build_product_corpus(p: Product) -> str:
    tags = " ".join(p.tags or [])
    occasions = " ".join(p.occasions or [])
    return f"{p.title} {p.category} {p.sub_category} {p.brand} {p.description} {tags} {occasions}"


class HybridRecommender:
    """
    Hybrid recommendation engine combining:
    - Content-based filtering (TF-IDF + Cosine Similarity)
    - Collaborative filtering (User-User Cosine Similarity over interaction matrix)
    - Popularity-based scoring (Cold-start & baseline)
    - Live preference profile boosting
    - MMR-inspired diversity re-ranking
    """

    def __init__(self, products: List[Product]):
        self.products = products
        self.product_ids = [p.id for p in products]
        self.id_to_idx = {pid: idx for idx, pid in enumerate(self.product_ids)}

        if not products:
            self.vectorizer = None
            self.tfidf_matrix = None
            self.item_sim_matrix = np.zeros((0, 0))
            return

        corpus = [_build_product_corpus(p) for p in products]
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", max_features=3000)
        self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
        self.item_sim_matrix = cosine_similarity(self.tfidf_matrix)

    def _compute_popularity_scores(self) -> np.ndarray:
        if not self.products:
            return np.array([])
        raw = np.array([
            0.6 * p.popularity_score + 0.4 * (p.rating / 5.0) * min(1.0, np.log1p(p.review_count) / 8.0)
            for p in self.products
        ])
        max_val = raw.max() if raw.max() > 0 else 1.0
        return raw / max_val

    def _compute_content_scores(
        self,
        loved_ids: List[str],
        saved_ids: List[str],
        disliked_ids: List[str],
        interests: List[str],
    ) -> np.ndarray:
        n = len(self.products)
        if n == 0 or self.tfidf_matrix is None:
            return np.zeros(n)

        scores = np.zeros(n)
        has_signal = False

        # Positive interaction vectors
        for pid in loved_ids:
            if pid in self.id_to_idx:
                scores += 1.0 * self.item_sim_matrix[self.id_to_idx[pid]]
                has_signal = True

        for pid in saved_ids:
            if pid in self.id_to_idx:
                scores += 0.7 * self.item_sim_matrix[self.id_to_idx[pid]]
                has_signal = True

        # Negative interaction penalty
        for pid in disliked_ids:
            if pid in self.id_to_idx:
                scores -= 0.85 * self.item_sim_matrix[self.id_to_idx[pid]]

        # Interest text vector (especially important for cold-start)
        if interests and self.vectorizer is not None:
            interest_query = " ".join(interests)
            q_vec = self.vectorizer.transform([interest_query])
            interest_sim = cosine_similarity(q_vec, self.tfidf_matrix).flatten()
            weight = 1.2 if not has_signal else 0.45
            scores += weight * interest_sim

        # Normalize to [0, 1]
        scores = np.clip(scores, 0.0, None)
        max_val = scores.max()
        if max_val > 0:
            scores = scores / max_val
        return scores

    def _compute_collaborative_scores(
        self,
        user_id: str,
        interactions_df: pd.DataFrame,
    ) -> np.ndarray:
        n = len(self.products)
        if n == 0 or interactions_df.empty or user_id not in interactions_df["user_id"].values:
            return np.zeros(n)

        # Build User-Item matrix
        pivot = interactions_df.pivot_table(
            index="user_id",
            columns="product_id",
            values="weight",
            aggfunc="sum",
            fill_value=0.0,
        )
        # Ensure all product columns exist
        pivot = pivot.reindex(columns=self.product_ids, fill_value=0.0)

        if user_id not in pivot.index or len(pivot) < 2:
            return np.zeros(n)

        target_vec = pivot.loc[user_id].values.reshape(1, -1)
        if np.linalg.norm(target_vec) == 0:
            return np.zeros(n)

        other_users = pivot.drop(index=user_id)
        if other_users.empty:
            return np.zeros(n)

        sims = cosine_similarity(target_vec, other_users.values).flatten()
        # Keep positive-similarity neighbors
        pos_mask = sims > 0.05
        if not np.any(pos_mask):
            return np.zeros(n)

        weighted_sum = np.dot(sims[pos_mask], other_users.values[pos_mask])
        sim_sum = np.sum(sims[pos_mask])
        cf_scores = weighted_sum / (sim_sum if sim_sum > 0 else 1.0)
        cf_scores = np.clip(cf_scores, 0.0, None)
        max_val = cf_scores.max()
        if max_val > 0:
            cf_scores = cf_scores / max_val
        return cf_scores

    def _compute_preference_boost(
        self,
        profile: Optional[UserPreferenceProfile],
        interests: List[str],
    ) -> np.ndarray:
        n = len(self.products)
        boosts = np.zeros(n)
        if n == 0:
            return boosts

        cat_w = (profile.category_weights or {}) if profile else {}
        tag_w = (profile.tag_weights or {}) if profile else {}
        occ_w = (profile.occasion_weights or {}) if profile else {}
        avg_price = profile.avg_price_affinity if profile else None

        for idx, p in enumerate(self.products):
            score = 0.0
            # Category weight
            if p.category in cat_w:
                score += cat_w[p.category] * 0.55
            elif p.category in interests:
                score += 0.65

            # Tag weights
            for t in (p.tags or []):
                if t in tag_w:
                    score += tag_w[t] * 0.25

            # Occasion weights
            for o in (p.occasions or []):
                if o in occ_w:
                    score += occ_w[o] * 0.25

            # Gentle price affinity bonus
            if avg_price and avg_price > 0:
                price_ratio = abs(p.price - avg_price) / max(avg_price, 1000.0)
                if price_ratio < 0.4:
                    score += 0.2

            boosts[idx] = max(0.0, score)

        max_val = boosts.max()
        if max_val > 0:
            boosts = boosts / max_val
        return boosts

    def _apply_diversity_rerank(
        self,
        candidate_indices: List[int],
        base_scores: np.ndarray,
        limit: int,
        diversity_lambda: float = 0.22,
    ) -> Tuple[List[int], Dict[int, float]]:
        selected: List[int] = []
        penalties: Dict[int, float] = {}
        remaining = list(candidate_indices)
        category_counts: Dict[str, int] = {}

        while remaining and len(selected) < limit:
            best_idx = None
            best_mmr = -1e9
            best_penalty = 0.0

            for idx in remaining:
                sim_penalty = 0.0
                if selected and self.item_sim_matrix.size > 0:
                    sim_penalty = float(np.max(self.item_sim_matrix[idx, selected]))

                cat = self.products[idx].category
                cat_count = category_counts.get(cat, 0)
                cat_penalty = 0.08 * cat_count if cat_count >= 2 else 0.0

                total_penalty = diversity_lambda * sim_penalty + cat_penalty
                mmr_score = float(base_scores[idx]) - total_penalty

                if mmr_score > best_mmr:
                    best_mmr = mmr_score
                    best_idx = idx
                    best_penalty = total_penalty

            if best_idx is None:
                break
            selected.append(best_idx)
            penalties[best_idx] = round(best_penalty, 4)
            remaining.remove(best_idx)
            cat = self.products[best_idx].category
            category_counts[cat] = category_counts.get(cat, 0) + 1

        return selected, penalties

    def recommend_for_user(
        self,
        db: Session,
        user_id: str,
        limit: int = 12,
        category_filter: Optional[str] = None,
        exclude_interacted: bool = False,
    ) -> List[ProductOut]:
        if not self.products:
            return []

        user_interests = [
            ui.interest for ui in db.query(UserInterest).filter(UserInterest.user_id == user_id).all()
        ]
        profile = db.query(UserPreferenceProfile).filter(UserPreferenceProfile.user_id == user_id).first()
        saved_ids = [
            sp.product_id for sp in db.query(SavedProduct).filter(SavedProduct.user_id == user_id).all()
        ]
        loved_ids = list(profile.loved_product_ids or []) if profile else []
        disliked_ids = set(profile.disliked_product_ids or []) if profile else set()
        interaction_count = profile.interaction_count if profile else 0

        # Fetch all interactions for CF
        all_interactions = db.query(
            UserInteraction.user_id,
            UserInteraction.product_id,
            UserInteraction.weight,
        ).all()
        interactions_df = pd.DataFrame(
            all_interactions, columns=["user_id", "product_id", "weight"]
        ) if all_interactions else pd.DataFrame(columns=["user_id", "product_id", "weight"])

        pop_scores = self._compute_popularity_scores()
        content_scores = self._compute_content_scores(loved_ids, saved_ids, list(disliked_ids), user_interests)
        cf_scores = self._compute_collaborative_scores(user_id, interactions_df)
        pref_boosts = self._compute_preference_boost(profile, user_interests)

        # Adaptive hybrid weights: shift from popularity -> personalization as user interacts
        maturity = min(1.0, interaction_count / 6.0)
        w_content = 0.35 + 0.10 * maturity
        w_cf = 0.10 + 0.20 * maturity
        w_pop = 0.35 - 0.25 * maturity
        w_pref = 0.20 - 0.05 * maturity

        combined = (
            w_content * content_scores
            + w_cf * cf_scores
            + w_pop * pop_scores
            + w_pref * pref_boosts
        )

        # Candidate filtering
        candidates = []
        for idx, p in enumerate(self.products):
            if p.id in disliked_ids:
                continue
            if exclude_interacted and (p.id in loved_ids or p.id in saved_ids):
                continue
            if category_filter and category_filter != "All" and p.category != category_filter:
                continue
            candidates.append(idx)

        selected_indices, penalties = self._apply_diversity_rerank(candidates, combined, limit)

        results: List[ProductOut] = []
        for idx in selected_indices:
            p = self.products[idx]
            pen = penalties.get(idx, 0.0)
            final_s = max(0.0, float(combined[idx]) - pen)

            # Build concise explanation
            reasons = []
            if pref_boosts[idx] > 0.45:
                reasons.append(f"Matches your {p.category} affinity")
            if content_scores[idx] > 0.4:
                reasons.append("Similar to items you loved")
            if cf_scores[idx] > 0.35:
                reasons.append("Popular with similar shoppers")
            if not reasons:
                reasons.append("Trending in catalog")

            results.append(
                ProductOut(
                    id=p.id,
                    title=p.title,
                    description=p.description,
                    category=p.category,
                    sub_category=p.sub_category,
                    brand=p.brand,
                    price=p.price,
                    original_price=p.original_price,
                    rating=p.rating,
                    review_count=p.review_count,
                    popularity_score=p.popularity_score,
                    image_url=p.image_url,
                    tags=p.tags or [],
                    occasions=p.occasions or [],
                    is_loved=p.id in loved_ids,
                    is_saved=p.id in saved_ids,
                    is_not_interested=p.id in disliked_ids,
                    reason=" • ".join(reasons[:2]),
                    score_breakdown=ScoreBreakdown(
                        content_score=round(float(content_scores[idx]), 3),
                        collaborative_score=round(float(cf_scores[idx]), 3),
                        popularity_score=round(float(pop_scores[idx]), 3),
                        preference_boost=round(float(pref_boosts[idx]), 3),
                        diversity_penalty=round(pen, 3),
                        final_score=round(final_s, 3),
                    ),
                )
            )

        return results

    def smart_search(
        self,
        db: Session,
        user_id: str,
        query: str,
        limit: int = 12,
    ) -> SmartSearchResponse:
        intent = extract_intent(query)

        user_interests = [
            ui.interest for ui in db.query(UserInterest).filter(UserInterest.user_id == user_id).all()
        ]
        profile = db.query(UserPreferenceProfile).filter(UserPreferenceProfile.user_id == user_id).first()
        saved_ids = [
            sp.product_id for sp in db.query(SavedProduct).filter(SavedProduct.user_id == user_id).all()
        ]
        loved_ids = list(profile.loved_product_ids or []) if profile else []
        disliked_ids = set(profile.disliked_product_ids or []) if profile else set()

        # Filter by budget & exclude disliked
        filtered_indices = []
        for idx, p in enumerate(self.products):
            if p.id in disliked_ids:
                continue
            if intent.max_budget is not None and p.price > intent.max_budget:
                continue
            if intent.min_budget is not None and p.price < intent.min_budget:
                continue
            filtered_indices.append(idx)

        if not filtered_indices:
            return SmartSearchResponse(intent=intent, products=[], total_matches=0)

        # Compute semantic intent match via TF-IDF
        enriched_query = " ".join(
            [query] + intent.keywords + intent.detected_occasions + intent.detected_categories
        )
        if self.vectorizer is not None and self.tfidf_matrix is not None:
            q_vec = self.vectorizer.transform([enriched_query])
            query_sims = cosine_similarity(q_vec, self.tfidf_matrix).flatten()
        else:
            query_sims = np.zeros(len(self.products))

        pop_scores = self._compute_popularity_scores()
        pref_boosts = self._compute_preference_boost(profile, user_interests)
        content_scores = self._compute_content_scores(loved_ids, saved_ids, list(disliked_ids), user_interests)

        intent_scores = np.zeros(len(self.products))
        for idx in filtered_indices:
            p = self.products[idx]
            s = float(query_sims[idx]) * 1.4
            if p.category in intent.detected_categories:
                s += 0.55
            p_occasions = set(p.occasions or [])
            occ_overlap = len(p_occasions.intersection(set(intent.detected_occasions)))
            if occ_overlap > 0:
                s += 0.45 * min(2, occ_overlap)
            # Keyword exact match boost in title/tags
            text_blob = f"{p.title} {' '.join(p.tags or [])}".lower()
            kw_hits = sum(1 for kw in intent.keywords if kw in text_blob)
            s += 0.25 * min(3, kw_hits)
            intent_scores[idx] = s

        max_int = intent_scores.max()
        if max_int > 0:
            intent_scores = intent_scores / max_int

        # Combine current intent (65%) + historical personalization (25%) + popularity (10%)
        combined = 0.65 * intent_scores + 0.15 * pref_boosts + 0.10 * content_scores + 0.10 * pop_scores

        # Sort filtered indices by combined score
        ranked_indices = sorted(filtered_indices, key=lambda i: combined[i], reverse=True)[:limit]

        results: List[ProductOut] = []
        for idx in ranked_indices:
            p = self.products[idx]
            reasons = []
            if intent.detected_occasions and set(p.occasions or []).intersection(intent.detected_occasions):
                matched_occ = list(set(p.occasions or []).intersection(intent.detected_occasions))[0]
                reasons.append(f"Great for {matched_occ}")
            if intent.max_budget is not None:
                reasons.append(f"Within ₹{int(intent.max_budget):,} budget")
            if pref_boosts[idx] > 0.35:
                reasons.append("Personalized to your taste")

            results.append(
                ProductOut(
                    id=p.id,
                    title=p.title,
                    description=p.description,
                    category=p.category,
                    sub_category=p.sub_category,
                    brand=p.brand,
                    price=p.price,
                    original_price=p.original_price,
                    rating=p.rating,
                    review_count=p.review_count,
                    popularity_score=p.popularity_score,
                    image_url=p.image_url,
                    tags=p.tags or [],
                    occasions=p.occasions or [],
                    is_loved=p.id in loved_ids,
                    is_saved=p.id in saved_ids,
                    is_not_interested=p.id in disliked_ids,
                    reason=" • ".join(reasons[:2]) if reasons else "Best semantic match",
                    score_breakdown=ScoreBreakdown(
                        content_score=round(float(content_scores[idx]), 3),
                        popularity_score=round(float(pop_scores[idx]), 3),
                        preference_boost=round(float(pref_boosts[idx]), 3),
                        intent_match_score=round(float(intent_scores[idx]), 3),
                        final_score=round(float(combined[idx]), 3),
                    ),
                )
            )

        return SmartSearchResponse(
            intent=intent,
            products=results,
            total_matches=len(filtered_indices),
        )


def ensure_user_exists(db: Session, user_id: str) -> AnonymousUser:
    user = db.query(AnonymousUser).filter(AnonymousUser.id == user_id).first()
    if not user:
        user = AnonymousUser(id=user_id, onboarding_completed=False)
        db.add(user)
        db.commit()
        db.refresh(user)
    profile = db.query(UserPreferenceProfile).filter(UserPreferenceProfile.user_id == user_id).first()
    if not profile:
        profile = UserPreferenceProfile(
            user_id=user_id,
            category_weights={},
            tag_weights={},
            occasion_weights={},
            disliked_product_ids=[],
            loved_product_ids=[],
            interaction_count=0,
        )
        db.add(profile)
        db.commit()
    return user


def record_interaction_and_update_profile(
    db: Session,
    user_id: str,
    product: Product,
    action: str,
    context_query: Optional[str] = None,
) -> UserPreferenceProfile:
    ensure_user_exists(db, user_id)

    action_weights = {
        "love": 2.0,
        "save": 1.5,
        "view": 0.3,
        "unsave": -0.5,
        "not_interested": -2.0,
    }
    weight = action_weights.get(action, 0.5)

    # Save / Unsave handling
    if action == "save":
        existing_save = (
            db.query(SavedProduct)
            .filter(SavedProduct.user_id == user_id, SavedProduct.product_id == product.id)
            .first()
        )
        if not existing_save:
            db.add(SavedProduct(user_id=user_id, product_id=product.id))
    elif action == "unsave":
        db.query(SavedProduct).filter(
            SavedProduct.user_id == user_id, SavedProduct.product_id == product.id
        ).delete()

    # Record interaction event
    db.add(
        UserInteraction(
            user_id=user_id,
            product_id=product.id,
            interaction_type=action,
            weight=weight,
            context_query=context_query,
        )
    )

    profile = db.query(UserPreferenceProfile).filter(UserPreferenceProfile.user_id == user_id).first()
    cat_w = dict(profile.category_weights or {})
    tag_w = dict(profile.tag_weights or {})
    occ_w = dict(profile.occasion_weights or {})
    loved = list(profile.loved_product_ids or [])
    disliked = list(profile.disliked_product_ids or [])

    if action == "love":
        cat_w[product.category] = round(min(10.0, cat_w.get(product.category, 0.0) + 1.4), 3)
        for t in (product.tags or []):
            tag_w[t] = round(min(8.0, tag_w.get(t, 0.0) + 0.7), 3)
        for o in (product.occasions or []):
            occ_w[o] = round(min(8.0, occ_w.get(o, 0.0) + 0.6), 3)
        if product.id not in loved:
            loved.append(product.id)
        if product.id in disliked:
            disliked.remove(product.id)
        if profile.avg_price_affinity is None:
            profile.avg_price_affinity = product.price
        else:
            profile.avg_price_affinity = round(0.7 * profile.avg_price_affinity + 0.3 * product.price, 2)

    elif action == "save":
        cat_w[product.category] = round(min(10.0, cat_w.get(product.category, 0.0) + 0.8), 3)
        for t in (product.tags or []):
            tag_w[t] = round(min(8.0, tag_w.get(t, 0.0) + 0.4), 3)
        for o in (product.occasions or []):
            occ_w[o] = round(min(8.0, occ_w.get(o, 0.0) + 0.35), 3)

    elif action == "not_interested":
        cat_w[product.category] = round(max(-3.0, cat_w.get(product.category, 0.0) - 1.2), 3)
        for t in (product.tags or []):
            tag_w[t] = round(max(-3.0, tag_w.get(t, 0.0) - 0.5), 3)
        if product.id not in disliked:
            disliked.append(product.id)
        if product.id in loved:
            loved.remove(product.id)

    elif action == "view":
        cat_w[product.category] = round(min(10.0, cat_w.get(product.category, 0.0) + 0.15), 3)

    profile.category_weights = cat_w
    profile.tag_weights = tag_w
    profile.occasion_weights = occ_w
    profile.loved_product_ids = loved
    profile.disliked_product_ids = disliked
    profile.interaction_count = (profile.interaction_count or 0) + 1

    db.commit()
    db.refresh(profile)
    return profile
