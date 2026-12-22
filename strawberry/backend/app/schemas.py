from datetime import datetime
from typing import Dict, List, Optional, Literal
from pydantic import BaseModel, Field


class ScoreBreakdown(BaseModel):
    content_score: float = 0.0
    collaborative_score: float = 0.0
    popularity_score: float = 0.0
    preference_boost: float = 0.0
    intent_match_score: float = 0.0
    diversity_penalty: float = 0.0
    final_score: float = 0.0


class ProductOut(BaseModel):
    id: str
    title: str
    description: str
    category: str
    sub_category: str
    brand: str
    price: float
    original_price: Optional[float] = None
    rating: float
    review_count: int
    popularity_score: float
    image_url: str
    tags: List[str]
    occasions: List[str]
    is_loved: bool = False
    is_saved: bool = False
    is_not_interested: bool = False
    reason: Optional[str] = None
    score_breakdown: Optional[ScoreBreakdown] = None

    class Config:
        from_attributes = True


class AnonymousUserOut(BaseModel):
    id: str
    onboarding_completed: bool
    interests: List[str] = []
    created_at: datetime


class OnboardingRequest(BaseModel):
    user_id: Optional[str] = None
    interests: List[str] = Field(..., min_length=3, max_length=6)


class InteractionRequest(BaseModel):
    user_id: str
    product_id: str
    action: Literal["love", "not_interested", "save", "unsave", "view"]
    context_query: Optional[str] = None


class ParsedIntent(BaseModel):
    raw_query: str
    max_budget: Optional[float] = None
    min_budget: Optional[float] = None
    detected_occasions: List[str] = []
    detected_categories: List[str] = []
    keywords: List[str] = []
    intent_summary: str


class SmartSearchRequest(BaseModel):
    user_id: str
    query: str = Field(..., min_length=1, max_length=300)
    limit: int = Field(default=12, ge=1, le=50)


class SmartSearchResponse(BaseModel):
    intent: ParsedIntent
    products: List[ProductOut]
    total_matches: int


class PreferenceProfileOut(BaseModel):
    user_id: str
    onboarding_completed: bool
    interests: List[str]
    category_weights: Dict[str, float]
    tag_weights: Dict[str, float]
    occasion_weights: Dict[str, float]
    avg_price_affinity: Optional[float] = None
    interaction_count: int
    loved_count: int
    saved_count: int
    disliked_count: int
    top_persona_label: str
    recent_interactions: List[Dict]


class EvaluationModelMetrics(BaseModel):
    model_name: str
    precision_at_5: float
    recall_at_5: float
    catalog_coverage: float
    evaluated_users: int


class EvaluationResponse(BaseModel):
    k: int = 5
    total_products: int
    total_users_in_db: int
    total_interactions_in_db: int
    hybrid: EvaluationModelMetrics
    baselines: List[EvaluationModelMetrics]
    category_distribution: Dict[str, int]
