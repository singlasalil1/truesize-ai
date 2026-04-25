from typing import Tuple, Optional
from sqlalchemy.orm import Session


def calculate_bmi(height_cm: float, weight_kg: float) -> float:
    """
    Calculate BMI from height (cm) and weight (kg).

    Args:
        height_cm: Height in centimeters
        weight_kg: Weight in kilograms

    Returns:
        BMI value
    """
    height_m = height_cm / 100
    bmi = weight_kg / (height_m ** 2)
    return round(bmi, 2)


def bmi_to_base_size(bmi: float) -> str:
    """
    Map BMI to a base clothing size.

    Args:
        bmi: Body Mass Index value

    Returns:
        Size string (S, M, L, XL)
    """
    if bmi < 18.5:
        return "S"
    elif bmi < 25:
        return "M"
    elif bmi < 30:
        return "L"
    else:
        return "XL"


def adjust_for_brand(size: str, brand: str) -> str:
    """
    Adjust size based on brand-specific fit.

    Args:
        size: Base size
        brand: Brand name

    Returns:
        Adjusted size
    """
    # Size progression
    size_order = ["XS", "S", "M", "L", "XL", "XXL"]

    # Zara tends to run small, so increase size by one level
    if brand.lower() == "zara":
        try:
            current_index = size_order.index(size)
            if current_index < len(size_order) - 1:
                return size_order[current_index + 1]
        except ValueError:
            pass

    return size


def adjust_for_feedback(size: str, fit_result: str) -> str:
    """
    Adjust size based on previous user feedback.

    If user previously said a size was too tight, recommend one size up.
    If user said it was too loose, recommend one size down.

    Args:
        size: Current recommended size
        fit_result: Previous feedback ('tight', 'perfect', 'loose')

    Returns:
        Adjusted size
    """
    size_order = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]

    try:
        current_index = size_order.index(size)
    except ValueError:
        # Size not in standard list, return as is
        return size

    # Adjust based on feedback
    if fit_result == "tight":
        # Recommend one size up
        if current_index < len(size_order) - 1:
            return size_order[current_index + 1]
    elif fit_result == "loose":
        # Recommend one size down
        if current_index > 0:
            return size_order[current_index - 1]
    # If "perfect", no adjustment needed

    return size


def recommend_size(
    height: float,
    weight: float,
    brand: str,
    fit_preference: str,
    previous_feedback: Optional[str] = None,
    db: Optional[Session] = None,
    category: str = "tops",
    chest_cm: Optional[float] = None,
    waist_cm: Optional[float] = None
) -> Tuple[str, float, str]:
    """
    Recommend a clothing size based on body measurements and preferences.

    **NEW in v3.0:** Now uses actual brand size charts when available!
    Falls back to BMI-based logic for brands without size charts.

    This function:
    1. Checks if brand has size chart data
    2. If yes → Uses SizeChartEngine (measurement matching)
    3. If no → Uses RuleEngine (BMI-based logic)
    4. Applies feedback adjustments
    5. Applies fit preference adjustments

    Args:
        height: Height in centimeters
        weight: Weight in kilograms
        brand: Brand name
        fit_preference: Fit preference (regular, slim, loose)
        previous_feedback: Optional previous feedback ('tight', 'perfect', 'loose')
        db: Optional database session (for size chart lookup)
        category: Product category (tops, bottoms, etc.)
        chest_cm: Optional actual chest measurement
        waist_cm: Optional actual waist measurement

    Returns:
        Tuple of (recommended_size, confidence, reason)
    """
    # Calculate BMI (needed for both engines)
    bmi = calculate_bmi(height, weight)

    # Try to use SizeChartEngine if database session provided
    if db is not None:
        try:
            from app.size_chart_engine import SizeChartEngine

            engine = SizeChartEngine(db)

            # Check if size chart exists for this brand
            if engine.has_size_chart(brand, category):
                # Use size chart-based recommendation
                recommended_size, confidence, reason = engine.recommend_size(
                    height_cm=height,
                    weight_kg=weight,
                    bmi=bmi,
                    brand=brand,
                    category=category,
                    chest_cm=chest_cm,
                    waist_cm=waist_cm,
                    fit_preference=fit_preference
                )

                # Apply feedback adjustment if provided
                if previous_feedback:
                    feedback_adjusted_size = engine.adjust_for_feedback(
                        recommended_size, previous_feedback
                    )
                    if feedback_adjusted_size != recommended_size:
                        reason += ", personalized based on your feedback"
                        recommended_size = feedback_adjusted_size

                        # Boost confidence when using feedback
                        if previous_feedback == "perfect":
                            confidence = min(0.98, confidence + 0.05)
                        else:
                            confidence = min(0.95, confidence + 0.03)

                return recommended_size, confidence, reason

        except Exception as e:
            # If size chart lookup fails, fall through to BMI-based logic
            print(f"Warning: Size chart lookup failed: {e}")
            pass

    # Fallback: Use BMI-based recommendation (RuleEngine)
    base_size = bmi_to_base_size(bmi)
    adjusted_size = adjust_for_brand(base_size, brand)

    # Build reason parts
    reason_parts = [f"Based on BMI ({bmi})"]

    if adjusted_size != base_size:
        reason_parts.append(f"adjusted for {brand} fit")

    # Adjust for previous feedback (personalization!)
    if previous_feedback:
        feedback_adjusted_size = adjust_for_feedback(adjusted_size, previous_feedback)
        if feedback_adjusted_size != adjusted_size:
            reason_parts.append(f"personalized based on your feedback")
            adjusted_size = feedback_adjusted_size

    reason = ", ".join(reason_parts)

    # Calculate confidence
    confidence = 0.8
    if bmi < 17 or bmi > 32:
        confidence = 0.6
    elif 19 < bmi < 27:
        confidence = 0.9

    # Increase confidence if we have feedback
    if previous_feedback == "perfect":
        confidence = min(0.95, confidence + 0.1)  # Boost confidence
    elif previous_feedback:
        confidence = min(0.90, confidence + 0.05)  # Slight boost

    return adjusted_size, confidence, reason
