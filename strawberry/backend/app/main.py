import uuid
from contextlib import asynccontextmanager
from typing import List, Optional
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .evaluation import compute_real_evaluation
from .models import (
    AnonymousUser,
    Product,
    SavedProduct,
    UserInteraction,
    UserInterest,
    UserPreferenceProfile,
)
from .recommender import (
    HybridRecommender,
    ensure_user_exists,
    record_interaction_and_update_profile,
)
from .schemas import (
    AnonymousUserOut,
    EvaluationResponse,
    InteractionRequest,
    OnboardingRequest,
    PreferenceProfileOut,
    ProductOut,
    SmartSearchRequest,
    SmartSearchResponse,
)
from .seed_data import AVAILABLE_INTERESTS, seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_TAGLINE,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_recommender(db: Session) -> HybridRecommender:
    products = db.query(Product).all()
    return HybridRecommender(products)


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
    }


@app.get("/api/interests")
def get_available_interests():
    return {"interests": AVAILABLE_INTERESTS}


@app.post("/api/users/session", response_model=AnonymousUserOut)
def create_or_get_session(user_id: Optional[str] = None, db: Session = Depends(get_db)):
    if user_id:
        user = db.query(AnonymousUser).filter(AnonymousUser.id == user_id).first()
        if user:
            interests = [ui.interest for ui in user.interests]
            return AnonymousUserOut(
                id=user.id,
                onboarding_completed=user.onboarding_completed,
                interests=interests,
                created_at=user.created_at,
            )

    new_id = f"anon_{uuid.uuid4().hex[:10]}"
    user = ensure_user_exists(db, new_id)
    return AnonymousUserOut(
        id=user.id,
        onboarding_completed=user.onboarding_completed,
        interests=[],
        created_at=user.created_at,
    )


@app.post("/api/users/onboarding", response_model=AnonymousUserOut)
def complete_onboarding(payload: OnboardingRequest, db: Session = Depends(get_db)):
    uid = payload.user_id or f"anon_{uuid.uuid4().hex[:10]}"
    user = ensure_user_exists(db, uid)

    # Replace existing interests
    db.query(UserInterest).filter(UserInterest.user_id == uid).delete()
    for interest in payload.interests:
        db.add(UserInterest(user_id=uid, interest=interest, weight=1.0))

    profile = db.query(UserPreferenceProfile).filter(UserPreferenceProfile.user_id == uid).first()
    cat_w = dict(profile.category_weights or {})
    for interest in payload.interests:
        cat_w[interest] = max(cat_w.get(interest, 0.0), 1.5)
    profile.category_weights = cat_w

    user.onboarding_completed = True
    db.commit()
    db.refresh(user)

    return AnonymousUserOut(
        id=user.id,
        onboarding_completed=user.onboarding_completed,
        interests=payload.interests,
        created_at=user.created_at,
    )


@app.get("/api/recommendations", response_model=List[ProductOut])
def get_recommendations(
    user_id: str = Query(...),
    limit: int = Query(default=12, ge=1, le=36),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    ensure_user_exists(db, user_id)
    recommender = _get_recommender(db)
    return recommender.recommend_for_user(db, user_id=user_id, limit=limit, category_filter=category)


@app.post("/api/search/smart", response_model=SmartSearchResponse)
def smart_matchmaker_search(payload: SmartSearchRequest, db: Session = Depends(get_db)):
    ensure_user_exists(db, payload.user_id)
    recommender = _get_recommender(db)
    return recommender.smart_search(db, user_id=payload.user_id, query=payload.query, limit=payload.limit)


@app.post("/api/interactions")
def record_interaction(payload: InteractionRequest, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    profile = record_interaction_and_update_profile(
        db=db,
        user_id=payload.user_id,
        product=product,
        action=payload.action,
        context_query=payload.context_query,
    )
    return {
        "status": "updated",
        "user_id": payload.user_id,
        "product_id": payload.product_id,
        "action": payload.action,
        "interaction_count": profile.interaction_count,
        "category_weights": profile.category_weights,
    }


@app.get("/api/users/{user_id}/saved", response_model=List[ProductOut])
def get_saved_products(user_id: str, db: Session = Depends(get_db)):
    ensure_user_exists(db, user_id)
    saved_rows = (
        db.query(SavedProduct)
        .filter(SavedProduct.user_id == user_id)
        .order_by(SavedProduct.created_at.desc())
        .all()
    )
    profile = db.query(UserPreferenceProfile).filter(UserPreferenceProfile.user_id == user_id).first()
    loved_ids = set(profile.loved_product_ids or []) if profile else set()
    disliked_ids = set(profile.disliked_product_ids or []) if profile else set()

    results: List[ProductOut] = []
    for sp in saved_rows:
        p = sp.product
        if p:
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
                    is_saved=True,
                    is_not_interested=p.id in disliked_ids,
                    reason="Saved for later",
                )
            )
    return results


@app.get("/api/users/{user_id}/profile", response_model=PreferenceProfileOut)
def get_preference_profile(user_id: str, db: Session = Depends(get_db)):
    user = ensure_user_exists(db, user_id)
    profile = db.query(UserPreferenceProfile).filter(UserPreferenceProfile.user_id == user_id).first()
    interests = [ui.interest for ui in db.query(UserInterest).filter(UserInterest.user_id == user_id).all()]
    saved_count = db.query(SavedProduct).filter(SavedProduct.user_id == user_id).count()

    recent = (
        db.query(UserInteraction, Product)
        .join(Product, UserInteraction.product_id == Product.id)
        .filter(UserInteraction.user_id == user_id)
        .order_by(UserInteraction.created_at.desc())
        .limit(12)
        .all()
    )
    recent_list = [
        {
            "product_id": inter.product_id,
            "product_title": prod.title,
            "category": prod.category,
            "action": inter.interaction_type,
            "timestamp": inter.created_at.isoformat(),
        }
        for inter, prod in recent
    ]

    cat_w = profile.category_weights or {}
    sorted_cats = sorted(cat_w.items(), key=lambda x: x[1], reverse=True)
    if sorted_cats and sorted_cats[0][1] > 0:
        top_cat = sorted_cats[0][0]
        if len(sorted_cats) > 1 and sorted_cats[1][1] > 1.2:
            persona = f"{top_cat.split(' & ')[0]} + {sorted_cats[1][0].split(' & ')[0]} Explorer"
        else:
            persona = f"{top_cat} Enthusiast"
    elif interests:
        persona = f"{interests[0].split(' & ')[0]} Starter"
    else:
        persona = "New Anonymous Shopper"

    return PreferenceProfileOut(
        user_id=user_id,
        onboarding_completed=user.onboarding_completed,
        interests=interests,
        category_weights=cat_w,
        tag_weights=profile.tag_weights or {},
        occasion_weights=profile.occasion_weights or {},
        avg_price_affinity=profile.avg_price_affinity,
        interaction_count=profile.interaction_count or 0,
        loved_count=len(profile.loved_product_ids or []),
        saved_count=saved_count,
        disliked_count=len(profile.disliked_product_ids or []),
        top_persona_label=persona,
        recent_interactions=recent_list,
    )


@app.post("/api/users/{user_id}/reset")
def reset_user_profile(user_id: str, db: Session = Depends(get_db)):
    user = db.query(AnonymousUser).filter(AnonymousUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db.query(UserInteraction).filter(UserInteraction.user_id == user_id).delete()
    db.query(SavedProduct).filter(SavedProduct.user_id == user_id).delete()
    db.query(UserInterest).filter(UserInterest.user_id == user_id).delete()
    profile = db.query(UserPreferenceProfile).filter(UserPreferenceProfile.user_id == user_id).first()
    if profile:
        profile.category_weights = {}
        profile.tag_weights = {}
        profile.occasion_weights = {}
        profile.loved_product_ids = []
        profile.disliked_product_ids = []
        profile.avg_price_affinity = None
        profile.interaction_count = 0
    user.onboarding_completed = False
    db.commit()
    return {"status": "reset", "user_id": user_id}


@app.get("/api/products", response_model=List[ProductOut])
def list_products(
    category: Optional[str] = Query(default=None),
    user_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Product)
    if category and category != "All":
        q = q.filter(Product.category == category)
    products = q.order_by(Product.popularity_score.desc()).all()

    loved_ids, saved_ids, disliked_ids = set(), set(), set()
    if user_id:
        profile = db.query(UserPreferenceProfile).filter(UserPreferenceProfile.user_id == user_id).first()
        if profile:
            loved_ids = set(profile.loved_product_ids or [])
            disliked_ids = set(profile.disliked_product_ids or [])
        saved_ids = {
            sp.product_id for sp in db.query(SavedProduct).filter(SavedProduct.user_id == user_id).all()
        }

    return [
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
        )
        for p in products
    ]


@app.get("/api/evaluation", response_model=EvaluationResponse)
def get_evaluation_metrics(k: int = Query(default=5, ge=1, le=10), db: Session = Depends(get_db)):
    return compute_real_evaluation(db, k=k)
