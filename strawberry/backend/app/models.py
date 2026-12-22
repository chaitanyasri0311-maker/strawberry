from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from .database import Base


def utc_now():
    return datetime.now(timezone.utc)


class AnonymousUser(Base):
    __tablename__ = "anonymous_users"

    id = Column(String(64), primary_key=True, index=True)
    onboarding_completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    last_active_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    interests = relationship("UserInterest", back_populates="user", cascade="all, delete-orphan")
    interactions = relationship("UserInteraction", back_populates="user", cascade="all, delete-orphan")
    saved_products = relationship("SavedProduct", back_populates="user", cascade="all, delete-orphan")
    preference_profile = relationship(
        "UserPreferenceProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class Product(Base):
    __tablename__ = "products"

    id = Column(String(64), primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=False)
    category = Column(String(80), nullable=False, index=True)
    sub_category = Column(String(80), nullable=False, default="General")
    brand = Column(String(80), nullable=False, default="NovaTech")
    price = Column(Float, nullable=False, index=True)
    original_price = Column(Float, nullable=True)
    rating = Column(Float, nullable=False, default=4.5)
    review_count = Column(Integer, nullable=False, default=120)
    popularity_score = Column(Float, nullable=False, default=0.5, index=True)
    image_url = Column(String(500), nullable=False)
    tags = Column(JSON, nullable=False, default=list)
    occasions = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    interactions = relationship("UserInteraction", back_populates="product", cascade="all, delete-orphan")
    saved_by = relationship("SavedProduct", back_populates="product", cascade="all, delete-orphan")


class UserInterest(Base):
    __tablename__ = "user_interests"
    __table_args__ = (UniqueConstraint("user_id", "interest", name="uq_user_interest"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("anonymous_users.id", ondelete="CASCADE"), nullable=False, index=True)
    interest = Column(String(80), nullable=False, index=True)
    weight = Column(Float, nullable=False, default=1.0)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    user = relationship("AnonymousUser", back_populates="interests")


class UserInteraction(Base):
    __tablename__ = "user_interactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("anonymous_users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(String(64), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    interaction_type = Column(String(32), nullable=False, index=True)  # love, not_interested, save, unsave, view
    weight = Column(Float, nullable=False, default=1.0)
    context_query = Column(String(300), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    user = relationship("AnonymousUser", back_populates="interactions")
    product = relationship("Product", back_populates="interactions")


class SavedProduct(Base):
    __tablename__ = "saved_products"
    __table_args__ = (UniqueConstraint("user_id", "product_id", name="uq_saved_user_product"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), ForeignKey("anonymous_users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(String(64), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    user = relationship("AnonymousUser", back_populates="saved_products")
    product = relationship("Product", back_populates="saved_by")


class UserPreferenceProfile(Base):
    __tablename__ = "user_preference_profiles"

    user_id = Column(String(64), ForeignKey("anonymous_users.id", ondelete="CASCADE"), primary_key=True)
    category_weights = Column(JSON, nullable=False, default=dict)
    tag_weights = Column(JSON, nullable=False, default=dict)
    occasion_weights = Column(JSON, nullable=False, default=dict)
    disliked_product_ids = Column(JSON, nullable=False, default=list)
    loved_product_ids = Column(JSON, nullable=False, default=list)
    avg_price_affinity = Column(Float, nullable=True)
    interaction_count = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    user = relationship("AnonymousUser", back_populates="preference_profile")
