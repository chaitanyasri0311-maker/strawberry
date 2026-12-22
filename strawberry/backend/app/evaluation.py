from typing import Dict, List, Set
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from .models import AnonymousUser, Product, UserInteraction, UserInterest
from .recommender import HybridRecommender
from .schemas import EvaluationModelMetrics, EvaluationResponse


def compute_real_evaluation(db: Session, k: int = 5) -> EvaluationResponse:
    """
    Real offline hold-out evaluation over actual SQLite user-item interactions.
    For each user with >= 4 positive interactions ('love' or 'save'):
      - Hold out 2 positive items as ground-truth test set
      - Use remaining positive items as training signals
      - Generate top-K recommendations using:
          1. Hybrid Recommender (Content + Collaborative + Popularity + Diversity)
          2. Content-Based Only Baseline
          3. Popularity-Only Baseline
      - Compute Precision@K, Recall@K, and Catalog Coverage
    """
    products = db.query(Product).all()
    total_products = len(products)
    total_users = db.query(AnonymousUser).count()
    all_interactions = db.query(UserInteraction).all()
    total_interactions = len(all_interactions)

    cat_dist: Dict[str, int] = {}
    for p in products:
        cat_dist[p.category] = cat_dist.get(p.category, 0) + 1

    if total_products == 0 or not all_interactions:
        empty_metrics = EvaluationModelMetrics(
            model_name="Hybrid Recommender",
            precision_at_5=0.0,
            recall_at_5=0.0,
            catalog_coverage=0.0,
            evaluated_users=0,
        )
        return EvaluationResponse(
            k=k,
            total_products=total_products,
            total_users_in_db=total_users,
            total_interactions_in_db=total_interactions,
            hybrid=empty_metrics,
            baselines=[],
            category_distribution=cat_dist,
        )

    recommender = HybridRecommender(products)
    pop_scores = recommender._compute_popularity_scores()
    product_ids = recommender.product_ids

    # Group positive interactions per user
    user_positives: Dict[str, List[str]] = {}
    user_negatives: Dict[str, List[str]] = {}
    for inter in all_interactions:
        if inter.interaction_type in ("love", "save"):
            lst = user_positives.setdefault(inter.user_id, [])
            if inter.product_id not in lst:
                lst.append(inter.product_id)
        elif inter.interaction_type == "not_interested":
            lst = user_negatives.setdefault(inter.user_id, [])
            if inter.product_id not in lst:
                lst.append(inter.product_id)

    # Fetch interests per user
    interests_map: Dict[str, List[str]] = {}
    for ui in db.query(UserInterest).all():
        interests_map.setdefault(ui.user_id, []).append(ui.interest)

    # Build interaction DataFrame for CF (we will mask out held-out items per user)
    df_all = pd.DataFrame(
        [(i.user_id, i.product_id, i.weight) for i in all_interactions],
        columns=["user_id", "product_id", "weight"],
    )

    hybrid_precisions, hybrid_recalls = [], []
    content_precisions, content_recalls = [], []
    pop_precisions, pop_recalls = [], []

    hybrid_recommended_set: Set[str] = set()
    content_recommended_set: Set[str] = set()
    pop_recommended_set: Set[str] = set()

    evaluated_users = 0

    for uid, pos_items in user_positives.items():
        if len(pos_items) < 4:
            continue

        # Hold out last 2 positive items as ground truth
        train_pos = pos_items[:-2]
        test_truth = set(pos_items[-2:])
        neg_items = user_negatives.get(uid, [])
        user_interests = interests_map.get(uid, [])

        # Exclude train items + disliked items from candidate pool
        excluded = set(train_pos) | set(neg_items)
        candidates = [idx for idx, pid in enumerate(product_ids) if pid not in excluded]
        if len(candidates) < k:
            continue

        evaluated_users += 1

        # 1. Content scores from train_pos
        content_s = recommender._compute_content_scores(
            loved_ids=train_pos,
            saved_ids=[],
            disliked_ids=neg_items,
            interests=user_interests,
        )

        # 2. Collaborative scores masking out test_truth for this user
        df_masked = df_all[~((df_all["user_id"] == uid) & (df_all["product_id"].isin(test_truth)))]
        cf_s = recommender._compute_collaborative_scores(uid, df_masked)

        # 3. Hybrid combination + diversity
        hybrid_s = 0.45 * content_s + 0.35 * cf_s + 0.20 * pop_scores
        hybrid_top_idx, _ = recommender._apply_diversity_rerank(candidates, hybrid_s, k, diversity_lambda=0.15)
        hybrid_top_ids = [product_ids[i] for i in hybrid_top_idx]

        # Content-only top-K
        content_top_idx = sorted(candidates, key=lambda i: content_s[i], reverse=True)[:k]
        content_top_ids = [product_ids[i] for i in content_top_idx]

        # Popularity-only top-K
        pop_top_idx = sorted(candidates, key=lambda i: pop_scores[i], reverse=True)[:k]
        pop_top_ids = [product_ids[i] for i in pop_top_idx]

        # Metrics
        h_hits = len(set(hybrid_top_ids) & test_truth)
        c_hits = len(set(content_top_ids) & test_truth)
        p_hits = len(set(pop_top_ids) & test_truth)

        hybrid_precisions.append(h_hits / k)
        hybrid_recalls.append(h_hits / len(test_truth))
        hybrid_recommended_set.update(hybrid_top_ids)

        content_precisions.append(c_hits / k)
        content_recalls.append(c_hits / len(test_truth))
        content_recommended_set.update(content_top_ids)

        pop_precisions.append(p_hits / k)
        pop_recalls.append(p_hits / len(test_truth))
        pop_recommended_set.update(pop_top_ids)

    def _summarize(name: str, precs: List[float], recs: List[float], rec_set: Set[str]) -> EvaluationModelMetrics:
        return EvaluationModelMetrics(
            model_name=name,
            precision_at_5=round(float(np.mean(precs)) if precs else 0.0, 4),
            recall_at_5=round(float(np.mean(recs)) if recs else 0.0, 4),
            catalog_coverage=round(len(rec_set) / total_products if total_products else 0.0, 4),
            evaluated_users=evaluated_users,
        )

    hybrid_metrics = _summarize("Hybrid (Content + CF + Diversity)", hybrid_precisions, hybrid_recalls, hybrid_recommended_set)
    content_metrics = _summarize("Content-Based Only (TF-IDF)", content_precisions, content_recalls, content_recommended_set)
    pop_metrics = _summarize("Popularity Baseline", pop_precisions, pop_recalls, pop_recommended_set)

    return EvaluationResponse(
        k=k,
        total_products=total_products,
        total_users_in_db=total_users,
        total_interactions_in_db=total_interactions,
        hybrid=hybrid_metrics,
        baselines=[content_metrics, pop_metrics],
        category_distribution=cat_dist,
    )
