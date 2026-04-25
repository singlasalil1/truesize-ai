from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, DateTime, Index, JSON
from app.database import Base


# ============================================================================
# Pydantic Models (API Request/Response)
# ============================================================================

class SizeRecommendationRequest(BaseModel):
    """Request model for size recommendation."""
    height: float = Field(..., description="Height in centimeters", gt=0)
    weight: float = Field(..., description="Weight in kilograms", gt=0)
    brand: str = Field(..., description="Brand name (e.g., H&M, Zara)")
    fit_preference: str = Field(..., description="Fit preference (e.g., regular, slim, loose)")
    user_id: Optional[str] = Field(None, description="Optional user ID for personalized recommendations")


class SizeRecommendationResponse(BaseModel):
    """Response model for size recommendation."""
    recommended_size: str = Field(..., description="Recommended size (XS, S, M, L, XL, XXL)")
    confidence: float = Field(..., description="Confidence score between 0 and 1")
    reason: str = Field(..., description="Explanation for the recommendation")


class FeedbackRequest(BaseModel):
    """Request model for user feedback on size recommendation."""
    user_id: str = Field(..., description="Unique user identifier")
    brand: str = Field(..., description="Brand name")
    category: str = Field(default="clothing", description="Product category (e.g., tshirt, jeans)")
    recommended_size: str = Field(..., description="Size that was recommended")
    fit_result: Literal["tight", "perfect", "loose"] = Field(..., description="How the size fit")


class FeedbackResponse(BaseModel):
    """Response model for feedback submission."""
    success: bool = Field(..., description="Whether feedback was saved successfully")
    message: str = Field(..., description="Response message")
    feedback_id: Optional[int] = Field(None, description="ID of created feedback record")


class ProductInteractionRequest(BaseModel):
    """Request model for tracking product interactions."""
    user_id: str = Field(..., description="Unique user identifier")
    brand: str = Field(..., description="Brand name")
    product_url: str = Field(..., description="Product page URL")
    product_title: Optional[str] = Field(None, description="Product name/title")
    interaction_type: Literal["viewed", "size_selected", "cart_added"] = Field(
        ..., description="Type of interaction"
    )
    recommended_size: Optional[str] = Field(None, description="Size that was recommended")
    selected_size: Optional[str] = Field(None, description="Size user actually selected")


class ProductInteractionResponse(BaseModel):
    """Response model for interaction tracking."""
    success: bool = Field(..., description="Whether interaction was tracked successfully")
    message: str = Field(..., description="Response message")
    interaction_id: Optional[int] = Field(None, description="ID of created interaction record")


# ============================================================================
# SQLAlchemy Models (Database Tables)
# ============================================================================

class Feedback(Base):
    """
    Database model for storing user feedback on size recommendations.

    This table captures whether recommended sizes fit well, enabling
    continuous improvement of the recommendation algorithm.
    """
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String, nullable=False, index=True)
    brand = Column(String, nullable=False, index=True)
    category = Column(String, nullable=False, default="clothing")
    recommended_size = Column(String, nullable=False)
    fit_result = Column(String, nullable=False)  # 'tight', 'perfect', 'loose'
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Composite index for efficient queries
    __table_args__ = (
        Index('idx_user_brand', 'user_id', 'brand'),
        Index('idx_brand_fit', 'brand', 'fit_result'),
    )

    def __repr__(self):
        return f"<Feedback(id={self.id}, user={self.user_id}, brand={self.brand}, size={self.recommended_size}, fit={self.fit_result})>"


class ProductInteraction(Base):
    """
    Database model for tracking user interactions with product recommendations.

    This table captures user behavior (views, size selections, cart additions)
    to improve recommendation accuracy without requiring post-purchase feedback.
    """
    __tablename__ = "product_interactions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String, nullable=False, index=True)
    brand = Column(String, nullable=False, index=True)
    product_url = Column(String, nullable=False)
    product_title = Column(String, nullable=True)
    interaction_type = Column(String, nullable=False)  # 'viewed', 'size_selected', 'cart_added'
    recommended_size = Column(String, nullable=True)
    selected_size = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Composite indexes for efficient queries
    __table_args__ = (
        Index('idx_user_interaction', 'user_id', 'interaction_type'),
        Index('idx_brand_interaction', 'brand', 'interaction_type'),
        Index('idx_user_brand', 'user_id', 'brand'),
    )

    def __repr__(self):
        return f"<ProductInteraction(id={self.id}, user={self.user_id}, type={self.interaction_type}, brand={self.brand})>"


class UserMeasurements(Base):
    """
    Database model for storing user body measurements.
    
    These measurements are used for personalized size recommendations.
    """
    __tablename__ = "user_measurements"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String, nullable=False, unique=True, index=True)
    
    # Body measurements in cm
    height_cm = Column(Integer, nullable=True)
    weight_kg = Column(Integer, nullable=True)
    chest_cm = Column(Integer, nullable=True)
    waist_cm = Column(Integer, nullable=True)
    hip_cm = Column(Integer, nullable=True)
    shoulder_cm = Column(Integer, nullable=True)
    sleeve_cm = Column(Integer, nullable=True)
    inseam_cm = Column(Integer, nullable=True)
    
    # User profile
    gender = Column(String, nullable=False, default="unisex")  # male, female, unisex
    age = Column(Integer, nullable=True)
    
    # Preferences
    fit_preference = Column(String, default="regular")  # slim, regular, loose
    
    # Metadata
    measurement_method = Column(String, nullable=True)  # manual, photo, ar_scan
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<UserMeasurements(user_id={self.user_id}, gender={self.gender})>"


class SizeChart(Base):
    """
    Database model for storing brand-specific size charts.

    Each row represents a complete size chart for one product.
    Size chart data is stored as JSON to handle varying formats.
    """
    __tablename__ = "size_charts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand = Column(String, nullable=False, index=True)
    product_name = Column(String, nullable=False)  # Actual product name from page
    product_url = Column(String, nullable=True)   # Product URL for reference
    category = Column(String, nullable=False, default="tops")  # tops, bottoms, dresses, etc.
    product_type = Column(String, nullable=True)  # t-shirt, formal shirt, jeans, chinos, etc.

    # Raw size chart as structured JSON (PRIMARY STORAGE)
    # Format: {"headers": ["size", "chest", "waist"], "rows": [{"size": "S", "chest": "91", "waist": "78"}, ...]}
    # Headers are lowercase, normalized from the website
    # This is the single source of truth - all measurements are in this JSON
    size_chart_json = Column(JSON, nullable=True)  # Primary storage for size chart data

    # Legacy columns (DEPRECATED - kept only for backward compatibility)
    # New code should read from size_chart_json instead
    size = Column(String, nullable=True)
    chest_cm = Column(Integer, nullable=True)
    waist_cm = Column(Integer, nullable=True)
    hip_cm = Column(Integer, nullable=True)
    shoulder_cm = Column(Integer, nullable=True)
    sleeve_cm = Column(Integer, nullable=True)
    inseam_cm = Column(Integer, nullable=True)
    front_length_cm = Column(Integer, nullable=True)

    # Metadata
    region = Column(String, default="IN")  # US, EU, IN sizing standard
    gender = Column(String, nullable=False, default="unisex")  # male, female, unisex
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Composite index for efficient lookups
    __table_args__ = (
        Index('idx_brand_category', 'brand', 'category'),
        Index('idx_brand_product_url', 'brand', 'product_url'),
    )

    def __repr__(self):
        return f"<SizeChart(brand={self.brand}, product={self.product_name}, category={self.category})>"
