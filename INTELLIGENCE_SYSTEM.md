# TrueSize Intelligence System

## Overview

The TrueSize Intelligence System is an advanced recommendation engine that uses multiple algorithms, real-time performance monitoring, and continuous learning from user feedback to provide highly accurate clothing size recommendations.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Intelligence Layer                        │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────────┐      ┌──────────────────┐            │
│  │ Recommendation   │      │  Performance     │            │
│  │    Engine        │◄────►│   Monitoring     │            │
│  │                  │      │                  │            │
│  │ • Exact Match    │      │ • Live Metrics   │            │
│  │ • Weighted Match │      │ • Accuracy Rate  │            │
│  │ • Feedback Adj.  │      │ • Confidence     │            │
│  │ • Collaborative  │      │ • Algorithm Use  │            │
│  └──────────────────┘      └──────────────────┘            │
│           │                         │                        │
│           ├─────────────────────────┤                        │
│           │                         │                        │
│  ┌────────▼─────────┐      ┌───────▼──────────┐            │
│  │  User            │      │  Feedback Loop   │            │
│  │  Measurements    │      │                  │            │
│  │                  │      │ • Tight/Loose    │            │
│  │ • Body Metrics   │      │ • Perfect Fit    │            │
│  │ • Preferences    │      │ • Continuous     │            │
│  │ • History        │      │   Learning       │            │
│  └──────────────────┘      └──────────────────┘            │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

## Features

### 1. Multi-Algorithm Recommendation Engine

#### Exact Match Algorithm
- Finds sizes within a tolerance range of user measurements
- **Parameters:**
  - `tolerance_cm`: ±3cm by default
  - Can be tuned from UI (1-10cm)
- **Best for:** Standard body types with clear size chart matches

#### Weighted Match Algorithm
- Assigns different importance to different measurements
- **Default Weights:**
  - Chest: 40%
  - Waist: 30%
  - Hip: 20%
  - Shoulder: 10%
- **Category-Specific Weights:**
  - Tops: Chest (50%) > Shoulder (30%) > Waist (20%)
  - Bottoms: Waist (50%) > Hip (30%) > Inseam (20%)
- **Best for:** When precise matches aren't available

#### Feedback-Adjusted Algorithm
- Learns from user's past feedback
- Adjusts recommendations up/down based on history
- **Parameters:**
  - `adjustment_factor`: How much to adjust (0.5-2.0)
  - `min_feedback_count`: Minimum feedback needed (default: 3)
- **Best for:** Repeat users with established preferences

#### Collaborative Filtering
- Recommends based on similar users
- **Parameters:**
  - `min_similar_users`: Minimum similar users needed (default: 5)
- **Status:** Currently disabled (needs more data)
- **Best for:** Large user bases with diverse data

### 2. Live Performance Monitoring

#### Key Metrics
- **Accuracy Rate:** % of recommendations matching user selections
- **Total Recommendations:** Lifetime recommendation count
- **Confidence Score:** Average confidence level (0-100%)
- **Active Users:** Users with saved measurements

#### Algorithm Analytics
- Usage distribution across algorithms
- Confidence breakdown (High/Medium/Low)
- Feedback distribution (Tight/Perfect/Loose)

#### Real-Time Updates
- Dashboard auto-refreshes every 5 seconds
- Live status indicators
- Instant feedback on parameter changes

### 3. Parameter Tuning UI

All algorithm parameters can be adjusted in real-time from the dashboard:

- **Enable/Disable Algorithms:** Toggle individual algorithms on/off
- **Adjust Tolerances:** Fine-tune matching thresholds
- **Modify Weights:** Change importance of different measurements
- **Set Thresholds:** Configure minimum data requirements

Changes are saved automatically and persist across restarts.

## API Endpoints

### User Measurements

#### Save User Measurements
```bash
POST /api/v1/user-measurements

{
  "user_id": "user_123",
  "height_cm": 175,
  "weight_kg": 70,
  "chest_cm": 95,
  "waist_cm": 80,
  "hip_cm": 95,
  "shoulder_cm": 45,
  "sleeve_cm": 60,
  "inseam_cm": 80,
  "gender": "male",
  "age": 28,
  "fit_preference": "regular",
  "measurement_method": "manual"
}
```

#### Get User Measurements
```bash
GET /api/v1/user-measurements/{user_id}
```

### Intelligent Recommendations

#### Get Size Recommendation
```bash
POST /api/v1/recommend-intelligent

{
  "user_id": "user_123",
  "brand": "Flying Machine",
  "category": "tops",
  "gender": "male",
  "product_url": "https://example.com/product"
}
```

**Response:**
```json
{
  "recommended_size": "M",
  "confidence": 0.85,
  "algorithm_used": "weighted_match",
  "reasoning": "Best weighted match for tops: chest:2.1cm, waist:1.8cm",
  "match_distance": 2.5
}
```

### Engine Management

#### Get Performance Metrics
```bash
GET /api/v1/engine/performance
```

**Response:**
```json
{
  "total_recommendations": 150,
  "algorithm_usage": {
    "exact_match": 45,
    "weighted_match": 75,
    "feedback_adjusted": 25,
    "collaborative": 5
  },
  "confidence_distribution": {
    "high": 100,
    "medium": 40,
    "low": 10
  },
  "accuracy": {
    "total_checks": 120,
    "correct": 96,
    "rate": 80.0
  },
  "feedback_breakdown": {
    "tight": 15,
    "perfect": 90,
    "loose": 15
  }
}
```

#### Get Current Parameters
```bash
GET /api/v1/engine/parameters
```

#### Update Parameters
```bash
POST /api/v1/engine/parameters

{
  "parameters": {
    "exact_match": {
      "enabled": true,
      "tolerance_cm": 4.0
    },
    "weighted_match": {
      "tolerance_cm": 6.0,
      "weights": {
        "chest": 0.5,
        "waist": 0.3,
        "hip": 0.15,
        "shoulder": 0.05
      }
    }
  }
}
```

## Database Schema

### user_measurements
```sql
CREATE TABLE user_measurements (
  id INTEGER PRIMARY KEY,
  user_id TEXT UNIQUE NOT NULL,
  height_cm INTEGER,
  weight_kg INTEGER,
  chest_cm INTEGER,
  waist_cm INTEGER,
  hip_cm INTEGER,
  shoulder_cm INTEGER,
  sleeve_cm INTEGER,
  inseam_cm INTEGER,
  gender TEXT NOT NULL DEFAULT 'unisex',
  age INTEGER,
  fit_preference TEXT DEFAULT 'regular',
  measurement_method TEXT,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL
);
```

## Setup Instructions

### 1. Run Database Migration
```bash
python3 migrate_add_user_measurements.py
```

### 2. Seed Sample Data (Optional)
```bash
source venv/bin/activate
python3 seed_intelligence_data.py
```

This creates:
- 5 sample users with measurements
- 30 product interactions
- 50 feedback entries

### 3. Start the Server
```bash
uvicorn app.main:app --reload
```

### 4. Access the Dashboard
Open your browser and visit:
- **Intelligence Dashboard:** http://localhost:8000/intelligence
- **Analytics Dashboard:** http://localhost:8000/dashboard
- **API Documentation:** http://localhost:8000/docs

## Usage Guide

### For Developers

#### Integrate Recommendations
```python
from app.recommendation_engine import RecommendationEngine
from app.database import SessionLocal

db = SessionLocal()
engine = RecommendationEngine(db)
engine.load_parameters()

# Get recommendation
result = engine.recommend_size(
    brand="Flying Machine",
    category="tops",
    user_measurements={
        "chest_cm": 95,
        "waist_cm": 80,
        "hip_cm": 95
    },
    gender="male",
    fit_preference="regular",
    user_id="user_123"
)

print(f"Recommended: {result['recommended_size']}")
print(f"Confidence: {result['confidence']}")
print(f"Reasoning: {result['reasoning']}")
```

#### Collect User Measurements
Multiple methods supported:
- **Manual Input:** User enters measurements
- **Photo Analysis:** OpenCV/MediaPipe body measurement estimation
- **AR Scan:** AR-based body scanning (mobile)

#### Process Feedback
```python
from app.feedback_service import FeedbackService

service = FeedbackService(db)
feedback = service.submit_feedback(
    user_id="user_123",
    brand="Flying Machine",
    category="tops",
    recommended_size="M",
    fit_result="perfect"  # or "tight" or "loose"
)
```

### For End Users

1. **Enter Measurements:**
   - Manually input body measurements
   - Or use photo-based estimation (future)

2. **Browse Products:**
   - Get size recommendations automatically
   - See confidence scores for each recommendation

3. **Provide Feedback:**
   - After purchase, mark if size was tight/perfect/loose
   - System learns and improves over time

4. **Track Accuracy:**
   - View personal recommendation accuracy
   - See how your preferences evolve

## Performance Optimization

### Improving Accuracy

1. **Collect More Data:**
   - More users → Better collaborative filtering
   - More feedback → Better adjustments
   - More size charts → Better matches

2. **Tune Parameters:**
   - Adjust tolerances based on accuracy metrics
   - Weight measurements differently per category
   - Enable/disable algorithms based on performance

3. **Category-Specific Models:**
   - Tops focus on chest/shoulder
   - Bottoms focus on waist/hip
   - Dresses use full body metrics

### Scaling Considerations

- **Database:** SQLite works for development; use PostgreSQL for production
- **Caching:** Add Redis for frequently accessed recommendations
- **Async Processing:** Use Celery for batch recommendation updates
- **Load Balancing:** Deploy multiple API instances behind load balancer

## Monitoring & Analytics

### Key Questions to Track

1. **Is the system accurate?**
   - Track accuracy rate over time
   - Compare across algorithms
   - Segment by category/brand

2. **Which algorithm works best?**
   - Monitor algorithm usage distribution
   - Compare confidence scores
   - A/B test different parameters

3. **Are users satisfied?**
   - Track feedback sentiment (tight/perfect/loose)
   - Monitor return rates (if available)
   - Survey user satisfaction

4. **Where can we improve?**
   - Identify brands with low accuracy
   - Find categories needing more data
   - Detect outlier user patterns

## Future Enhancements

### Short Term
- [ ] Add body type classification (ectomorph, mesomorph, endomorph)
- [ ] Implement brand-specific bias adjustments
- [ ] Add measurement uncertainty/confidence
- [ ] Create mobile measurement capture (photo-based)

### Medium Term
- [ ] Deep learning size prediction model
- [ ] Virtual try-on integration
- [ ] Multi-language support
- [ ] Social proof (what similar users bought)

### Long Term
- [ ] Real-time inventory integration
- [ ] Dynamic pricing based on fit likelihood
- [ ] Personal style recommendations
- [ ] Virtual wardrobe management

## Troubleshooting

### Low Accuracy Rate
- Check if size charts are correctly scraped
- Verify user measurements are accurate
- Ensure feedback is being collected
- Adjust algorithm parameters

### No Recommendations
- Verify size charts exist for the brand
- Check user has saved measurements
- Ensure at least one algorithm is enabled
- Look for errors in server logs

### Slow Performance
- Add database indexes on frequently queried fields
- Cache recommendation results for repeat requests
- Profile slow queries with EXPLAIN
- Consider upgrading database

## Contributing

When adding new algorithms:

1. Implement in `app/recommendation_engine.py`
2. Add parameters to `params` dict
3. Update `recommend_size()` to call new algorithm
4. Add UI controls in `intelligence_dashboard.html`
5. Update this documentation

## License

Proprietary - TrueSize AI

## Support

For questions or issues, contact the development team.
