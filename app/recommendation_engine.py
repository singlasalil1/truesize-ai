"""
TrueSize Recommendation Engine

Multiple algorithms for size recommendation with performance tracking.
"""
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """
    Core recommendation engine with multiple algorithms.
    
    Algorithms:
    1. Exact Match - Find closest measurements in size chart
    2. Weighted Match - Weight different measurements by importance
    3. Feedback-Adjusted - Learn from user feedback
    4. Collaborative - Learn from similar users
    """
    
    def __init__(self, db_session):
        self.db = db_session
        
        # Algorithm parameters (tunable from UI)
        self.params = {
            'exact_match': {
                'enabled': True,
                'tolerance_cm': 3.0,  # ±3cm tolerance
            },
            'weighted_match': {
                'enabled': True,
                'weights': {
                    'chest': 0.4,
                    'waist': 0.3,
                    'hip': 0.2,
                    'shoulder': 0.1
                },
                'tolerance_cm': 5.0
            },
            'feedback_adjusted': {
                'enabled': True,
                'adjustment_factor': 1.0,  # 1.0 = one full size
                'min_feedback_count': 3
            },
            'collaborative': {
                'enabled': False,  # Needs more data
                'min_similar_users': 5
            }
        }
        
        # Performance metrics
        self.metrics = {
            'total_recommendations': 0,
            'algorithm_usage': {
                'exact_match': 0,
                'weighted_match': 0,
                'feedback_adjusted': 0,
                'collaborative': 0
            },
            'confidence_distribution': {
                'high': 0,    # > 0.8
                'medium': 0,  # 0.5 - 0.8
                'low': 0      # < 0.5
            },
            'accuracy': {
                'total_checks': 0,
                'correct': 0,
                'rate': 0.0
            }
        }
    
    def recommend_size(
        self,
        brand: str,
        category: str,
        user_measurements: Dict[str, float],
        gender: str = 'unisex',
        fit_preference: str = 'regular',
        user_id: Optional[str] = None
    ) -> Dict:
        """
        Recommend size for a user.
        
        Args:
            brand: Brand name
            category: Product category (tops, bottoms, dresses)
            user_measurements: Dict with chest_cm, waist_cm, hip_cm, etc.
            gender: male, female, unisex
            fit_preference: slim, regular, loose
            user_id: Optional user ID for personalized recommendations
            
        Returns:
            Dict with recommended_size, confidence, algorithm_used, reasoning
        """
        from app.models import SizeChart
        
        logger.info(f"Recommending size for {brand} - {category} - {gender}")
        
        # Get size charts for this brand/category
        size_charts = self.db.query(SizeChart).filter(
            SizeChart.brand == brand,
            SizeChart.category == category,
            SizeChart.gender.in_([gender, 'unisex'])
        ).all()
        
        if not size_charts:
            return {
                'recommended_size': None,
                'confidence': 0.0,
                'algorithm_used': 'none',
                'reasoning': f'No size charts available for {brand} {category}',
                'error': 'no_data'
            }
        
        # Try algorithms in order of preference
        recommendations = []
        
        # Algorithm 1: Exact Match
        if self.params['exact_match']['enabled']:
            result = self._exact_match_algorithm(
                size_charts, user_measurements, fit_preference
            )
            if result:
                recommendations.append(result)
        
        # Algorithm 2: Weighted Match
        if self.params['weighted_match']['enabled']:
            result = self._weighted_match_algorithm(
                size_charts, user_measurements, category, fit_preference
            )
            if result:
                recommendations.append(result)
        
        # Algorithm 3: Feedback-Adjusted
        if self.params['feedback_adjusted']['enabled'] and user_id:
            result = self._feedback_adjusted_algorithm(
                size_charts, user_measurements, brand, category, user_id, fit_preference
            )
            if result:
                recommendations.append(result)
        
        # Algorithm 4: Collaborative (if enough data)
        if self.params['collaborative']['enabled'] and user_id:
            result = self._collaborative_algorithm(
                size_charts, user_measurements, brand, category, user_id
            )
            if result:
                recommendations.append(result)
        
        # Pick best recommendation (highest confidence)
        if not recommendations:
            return {
                'recommended_size': None,
                'confidence': 0.0,
                'algorithm_used': 'none',
                'reasoning': 'Could not find suitable size match',
                'error': 'no_match'
            }
        
        best_rec = max(recommendations, key=lambda x: x['confidence'])
        
        # Update metrics
        self._update_metrics(best_rec)
        
        return best_rec
    
    def _exact_match_algorithm(
        self, 
        size_charts: List,
        user_measurements: Dict[str, float],
        fit_preference: str
    ) -> Optional[Dict]:
        """
        Find exact or near-exact match in size chart.
        
        Looks for measurements within tolerance range.
        """
        tolerance = self.params['exact_match']['tolerance_cm']
        best_match = None
        best_score = float('inf')
        
        for chart in size_charts:
            size_chart_json = chart.size_chart_json or {}
            rows = size_chart_json.get('rows_cm', []) or size_chart_json.get('rows_in', [])
            
            if not rows:
                continue
            
            for row in rows:
                # Calculate distance for each measurement
                distances = []
                
                for measure_key, user_value in user_measurements.items():
                    if not user_value:
                        continue
                    
                    # Find matching column in size chart
                    chart_value = None
                    for header, value in row.items():
                        if measure_key.replace('_cm', '') in header.lower():
                            try:
                                chart_value = float(str(value).replace('cm', '').replace('in', '').strip())
                                break
                            except:
                                continue
                    
                    if chart_value:
                        distances.append(abs(user_value - chart_value))
                
                if not distances:
                    continue
                
                # Average distance across all measurements
                avg_distance = sum(distances) / len(distances)
                
                if avg_distance < tolerance and avg_distance < best_score:
                    best_score = avg_distance
                    size = row.get('size', 'Unknown')
                    best_match = {
                        'recommended_size': size,
                        'confidence': max(0.0, 1.0 - (avg_distance / tolerance)),
                        'algorithm_used': 'exact_match',
                        'reasoning': f'Measurements within {avg_distance:.1f}cm of size {size}',
                        'match_distance': avg_distance
                    }
        
        return best_match
    
    def _weighted_match_algorithm(
        self,
        size_charts: List,
        user_measurements: Dict[str, float],
        category: str,
        fit_preference: str
    ) -> Optional[Dict]:
        """
        Weighted matching - different measurements have different importance.
        
        For tops: Chest > Shoulder > Waist
        For bottoms: Waist > Hip > Inseam
        """
        weights = self.params['weighted_match']['weights']
        tolerance = self.params['weighted_match']['tolerance_cm']
        
        # Adjust weights by category
        if category == 'tops':
            category_weights = {'chest': 0.5, 'shoulder': 0.3, 'waist': 0.2}
        elif category == 'bottoms':
            category_weights = {'waist': 0.5, 'hip': 0.3, 'inseam': 0.2}
        else:
            category_weights = weights
        
        best_match = None
        best_score = float('inf')
        
        for chart in size_charts:
            size_chart_json = chart.size_chart_json or {}
            rows = size_chart_json.get('rows_cm', []) or size_chart_json.get('rows_in', [])
            
            if not rows:
                continue
            
            for row in rows:
                weighted_distance = 0.0
                total_weight = 0.0
                measurements_used = []
                
                for measure_key, user_value in user_measurements.items():
                    if not user_value:
                        continue
                    
                    measure_name = measure_key.replace('_cm', '')
                    weight = category_weights.get(measure_name, 0.1)
                    
                    # Find matching column
                    chart_value = None
                    for header, value in row.items():
                        if measure_name in header.lower():
                            try:
                                chart_value = float(str(value).replace('cm', '').replace('in', '').strip())
                                break
                            except:
                                continue
                    
                    if chart_value:
                        distance = abs(user_value - chart_value)
                        weighted_distance += distance * weight
                        total_weight += weight
                        measurements_used.append(f"{measure_name}:{distance:.1f}cm")
                
                if total_weight == 0:
                    continue
                
                # Normalize by total weight
                final_score = weighted_distance / total_weight
                
                # Adjust for fit preference
                if fit_preference == 'slim':
                    final_score *= 0.9  # Prefer slightly smaller
                elif fit_preference == 'loose':
                    final_score *= 1.1  # Prefer slightly larger
                
                if final_score < tolerance and final_score < best_score:
                    best_score = final_score
                    size = row.get('size', 'Unknown')
                    best_match = {
                        'recommended_size': size,
                        'confidence': max(0.0, 1.0 - (final_score / tolerance)),
                        'algorithm_used': 'weighted_match',
                        'reasoning': f'Best weighted match for {category}: {", ".join(measurements_used[:3])}',
                        'match_distance': final_score
                    }
        
        return best_match
    
    def _feedback_adjusted_algorithm(
        self,
        size_charts: List,
        user_measurements: Dict[str, float],
        brand: str,
        category: str,
        user_id: str,
        fit_preference: str
    ) -> Optional[Dict]:
        """
        Adjust recommendation based on user's historical feedback.
        
        If user consistently picks larger/smaller, adjust accordingly.
        """
        from app.models import Feedback
        
        # Get user's feedback for this brand
        feedback = self.db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.brand == brand,
            Feedback.category == category
        ).all()
        
        if len(feedback) < self.params['feedback_adjusted']['min_feedback_count']:
            return None  # Not enough data
        
        # Calculate adjustment based on feedback
        tight_count = sum(1 for f in feedback if f.fit_result == 'tight')
        loose_count = sum(1 for f in feedback if f.fit_result == 'loose')
        perfect_count = sum(1 for f in feedback if f.fit_result == 'perfect')
        
        # Determine size adjustment
        adjustment = 0
        if tight_count > perfect_count:
            adjustment = 1  # Recommend one size up
        elif loose_count > perfect_count:
            adjustment = -1  # Recommend one size down
        
        if adjustment == 0:
            return None  # No adjustment needed
        
        # Get base recommendation first
        base_rec = self._weighted_match_algorithm(
            size_charts, user_measurements, category, fit_preference
        )
        
        if not base_rec:
            return None
        
        # Adjust size
        size_order = ['XXS', 'XS', 'S', 'M', 'L', 'XL', 'XXL', 'XXXL', '3XL']
        current_size = base_rec['recommended_size']
        
        try:
            current_idx = size_order.index(current_size.upper())
            new_idx = max(0, min(len(size_order) - 1, current_idx + adjustment))
            adjusted_size = size_order[new_idx]
            
            return {
                'recommended_size': adjusted_size,
                'confidence': base_rec['confidence'] * 0.9,  # Slightly lower confidence
                'algorithm_used': 'feedback_adjusted',
                'reasoning': f"Adjusted from {current_size} based on your feedback: {tight_count} tight, {loose_count} loose, {perfect_count} perfect",
                'adjustment': adjustment,
                'feedback_count': len(feedback)
            }
        except ValueError:
            # Size not in standard order, return base recommendation
            return base_rec
    
    def _collaborative_algorithm(
        self,
        size_charts: List,
        user_measurements: Dict[str, float],
        brand: str,
        category: str,
        user_id: str
    ) -> Optional[Dict]:
        """
        Collaborative filtering - recommend based on similar users.
        
        Find users with similar measurements who bought this brand.
        """
        from app.models import ProductInteraction
        
        # Find similar users (within ±5cm on measurements)
        # This is a placeholder - needs user measurements table
        
        # For now, return None (not enough data)
        return None
    
    def _update_metrics(self, recommendation: Dict):
        """Update performance metrics."""
        self.metrics['total_recommendations'] += 1
        
        algorithm = recommendation.get('algorithm_used', 'unknown')
        if algorithm in self.metrics['algorithm_usage']:
            self.metrics['algorithm_usage'][algorithm] += 1
        
        confidence = recommendation.get('confidence', 0.0)
        if confidence > 0.8:
            self.metrics['confidence_distribution']['high'] += 1
        elif confidence > 0.5:
            self.metrics['confidence_distribution']['medium'] += 1
        else:
            self.metrics['confidence_distribution']['low'] += 1
    
    def get_performance_metrics(self) -> Dict:
        """
        Get current performance metrics.
        
        Returns:
            Dict with all metrics
        """
        from app.models import ProductInteraction, Feedback
        
        # Calculate accuracy from interactions
        interactions_with_both = self.db.query(ProductInteraction).filter(
            ProductInteraction.recommended_size.isnot(None),
            ProductInteraction.selected_size.isnot(None)
        ).all()
        
        if interactions_with_both:
            correct = sum(
                1 for i in interactions_with_both 
                if i.recommended_size == i.selected_size
            )
            accuracy_rate = (correct / len(interactions_with_both)) * 100
        else:
            correct = 0
            accuracy_rate = 0.0
        
        self.metrics['accuracy']['total_checks'] = len(interactions_with_both)
        self.metrics['accuracy']['correct'] = correct
        self.metrics['accuracy']['rate'] = round(accuracy_rate, 1)
        
        # Add feedback stats
        all_feedback = self.db.query(Feedback).all()
        feedback_breakdown = {
            'tight': sum(1 for f in all_feedback if f.fit_result == 'tight'),
            'perfect': sum(1 for f in all_feedback if f.fit_result == 'perfect'),
            'loose': sum(1 for f in all_feedback if f.fit_result == 'loose')
        }
        
        return {
            **self.metrics,
            'feedback_breakdown': feedback_breakdown,
            'total_feedback': len(all_feedback),
            'last_updated': datetime.utcnow().isoformat()
        }
    
    def update_parameters(self, params: Dict) -> Dict:
        """
        Update algorithm parameters from UI.
        
        Args:
            params: New parameter values
            
        Returns:
            Dict with updated parameters
        """
        logger.info(f"Updating parameters: {params}")
        
        # Deep merge parameters
        for algo_name, algo_params in params.items():
            if algo_name in self.params:
                self.params[algo_name].update(algo_params)
        
        # Save to file for persistence
        try:
            with open('recommendation_params.json', 'w') as f:
                json.dump(self.params, f, indent=2)
            logger.info("Parameters saved to file")
        except Exception as e:
            logger.error(f"Failed to save parameters: {e}")
        
        return {
            'success': True,
            'updated_params': self.params,
            'message': 'Parameters updated successfully'
        }
    
    def load_parameters(self):
        """Load saved parameters from file."""
        try:
            with open('recommendation_params.json', 'r') as f:
                saved_params = json.load(f)
                self.params.update(saved_params)
                logger.info("Parameters loaded from file")
        except FileNotFoundError:
            logger.info("No saved parameters found, using defaults")
        except Exception as e:
            logger.error(f"Failed to load parameters: {e}")
    
    def get_size_order_for_category(self, category: str) -> List[str]:
        """Get size order for a category."""
        if category == 'bottoms':
            # Numeric sizes for bottoms
            return ['26', '28', '30', '32', '34', '36', '38', '40', '42', '44']
        else:
            # Letter sizes for tops/dresses
            return ['XXS', 'XS', 'S', 'M', 'L', 'XL', 'XXL', 'XXXL', '3XL']
