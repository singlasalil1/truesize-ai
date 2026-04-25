"""
Repository layer for feedback data access.

This layer handles all database operations for feedback,
abstracting away the database implementation details.
"""
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models import Feedback


class FeedbackRepository:
    """
    Repository for managing feedback data persistence.

    Provides methods to save, query, and retrieve feedback records.
    """

    def __init__(self, db: Session):
        """
        Initialize repository with database session.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def save_feedback(
        self,
        user_id: str,
        brand: str,
        category: str,
        recommended_size: str,
        fit_result: str
    ) -> Feedback:
        """
        Save user feedback to the database.

        Args:
            user_id: Unique user identifier
            brand: Brand name
            category: Product category
            recommended_size: Size that was recommended
            fit_result: How the size fit ('tight', 'perfect', 'loose')

        Returns:
            Created Feedback object
        """
        feedback = Feedback(
            user_id=user_id,
            brand=brand,
            category=category,
            recommended_size=recommended_size,
            fit_result=fit_result
        )

        self.db.add(feedback)
        self.db.commit()
        self.db.refresh(feedback)

        return feedback

    def get_latest_feedback_for_user_and_brand(
        self,
        user_id: str,
        brand: str,
        limit: int = 1
    ) -> Optional[Feedback]:
        """
        Get the most recent feedback for a specific user and brand.

        This is used to personalize future recommendations based on
        past feedback.

        Args:
            user_id: User identifier
            brand: Brand name
            limit: Number of records to return (default: 1)

        Returns:
            Most recent Feedback object, or None if not found
        """
        feedback = self.db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.brand == brand
        ).order_by(desc(Feedback.created_at)).first()

        return feedback

    def get_all_feedback_for_user(
        self,
        user_id: str,
        limit: int = 100
    ) -> List[Feedback]:
        """
        Get all feedback records for a specific user.

        Args:
            user_id: User identifier
            limit: Maximum number of records to return

        Returns:
            List of Feedback objects
        """
        feedbacks = self.db.query(Feedback).filter(
            Feedback.user_id == user_id
        ).order_by(desc(Feedback.created_at)).limit(limit).all()

        return feedbacks

    def get_feedback_stats_for_brand(
        self,
        brand: str
    ) -> dict:
        """
        Get aggregated feedback statistics for a brand.

        Useful for understanding brand-specific fit patterns.

        Args:
            brand: Brand name

        Returns:
            Dictionary with fit statistics
        """
        total = self.db.query(Feedback).filter(Feedback.brand == brand).count()

        if total == 0:
            return {
                "brand": brand,
                "total_feedback": 0,
                "tight_percentage": 0,
                "perfect_percentage": 0,
                "loose_percentage": 0
            }

        tight_count = self.db.query(Feedback).filter(
            Feedback.brand == brand,
            Feedback.fit_result == "tight"
        ).count()

        perfect_count = self.db.query(Feedback).filter(
            Feedback.brand == brand,
            Feedback.fit_result == "perfect"
        ).count()

        loose_count = self.db.query(Feedback).filter(
            Feedback.brand == brand,
            Feedback.fit_result == "loose"
        ).count()

        return {
            "brand": brand,
            "total_feedback": total,
            "tight_percentage": round((tight_count / total) * 100, 2),
            "perfect_percentage": round((perfect_count / total) * 100, 2),
            "loose_percentage": round((loose_count / total) * 100, 2)
        }

    def count_total_feedback(self) -> int:
        """
        Get total number of feedback records in the database.

        Returns:
            Total count of feedback records
        """
        return self.db.query(Feedback).count()
