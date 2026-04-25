"""
Service layer for feedback business logic.

This layer contains business logic for processing feedback,
validation, and orchestration between repository and external services.
"""
import json
from typing import Optional
from sqlalchemy.orm import Session
from app.feedback_repository import FeedbackRepository
from app.models import Feedback


class FeedbackService:
    """
    Service for handling feedback-related business logic.

    Validates inputs, coordinates with repository, and prepares
    for future event publishing (e.g., Kafka).
    """

    def __init__(self, db: Session):
        """
        Initialize service with database session.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.repository = FeedbackRepository(db)

    def submit_feedback(
        self,
        user_id: str,
        brand: str,
        category: str,
        recommended_size: str,
        fit_result: str
    ) -> Feedback:
        """
        Process and save user feedback.

        This method:
        1. Validates input
        2. Saves to database via repository
        3. Publishes event for downstream processing (future)

        Args:
            user_id: Unique user identifier
            brand: Brand name
            category: Product category
            recommended_size: Size that was recommended
            fit_result: How the size fit

        Returns:
            Created Feedback object

        Raises:
            ValueError: If validation fails
        """
        # Validate fit_result
        valid_fit_results = ['tight', 'perfect', 'loose']
        if fit_result not in valid_fit_results:
            raise ValueError(
                f"Invalid fit_result: {fit_result}. "
                f"Must be one of: {valid_fit_results}"
            )

        # Validate sizes
        valid_sizes = ['XXS', 'XS', 'S', 'M', 'L', 'XL', 'XXL', 'XXXL']
        if recommended_size.upper() not in valid_sizes:
            # Allow it anyway, but could add stricter validation
            pass

        # Save feedback to database
        feedback = self.repository.save_feedback(
            user_id=user_id,
            brand=brand,
            category=category,
            recommended_size=recommended_size,
            fit_result=fit_result
        )

        # Publish event for downstream processing (future)
        self._publish_feedback_event(feedback)

        return feedback

    def get_user_feedback_for_brand(
        self,
        user_id: str,
        brand: str
    ) -> Optional[Feedback]:
        """
        Get the most recent feedback for a user and brand.

        This is used to personalize recommendations based on past feedback.

        Args:
            user_id: User identifier
            brand: Brand name

        Returns:
            Most recent Feedback object or None
        """
        return self.repository.get_latest_feedback_for_user_and_brand(
            user_id=user_id,
            brand=brand
        )

    def get_brand_statistics(self, brand: str) -> dict:
        """
        Get aggregated feedback statistics for a brand.

        Args:
            brand: Brand name

        Returns:
            Dictionary with statistics
        """
        return self.repository.get_feedback_stats_for_brand(brand)

    # ========================================================================
    # Event Publishing (Future Integration)
    # ========================================================================

    def _publish_feedback_event(self, feedback: Feedback) -> None:
        """
        Publish feedback event to message queue (Kafka, RabbitMQ, etc.).

        This is a placeholder method designed for future integration with
        event streaming platforms like Apache Kafka.

        When Kafka is integrated:
        1. Convert feedback to event format
        2. Publish to 'feedback-events' topic
        3. Enable downstream ML pipeline consumption

        Args:
            feedback: Feedback object to publish
        """
        # TODO: Integrate with Kafka when ready
        # Example Kafka integration (commented out):
        #
        # from kafka import KafkaProducer
        #
        # producer = KafkaProducer(
        #     bootstrap_servers=['localhost:9092'],
        #     value_serializer=lambda v: json.dumps(v).encode('utf-8')
        # )
        #
        # event = {
        #     'event_type': 'feedback_submitted',
        #     'user_id': feedback.user_id,
        #     'brand': feedback.brand,
        #     'category': feedback.category,
        #     'recommended_size': feedback.recommended_size,
        #     'fit_result': feedback.fit_result,
        #     'timestamp': feedback.created_at.isoformat()
        # }
        #
        # producer.send('feedback-events', event)
        # producer.flush()

        # For now, just log the event
        event = self._create_feedback_event(feedback)
        print(f"[EVENT] Feedback submitted: {event}")

    def _create_feedback_event(self, feedback: Feedback) -> dict:
        """
        Create event payload from feedback object.

        This standardized format can be consumed by:
        - ML training pipelines
        - Analytics systems
        - Real-time recommendation engines

        Args:
            feedback: Feedback object

        Returns:
            Event dictionary ready for publishing
        """
        return {
            'event_type': 'feedback_submitted',
            'event_id': f"feedback_{feedback.id}",
            'user_id': feedback.user_id,
            'brand': feedback.brand,
            'category': feedback.category,
            'recommended_size': feedback.recommended_size,
            'fit_result': feedback.fit_result,
            'timestamp': feedback.created_at.isoformat() if feedback.created_at else None
        }

    # ========================================================================
    # Analytics & Insights
    # ========================================================================

    def analyze_user_fit_pattern(self, user_id: str) -> dict:
        """
        Analyze a user's overall fit pattern across all brands.

        This can be used to detect if a user generally prefers
        looser or tighter fits.

        Args:
            user_id: User identifier

        Returns:
            Dictionary with user's fit pattern analysis
        """
        feedbacks = self.repository.get_all_feedback_for_user(user_id)

        if not feedbacks:
            return {
                'user_id': user_id,
                'total_feedback': 0,
                'pattern': 'unknown'
            }

        tight_count = sum(1 for f in feedbacks if f.fit_result == 'tight')
        perfect_count = sum(1 for f in feedbacks if f.fit_result == 'perfect')
        loose_count = sum(1 for f in feedbacks if f.fit_result == 'loose')

        total = len(feedbacks)

        # Determine overall pattern
        if tight_count > total * 0.6:
            pattern = 'prefers_larger'  # Often finds sizes tight
        elif loose_count > total * 0.6:
            pattern = 'prefers_smaller'  # Often finds sizes loose
        elif perfect_count > total * 0.5:
            pattern = 'well_calibrated'  # Recommendations work well
        else:
            pattern = 'mixed'

        return {
            'user_id': user_id,
            'total_feedback': total,
            'tight_count': tight_count,
            'perfect_count': perfect_count,
            'loose_count': loose_count,
            'pattern': pattern
        }
