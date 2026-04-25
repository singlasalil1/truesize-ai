from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from typing import List, Dict, Any, Optional
from datetime import datetime

from app.models import (
    SizeRecommendationRequest,
    SizeRecommendationResponse,
    FeedbackRequest,
    FeedbackResponse,
    ProductInteractionRequest,
    ProductInteractionResponse,
    ProductInteraction,
    Feedback,
    SizeChart,
    UserMeasurements
)
from app.size_logic import recommend_size
from app.database import get_db, init_db
from app.feedback_service import FeedbackService
from app.recommendation_engine import RecommendationEngine
from pydantic import BaseModel

app = FastAPI(
    title="Size Recommendation Service",
    description="AI-powered clothing size recommendations with brand size charts and feedback loop",
    version="3.0.0"
)

# Configure CORS to allow requests from Chrome extension
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins (for development)
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, OPTIONS, etc.)
    allow_headers=["*"],  # Allows all headers
)


# ============================================================================
# Startup/Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    init_db()
    print("🚀 Size Recommendation Service started successfully")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Welcome to Size Recommendation Service",
        "version": "3.0.0",
        "features": [
            "Brand-specific size charts",
            "Measurement-based recommendations",
            "Feedback loop & personalization",
            "BMI fallback for brands without charts"
        ],
        "docs": "/docs",
        "dashboard": "/dashboard"
    }


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    """
    Analytics dashboard showing user interactions and recommendation accuracy.

    Visit this page in your browser to see real-time analytics and visualizations.
    """
    import os
    dashboard_path = os.path.join(os.path.dirname(__file__), "dashboard.html")

    try:
        with open(dashboard_path, 'r') as f:
            return f.read()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Dashboard file not found")


@app.get("/intelligence", response_class=HTMLResponse)
async def intelligence_dashboard():
    """
    Intelligence dashboard for monitoring and tuning the recommendation engine.

    Features:
    - Live performance metrics
    - Algorithm usage statistics
    - Parameter tuning UI
    - Real-time confidence scores
    """
    import os
    dashboard_path = os.path.join(os.path.dirname(__file__), "intelligence_dashboard.html")

    try:
        with open(dashboard_path, 'r') as f:
            return f.read()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Intelligence dashboard file not found")


# ============================================================================
# Size Recommendation Endpoints
# ============================================================================

@app.post("/recommend-size", response_model=SizeRecommendationResponse)
async def recommend_clothing_size(
    request: SizeRecommendationRequest,
    db: Session = Depends(get_db)
):
    """
    Recommend a clothing size based on body measurements and preferences.

    **NEW in v3.0:** Now uses real brand size charts for accurate recommendations!

    **How it works:**
    1. If brand has size chart → Matches your measurements to size chart
    2. If no size chart → Falls back to BMI-based logic
    3. Automatically personalizes based on previous feedback

    If the user has provided feedback before for this brand, the recommendation
    will be automatically adjusted:
    - Marked as "tight" → Recommends one size up
    - Marked as "loose" → Recommends one size down
    - Marked as "perfect" → Keeps same recommendation with higher confidence

    Args:
        request: SizeRecommendationRequest containing height, weight, brand, fit preference
        db: Database session (injected)

    Returns:
        SizeRecommendationResponse with recommended size, confidence, and reason
    """
    # Check for previous feedback if user_id is provided
    previous_feedback = None
    if request.user_id:
        try:
            feedback_service = FeedbackService(db)
            last_feedback = feedback_service.get_user_feedback_for_brand(
                user_id=request.user_id,
                brand=request.brand
            )
            if last_feedback:
                previous_feedback = last_feedback.fit_result
        except Exception as e:
            # Don't fail recommendation if feedback lookup fails
            print(f"Warning: Could not fetch feedback: {e}")

    # Generate recommendation (now with size chart support!)
    recommended_size, confidence, reason = recommend_size(
        height=request.height,
        weight=request.weight,
        brand=request.brand,
        fit_preference=request.fit_preference,
        previous_feedback=previous_feedback,
        db=db,  # Pass database session for size chart lookup
        category="tops"  # Default category (can be added to request later)
    )

    return SizeRecommendationResponse(
        recommended_size=recommended_size,
        confidence=confidence,
        reason=reason
    )


# ============================================================================
# Feedback Endpoints
# ============================================================================

@app.post("/api/v1/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    request: FeedbackRequest,
    db: Session = Depends(get_db)
):
    """
    Submit feedback on a size recommendation.

    This endpoint captures whether a recommended size fit well, enabling
    continuous improvement of recommendations.

    **Feedback Loop:**
    1. User receives a size recommendation
    2. User tries the clothing
    3. User provides feedback (tight, perfect, loose)
    4. Future recommendations for this brand are automatically adjusted

    **Event Publishing:**
    Feedback is also published as an event for downstream processing
    (ML pipelines, analytics, etc.) - see feedback_service.py

    Args:
        request: FeedbackRequest containing user_id, brand, size, and fit result
        db: Database session (injected)

    Returns:
        FeedbackResponse with success status and feedback ID

    Raises:
        HTTPException: If validation fails or database error occurs
    """
    try:
        feedback_service = FeedbackService(db)

        feedback = feedback_service.submit_feedback(
            user_id=request.user_id,
            brand=request.brand,
            category=request.category,
            recommended_size=request.recommended_size,
            fit_result=request.fit_result
        )

        return FeedbackResponse(
            success=True,
            message="Thank you! Your feedback will improve future recommendations.",
            feedback_id=feedback.id
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"Error saving feedback: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to save feedback. Please try again."
        )


@app.get("/api/v1/feedback/stats/{brand}")
async def get_brand_stats(brand: str, db: Session = Depends(get_db)):
    """
    Get aggregated feedback statistics for a specific brand.

    Useful for understanding brand-specific fit patterns.

    Args:
        brand: Brand name
        db: Database session (injected)

    Returns:
        Dictionary with feedback statistics
    """
    try:
        feedback_service = FeedbackService(db)
        stats = feedback_service.get_brand_statistics(brand)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Product Interaction Tracking Endpoints
# ============================================================================

@app.post("/api/v1/interactions", response_model=ProductInteractionResponse)
async def track_interaction(
    request: ProductInteractionRequest,
    db: Session = Depends(get_db)
):
    """
    Track user interactions with product recommendations.

    This endpoint captures user behavior (views, size selections, cart additions)
    to improve recommendation accuracy without requiring post-purchase feedback.

    **Interaction Types:**
    - `viewed`: User saw the recommendation (automatic)
    - `size_selected`: User clicked/selected a specific size
    - `cart_added`: User added item to cart (if detectable)

    **How it helps:**
    - Compare recommended size vs selected size to gauge accuracy
    - Track engagement with recommendations
    - Build behavioral patterns for personalization

    Args:
        request: ProductInteractionRequest with user_id, brand, interaction details
        db: Database session (injected)

    Returns:
        ProductInteractionResponse with success status and interaction ID

    Raises:
        HTTPException: If validation fails or database error occurs
    """
    try:
        # Create interaction record
        interaction = ProductInteraction(
            user_id=request.user_id,
            brand=request.brand,
            product_url=request.product_url,
            product_title=request.product_title,
            interaction_type=request.interaction_type,
            recommended_size=request.recommended_size,
            selected_size=request.selected_size
        )

        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return ProductInteractionResponse(
            success=True,
            message=f"Interaction tracked successfully: {request.interaction_type}",
            interaction_id=interaction.id
        )

    except Exception as e:
        db.rollback()
        print(f"Error tracking interaction: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to track interaction. Please try again."
        )


# ============================================================================
# Analytics & Dashboard Endpoints
# ============================================================================

@app.get("/api/v1/analytics/interactions")
async def get_all_interactions(
    limit: int = 100,
    user_id: str = None,
    db: Session = Depends(get_db)
):
    """
    Get recent product interactions with optional filtering.

    Args:
        limit: Maximum number of records to return (default 100)
        user_id: Optional filter by specific user
        db: Database session (injected)

    Returns:
        List of interaction records
    """
    try:
        query = db.query(ProductInteraction).order_by(ProductInteraction.created_at.desc())

        if user_id:
            query = query.filter(ProductInteraction.user_id == user_id)

        interactions = query.limit(limit).all()

        return {
            "total": len(interactions),
            "interactions": [
                {
                    "id": i.id,
                    "user_id": i.user_id,
                    "brand": i.brand,
                    "product_url": i.product_url,
                    "product_title": i.product_title,
                    "interaction_type": i.interaction_type,
                    "recommended_size": i.recommended_size,
                    "selected_size": i.selected_size,
                    "created_at": i.created_at.isoformat()
                }
                for i in interactions
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/analytics/accuracy")
async def get_recommendation_accuracy(db: Session = Depends(get_db)):
    """
    Calculate recommendation accuracy by comparing recommended vs selected sizes.

    Returns statistics on how often users select the recommended size.
    """
    try:
        # Get all size_selected interactions
        size_selections = db.query(ProductInteraction).filter(
            ProductInteraction.interaction_type == "size_selected",
            ProductInteraction.recommended_size.isnot(None),
            ProductInteraction.selected_size.isnot(None)
        ).all()

        total = len(size_selections)
        if total == 0:
            return {
                "total_selections": 0,
                "accuracy_rate": 0,
                "matched": 0,
                "different": 0,
                "message": "No size selection data yet"
            }

        # Count matches
        matched = sum(1 for s in size_selections if s.recommended_size == s.selected_size)
        different = total - matched

        # Calculate accuracy rate
        accuracy_rate = (matched / total) * 100 if total > 0 else 0

        # Get brand-specific accuracy
        brand_stats = {}
        for interaction in size_selections:
            brand = interaction.brand
            if brand not in brand_stats:
                brand_stats[brand] = {"matched": 0, "total": 0}

            brand_stats[brand]["total"] += 1
            if interaction.recommended_size == interaction.selected_size:
                brand_stats[brand]["matched"] += 1

        brand_accuracy = {
            brand: {
                "accuracy": (stats["matched"] / stats["total"]) * 100,
                "total": stats["total"]
            }
            for brand, stats in brand_stats.items()
        }

        return {
            "total_selections": total,
            "matched": matched,
            "different": different,
            "accuracy_rate": round(accuracy_rate, 2),
            "by_brand": brand_accuracy
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/analytics/interaction-types")
async def get_interaction_breakdown(db: Session = Depends(get_db)):
    """
    Get breakdown of interaction types (viewed, size_selected, cart_added).
    """
    try:
        # Count by interaction type
        results = db.query(
            ProductInteraction.interaction_type,
            func.count(ProductInteraction.id).label('count')
        ).group_by(ProductInteraction.interaction_type).all()

        breakdown = {result.interaction_type: result.count for result in results}

        # Get total
        total = sum(breakdown.values())

        return {
            "total": total,
            "breakdown": breakdown,
            "percentages": {
                type_name: round((count / total) * 100, 2) if total > 0 else 0
                for type_name, count in breakdown.items()
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/analytics/users")
async def get_user_stats(db: Session = Depends(get_db)):
    """
    Get statistics about unique users and their activity.
    """
    try:
        # Count unique users
        unique_users = db.query(func.count(func.distinct(ProductInteraction.user_id))).scalar()

        # Get top active users
        top_users = db.query(
            ProductInteraction.user_id,
            func.count(ProductInteraction.id).label('interaction_count')
        ).group_by(ProductInteraction.user_id).order_by(
            func.count(ProductInteraction.id).desc()
        ).limit(10).all()

        return {
            "total_unique_users": unique_users,
            "top_users": [
                {
                    "user_id": user.user_id,
                    "interactions": user.interaction_count
                }
                for user in top_users
            ]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/analytics/brands")
async def get_brand_stats(db: Session = Depends(get_db)):
    """
    Get statistics about brand interactions.
    """
    try:
        # Count interactions by brand
        brand_counts = db.query(
            ProductInteraction.brand,
            func.count(ProductInteraction.id).label('count')
        ).group_by(ProductInteraction.brand).order_by(
            func.count(ProductInteraction.id).desc()
        ).all()

        return {
            "brands": [
                {
                    "brand": b.brand,
                    "interaction_count": b.count
                }
                for b in brand_counts
            ]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _parse_measurement(value):
    """Parse measurement value from string to integer (remove units, decimals)."""
    if not value:
        return None
    try:
        # Remove common units and convert to int
        cleaned = str(value).replace('cm', '').replace('in', '').replace('"', '').strip()
        # Handle decimals
        return int(float(cleaned))
    except:
        return None


@app.get("/api/v1/analytics/size-charts")
async def get_all_size_charts(db: Session = Depends(get_db)):
    """
    Get all size charts organized by brand → product.
    
    NEW: Returns data from size_chart_json (1 row per product).

    Returns:
        Dictionary with size charts grouped by brand and product
    """
    try:
        # Fetch all size charts (now 1 row = 1 product)
        size_charts = db.query(SizeChart).order_by(
            SizeChart.brand, SizeChart.product_name
        ).all()

        # Group by brand
        brands_data = {}

        for chart in size_charts:
            brand = chart.brand
            product_name = chart.product_name or "Unknown Product"
            
            if brand not in brands_data:
                brands_data[brand] = {"products": []}
            
            # Extract sizes from size_chart_json (new structure with rows_in and rows_cm)
            size_chart_json = chart.size_chart_json or {}
            headers = size_chart_json.get('headers', [])
            rows_in = size_chart_json.get('rows_in', [])
            rows_cm = size_chart_json.get('rows_cm', [])
            
            # For backward compatibility, also check for old 'rows' key
            if not rows_in and not rows_cm:
                rows_in = size_chart_json.get('rows', [])
            
            # No need to convert - just pass the raw data to frontend
            # Frontend will handle unit conversion display
            
            # Add product to brand with raw JSON (UI will handle display)
            brands_data[brand]["products"].append({
                "product_name": product_name,
                "product_url": chart.product_url,
                "category": chart.category,
                "gender": chart.gender,
                "region": chart.region,
                "size_chart_json": size_chart_json  # Raw JSON with rows_in and rows_cm
            })

        # Get summary statistics
        total_charts = len(size_charts)  # Now this is total products
        brands_count = len(brands_data)
        total_products = total_charts
        categories = set(chart.category for chart in size_charts)

        return {
            "total_charts": total_charts,
            "brands_count": brands_count,
            "total_products": total_products,
            "categories": list(categories),
            "brands": brands_data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Intelligence Layer API Endpoints
# ============================================================================

class UserMeasurementsRequest(BaseModel):
    """Request model for user measurements."""
    user_id: str
    height_cm: Optional[int] = None
    weight_kg: Optional[int] = None
    chest_cm: Optional[int] = None
    waist_cm: Optional[int] = None
    hip_cm: Optional[int] = None
    shoulder_cm: Optional[int] = None
    sleeve_cm: Optional[int] = None
    inseam_cm: Optional[int] = None
    gender: str = "unisex"
    age: Optional[int] = None
    fit_preference: str = "regular"
    measurement_method: Optional[str] = "manual"


class IntelligentRecommendationRequest(BaseModel):
    """Request model for intelligent size recommendation."""
    user_id: str
    brand: str
    category: str
    gender: str = "unisex"
    product_url: Optional[str] = None


@app.post("/api/v1/user-measurements")
async def save_user_measurements(
    request: UserMeasurementsRequest,
    db: Session = Depends(get_db)
):
    """
    Save or update user body measurements.
    
    Args:
        request: User measurements data
        
    Returns:
        Success response with user measurement ID
    """
    try:
        # Check if user already exists
        existing = db.query(UserMeasurements).filter(
            UserMeasurements.user_id == request.user_id
        ).first()
        
        if existing:
            # Update existing
            for key, value in request.dict(exclude={'user_id'}).items():
                if value is not None:
                    setattr(existing, key, value)
            existing.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(existing)
            
            return {
                'success': True,
                'message': 'Measurements updated',
                'user_id': existing.user_id,
                'id': existing.id
            }
        else:
            # Create new
            user_measurements = UserMeasurements(**request.dict())
            db.add(user_measurements)
            db.commit()
            db.refresh(user_measurements)
            
            return {
                'success': True,
                'message': 'Measurements saved',
                'user_id': user_measurements.user_id,
                'id': user_measurements.id
            }
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/user-measurements/{user_id}")
async def get_user_measurements(
    user_id: str,
    db: Session = Depends(get_db)
):
    """
    Get user measurements by user ID.
    
    Args:
        user_id: User identifier
        
    Returns:
        User measurements data
    """
    try:
        measurements = db.query(UserMeasurements).filter(
            UserMeasurements.user_id == user_id
        ).first()
        
        if not measurements:
            raise HTTPException(status_code=404, detail="User measurements not found")
        
        return {
            'user_id': measurements.user_id,
            'height_cm': measurements.height_cm,
            'weight_kg': measurements.weight_kg,
            'chest_cm': measurements.chest_cm,
            'waist_cm': measurements.waist_cm,
            'hip_cm': measurements.hip_cm,
            'shoulder_cm': measurements.shoulder_cm,
            'sleeve_cm': measurements.sleeve_cm,
            'inseam_cm': measurements.inseam_cm,
            'gender': measurements.gender,
            'age': measurements.age,
            'fit_preference': measurements.fit_preference,
            'measurement_method': measurements.measurement_method,
            'created_at': measurements.created_at.isoformat(),
            'updated_at': measurements.updated_at.isoformat()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/recommend-intelligent")
async def recommend_size_intelligent(
    request: IntelligentRecommendationRequest,
    db: Session = Depends(get_db)
):
    """
    Intelligent size recommendation using ML algorithms.
    
    Uses user measurements, feedback history, and collaborative filtering.
    
    Args:
        request: Recommendation request with user_id, brand, category
        
    Returns:
        Size recommendation with confidence and reasoning
    """
    try:
        # Get user measurements
        user_measurements = db.query(UserMeasurements).filter(
            UserMeasurements.user_id == request.user_id
        ).first()
        
        if not user_measurements:
            raise HTTPException(
                status_code=404, 
                detail="User measurements not found. Please save measurements first."
            )
        
        # Build measurements dict
        measurements = {
            'chest_cm': user_measurements.chest_cm,
            'waist_cm': user_measurements.waist_cm,
            'hip_cm': user_measurements.hip_cm,
            'shoulder_cm': user_measurements.shoulder_cm,
            'sleeve_cm': user_measurements.sleeve_cm,
            'inseam_cm': user_measurements.inseam_cm
        }
        
        # Remove None values
        measurements = {k: v for k, v in measurements.items() if v is not None}
        
        if not measurements:
            raise HTTPException(
                status_code=400,
                detail="No measurements available. Please add at least one measurement."
            )
        
        # Get recommendation
        engine = RecommendationEngine(db)
        engine.load_parameters()  # Load saved parameters
        
        recommendation = engine.recommend_size(
            brand=request.brand,
            category=request.category,
            user_measurements=measurements,
            gender=request.gender or user_measurements.gender,
            fit_preference=user_measurements.fit_preference,
            user_id=request.user_id
        )
        
        return recommendation
    
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/engine/performance")
async def get_engine_performance(db: Session = Depends(get_db)):
    """
    Get recommendation engine performance metrics.
    
    Returns:
        Performance metrics, accuracy rates, algorithm usage
    """
    try:
        engine = RecommendationEngine(db)
        engine.load_parameters()
        metrics = engine.get_performance_metrics()
        
        return metrics
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/engine/parameters")
async def get_engine_parameters(db: Session = Depends(get_db)):
    """
    Get current algorithm parameters.
    
    Returns:
        Current parameter configuration
    """
    try:
        engine = RecommendationEngine(db)
        engine.load_parameters()
        
        return {
            'parameters': engine.params,
            'last_updated': datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class UpdateParametersRequest(BaseModel):
    """Request model for updating engine parameters."""
    parameters: Dict


@app.post("/api/v1/engine/parameters")
async def update_engine_parameters(
    request: UpdateParametersRequest,
    db: Session = Depends(get_db)
):
    """
    Update algorithm parameters from UI.
    
    Args:
        request: New parameter values
        
    Returns:
        Updated parameters and success status
    """
    try:
        engine = RecommendationEngine(db)
        engine.load_parameters()
        result = engine.update_parameters(request.parameters)
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
