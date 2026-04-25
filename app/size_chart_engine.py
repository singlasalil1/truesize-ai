"""
Size Chart Engine - Matches user measurements to brand size charts.

This engine uses actual brand size charts to recommend sizes based on
body measurements (chest, waist, hip, etc.) rather than BMI alone.
"""
from typing import Tuple, Optional, List
from sqlalchemy.orm import Session
from app.size_chart_repository import SizeChartRepository
from app.models import SizeChart


def estimate_chest_from_bmi(height_cm: float, weight_kg: float, bmi: float) -> float:
    """
    Estimate chest circumference from height, weight, and BMI.

    This is a simplified estimation model. For better accuracy, users should
    provide actual measurements.

    Formula based on anthropometric studies:
    - Chest tends to correlate with BMI and height
    - For normal BMI (18.5-25), chest is roughly 52-56% of height
    - Adjusts based on BMI category

    Args:
        height_cm: Height in centimeters
        weight_kg: Weight in kilograms
        bmi: Body Mass Index

    Returns:
        Estimated chest circumference in cm
    """
    # Base estimation using refined formula
    # Reference: For height 175cm, weight 70kg (BMI 22.9) → chest ~92-97cm

    if bmi < 18.5:
        # Underweight - smaller chest
        chest_cm = (height_cm * 0.50) + (weight_kg * 0.15)
    elif bmi < 25:
        # Normal weight - use more conservative formula
        chest_cm = (height_cm * 0.52) + (weight_kg * 0.12)
    elif bmi < 30:
        # Overweight - larger chest
        chest_cm = (height_cm * 0.54) + (weight_kg * 0.18)
    else:
        # Obese - much larger chest
        chest_cm = (height_cm * 0.56) + (weight_kg * 0.22)

    return round(chest_cm, 1)


def estimate_waist_from_bmi(height_cm: float, weight_kg: float, bmi: float) -> float:
    """
    Estimate waist circumference from height, weight, and BMI.

    Args:
        height_cm: Height in centimeters
        weight_kg: Weight in kilograms
        bmi: Body Mass Index

    Returns:
        Estimated waist circumference in cm
    """
    # Refined formula for better accuracy
    if bmi < 18.5:
        waist_cm = (height_cm * 0.42) + (weight_kg * 0.12)
    elif bmi < 25:
        waist_cm = (height_cm * 0.44) + (weight_kg * 0.10)
    elif bmi < 30:
        waist_cm = (height_cm * 0.46) + (weight_kg * 0.15)
    else:
        waist_cm = (height_cm * 0.48) + (weight_kg * 0.20)

    return round(waist_cm, 1)


class SizeChartEngine:
    """
    Engine for recommending sizes based on brand-specific size charts.

    This engine:
    1. Fetches the size chart for a brand/category
    2. Compares user measurements against each size
    3. Finds the best matching size
    4. Applies comfort bias (prefer slightly larger)
    5. Adjusts based on fit preference and feedback
    """

    def __init__(self, db: Session):
        """
        Initialize the size chart engine.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.repo = SizeChartRepository(db)

    def find_best_size(
        self,
        user_chest_cm: float,
        user_waist_cm: Optional[float],
        size_charts: List[SizeChart],
        comfort_bias: float = 2.0
    ) -> Tuple[str, float, str]:
        """
        Find the best matching size from size charts based on measurements.

        Algorithm:
        1. For each size in the chart, calculate difference from user measurements
        2. Prioritize chest fit (most important for tops)
        3. Apply comfort bias - prefer slightly larger size
        4. Return size with smallest adjusted difference

        Args:
            user_chest_cm: User's chest circumference in cm
            user_waist_cm: User's waist circumference in cm (optional)
            size_charts: List of SizeChart objects for a brand/category
            comfort_bias: Bias towards larger sizes (positive = prefer larger)

        Returns:
            Tuple of (recommended_size, confidence, reason)
        """
        if not size_charts:
            raise ValueError("No size charts available")

        best_size = None
        best_diff = float('inf')
        best_chart = None

        for chart in size_charts:
            if chart.chest_cm is None:
                continue

            # Calculate chest difference
            chest_diff = abs(user_chest_cm - chart.chest_cm)

            # Apply comfort bias: if user measurement is between two sizes,
            # prefer the larger one
            if user_chest_cm > chart.chest_cm:
                # User is larger than this size - penalize less
                adjusted_diff = chest_diff - comfort_bias
            else:
                # User is smaller than this size - penalize more
                adjusted_diff = chest_diff + comfort_bias

            # Also consider waist if available
            if user_waist_cm and chart.waist_cm:
                waist_diff = abs(user_waist_cm - chart.waist_cm)
                # Chest is more important, so weight it 70/30
                adjusted_diff = (adjusted_diff * 0.7) + (waist_diff * 0.3)

            if adjusted_diff < best_diff:
                best_diff = adjusted_diff
                best_size = chart.size
                best_chart = chart

        if best_size is None:
            raise ValueError("Could not find matching size")

        # Calculate confidence based on how close the match is
        # Smaller difference = higher confidence
        if best_diff < 2:
            confidence = 0.95
        elif best_diff < 4:
            confidence = 0.90
        elif best_diff < 6:
            confidence = 0.85
        elif best_diff < 8:
            confidence = 0.80
        else:
            confidence = 0.70

        # Build reason
        reason = f"Matched to size chart (chest: {user_chest_cm}cm ≈ {best_chart.chest_cm}cm)"

        return best_size, confidence, reason

    def recommend_size(
        self,
        height_cm: float,
        weight_kg: float,
        bmi: float,
        brand: str,
        category: str = "tops",
        chest_cm: Optional[float] = None,
        waist_cm: Optional[float] = None,
        fit_preference: str = "regular"
    ) -> Tuple[str, float, str]:
        """
        Recommend size using size chart matching.

        Args:
            height_cm: Height in centimeters
            weight_kg: Weight in kilograms
            bmi: Body Mass Index
            brand: Brand name
            category: Product category (tops, bottoms, dresses, etc.)
            chest_cm: Optional actual chest measurement
            waist_cm: Optional actual waist measurement
            fit_preference: Fit preference (slim, regular, loose)

        Returns:
            Tuple of (recommended_size, confidence, reason)
        """
        # Get size chart for brand
        size_charts = self.repo.get_size_chart(brand, category)

        if not size_charts:
            raise ValueError(f"No size chart available for {brand} {category}")

        # Get or estimate measurements
        if chest_cm is None:
            chest_cm = estimate_chest_from_bmi(height_cm, weight_kg, bmi)

        if waist_cm is None:
            waist_cm = estimate_waist_from_bmi(height_cm, weight_kg, bmi)

        # Adjust comfort bias based on fit preference
        comfort_bias = 2.0  # default
        if fit_preference == "slim":
            comfort_bias = 0.0  # No bias, prefer tighter fit
        elif fit_preference == "loose":
            comfort_bias = 4.0  # Strong bias towards larger sizes

        # Find best matching size
        size, confidence, reason = self.find_best_size(
            user_chest_cm=chest_cm,
            user_waist_cm=waist_cm,
            size_charts=size_charts,
            comfort_bias=comfort_bias
        )

        # Append fit preference to reason if not regular
        if fit_preference != "regular":
            reason += f", adjusted for {fit_preference} fit"

        return size, confidence, reason

    def adjust_for_fit_preference(self, size: str, fit_preference: str) -> str:
        """
        Adjust size based on fit preference.

        Args:
            size: Current recommended size
            fit_preference: Fit preference (slim, regular, loose)

        Returns:
            Adjusted size
        """
        if fit_preference == "regular":
            return size

        size_order = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]

        try:
            current_index = size_order.index(size)
        except ValueError:
            return size

        if fit_preference == "slim" and current_index > 0:
            return size_order[current_index - 1]
        elif fit_preference == "loose" and current_index < len(size_order) - 1:
            return size_order[current_index + 1]

        return size

    def adjust_for_feedback(self, size: str, fit_result: str) -> str:
        """
        Adjust size based on previous user feedback.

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
            return size

        if fit_result == "tight" and current_index < len(size_order) - 1:
            return size_order[current_index + 1]
        elif fit_result == "loose" and current_index > 0:
            return size_order[current_index - 1]

        return size

    def has_size_chart(self, brand: str, category: str = "tops") -> bool:
        """
        Check if size chart exists for brand and category.

        Args:
            brand: Brand name
            category: Product category

        Returns:
            True if size chart exists, False otherwise
        """
        return self.repo.has_size_chart(brand, category)
