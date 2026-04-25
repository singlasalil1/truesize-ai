"""
Repository layer for size chart data access.

This layer handles all database operations for size charts,
providing methods to query and retrieve brand-specific sizing data.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import SizeChart


class SizeChartRepository:
    """
    Repository for managing size chart data.

    Provides methods to query size charts by brand, category, and size.
    """

    def __init__(self, db: Session):
        """
        Initialize repository with database session.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_size_chart(
        self,
        brand: str,
        category: str = "tops"
    ) -> List[SizeChart]:
        """
        Get all size chart entries for a brand and category.

        Args:
            brand: Brand name (e.g., "H&M", "Zara")
            category: Product category (e.g., "tops", "bottoms")

        Returns:
            List of SizeChart objects ordered by size
        """
        size_order = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]

        charts = self.db.query(SizeChart).filter(
            SizeChart.brand == brand,
            SizeChart.category == category
        ).all()

        # Sort by size order
        def size_sort_key(chart):
            try:
                return size_order.index(chart.size)
            except ValueError:
                return 999  # Unknown sizes go to the end

        return sorted(charts, key=size_sort_key)

    def get_specific_size(
        self,
        brand: str,
        category: str,
        size: str
    ) -> Optional[SizeChart]:
        """
        Get a specific size entry for a brand and category.

        Args:
            brand: Brand name
            category: Product category
            size: Size (e.g., "M", "L")

        Returns:
            SizeChart object or None
        """
        return self.db.query(SizeChart).filter(
            SizeChart.brand == brand,
            SizeChart.category == category,
            SizeChart.size == size
        ).first()

    def has_size_chart(
        self,
        brand: str,
        category: str = "tops"
    ) -> bool:
        """
        Check if size chart exists for a brand and category.

        Args:
            brand: Brand name
            category: Product category

        Returns:
            True if size chart exists, False otherwise
        """
        count = self.db.query(SizeChart).filter(
            SizeChart.brand == brand,
            SizeChart.category == category
        ).count()

        return count > 0

    def add_size_chart_entry(
        self,
        brand: str,
        category: str,
        size_chart_json: Optional[dict] = None,
        size: Optional[str] = None,
        chest_cm: Optional[int] = None,
        waist_cm: Optional[int] = None,
        hip_cm: Optional[int] = None,
        **kwargs
    ) -> SizeChart:
        """
        Add a new size chart entry.

        Args:
            brand: Brand name
            category: Product category
            size_chart_json: Complete size chart as JSON (REQUIRED)
            size: Size (legacy, optional)
            chest_cm: Chest measurement in cm (legacy, optional)
            waist_cm: Waist measurement in cm (legacy, optional)
            hip_cm: Hip measurement in cm (legacy, optional)
            **kwargs: Additional fields (product_name, product_url, etc.)

        Returns:
            Created SizeChart object
        """
        chart = SizeChart(
            brand=brand,
            category=category,
            size_chart_json=size_chart_json,
            size=size,
            chest_cm=chest_cm,
            waist_cm=waist_cm,
            hip_cm=hip_cm,
            **kwargs
        )

        self.db.add(chart)
        self.db.commit()
        self.db.refresh(chart)

        return chart

    def bulk_add_size_charts(
        self,
        charts: List[dict]
    ) -> int:
        """
        Bulk add multiple size chart entries.

        Args:
            charts: List of dictionaries with size chart data

        Returns:
            Number of charts added
        """
        chart_objects = [SizeChart(**chart_data) for chart_data in charts]

        self.db.bulk_save_objects(chart_objects)
        self.db.commit()

        return len(chart_objects)

    def get_all_brands_with_charts(self) -> List[str]:
        """
        Get list of all brands that have size charts.

        Returns:
            List of brand names
        """
        brands = self.db.query(SizeChart.brand).distinct().all()
        return [brand[0] for brand in brands]

    def get_categories_for_brand(self, brand: str) -> List[str]:
        """
        Get all categories available for a specific brand.

        Args:
            brand: Brand name

        Returns:
            List of category names
        """
        categories = self.db.query(SizeChart.category).filter(
            SizeChart.brand == brand
        ).distinct().all()

        return [cat[0] for cat in categories]
