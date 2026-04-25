# Intelligence System - Quick Start Guide

Get the TrueSize Intelligence System up and running in 5 minutes.

## Prerequisites

- Python 3.13+ with virtual environment activated
- TrueSize database with size charts

## Step 1: Run Migration (30 seconds)

```bash
python3 migrate_add_user_measurements.py
```

Expected output:
```
✅ Successfully created user_measurements table
```

## Step 2: Seed Sample Data (1 minute)

```bash
source venv/bin/activate
python3 seed_intelligence_data.py
```

This creates:
- 5 sample users with body measurements
- 30 product interactions
- 50 feedback entries

## Step 3: Start the Server (10 seconds)

```bash
uvicorn app.main:app --reload
```

Server will start at: `http://localhost:8000`

## Step 4: Open the Dashboard (1 minute)

Visit in your browser:

### Intelligence Dashboard
**URL:** http://localhost:8000/intelligence

Features:
- 📊 Live performance metrics (auto-refreshes every 5s)
- ⚙️ Real-time parameter tuning
- 📈 Algorithm usage charts
- 💯 Accuracy tracking

### API Documentation
**URL:** http://localhost:8000/docs

Test endpoints directly:
- POST `/api/v1/user-measurements` - Save user measurements
- GET `/api/v1/user-measurements/{user_id}` - Retrieve measurements
- POST `/api/v1/recommend-intelligent` - Get AI recommendations
- GET `/api/v1/engine/performance` - View metrics
- POST `/api/v1/engine/parameters` - Update algorithms

## Step 5: Test a Recommendation (2 minutes)

### Using cURL

```bash
# 1. Check if sample user exists
curl http://localhost:8000/api/v1/user-measurements/user_001

# 2. Get intelligent recommendation
curl -X POST http://localhost:8000/api/v1/recommend-intelligent \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_001",
    "brand": "Flying Machine",
    "category": "tops",
    "gender": "male"
  }'
```

### Using the UI (http://localhost:8000/docs)

1. Click on **POST /api/v1/recommend-intelligent**
2. Click **Try it out**
3. Enter:
   ```json
   {
     "user_id": "user_001",
     "brand": "Flying Machine",
     "category": "tops",
     "gender": "male"
   }
   ```
4. Click **Execute**

### Expected Response

```json
{
  "recommended_size": "M",
  "confidence": 0.85,
  "algorithm_used": "weighted_match",
  "reasoning": "Best weighted match for tops: chest:2.1cm, waist:1.8cm",
  "match_distance": 2.5
}
```

## Step 6: Tune Parameters (2 minutes)

1. Go to http://localhost:8000/intelligence
2. Scroll to **Algorithm Parameters** section
3. Try adjusting:
   - **Exact Match Tolerance:** Move slider from 3cm to 5cm
   - **Weighted Match Weights:** Change chest weight from 0.4 to 0.5
   - **Enable/Disable Algorithms:** Toggle switches
4. Click **Save All Parameters**
5. Test recommendation again (should reflect changes)

## Verification Checklist

✅ Migration completed without errors  
✅ Sample data seeded successfully  
✅ Server running on port 8000  
✅ Dashboard loads and shows metrics  
✅ API returns recommendations  
✅ Parameter changes save and apply  

## Common Issues

### "No size charts available"
**Problem:** Brand doesn't have scraped size charts  
**Solution:** Run the scraper first:
```bash
python3 run_myntra_temporal.py
```

### "User measurements not found"
**Problem:** User doesn't exist in database  
**Solution:** Create user via API:
```bash
curl -X POST http://localhost:8000/api/v1/user-measurements \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "your_user_id",
    "chest_cm": 95,
    "waist_cm": 80,
    "gender": "male"
  }'
```

### Dashboard shows 0% accuracy
**Normal:** Not enough data yet. Accuracy improves as:
- Users select sizes (product interactions)
- Users provide feedback
- More recommendations are made

## What's Next?

### Add Real User Measurements

```python
import requests

# Add your measurements
response = requests.post('http://localhost:8000/api/v1/user-measurements', json={
    'user_id': 'your_email@example.com',
    'height_cm': 175,
    'weight_kg': 70,
    'chest_cm': 95,
    'waist_cm': 80,
    'hip_cm': 95,
    'shoulder_cm': 45,
    'gender': 'male',
    'fit_preference': 'regular'
})
```

### Integrate with Chrome Extension

Update your extension to call the intelligent recommendation endpoint:

```javascript
const response = await fetch('http://localhost:8000/api/v1/recommend-intelligent', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    user_id: userId,
    brand: brandName,
    category: productCategory,
    gender: userGender
  })
});

const recommendation = await response.json();
console.log(`Recommended size: ${recommendation.recommended_size}`);
console.log(`Confidence: ${(recommendation.confidence * 100).toFixed(0)}%`);
```

### Monitor Performance

Visit the dashboard regularly to:
- Track accuracy trends
- Identify underperforming algorithms
- Adjust parameters for better results
- Monitor user adoption

### Scrape More Brands

Add more size chart data:
```bash
# Start Temporal server
temporal server start-dev

# In another terminal, start worker
python3 temporal_worker.py

# Run scraper
python3 run_myntra_temporal.py
```

## Architecture Overview

```
User → Chrome Extension → FastAPI Server → Intelligence Engine
                              ↓
                         Database (SQLite)
                              ↓
                    Intelligence Dashboard (UI)
```

## Performance Tips

1. **For Development:** SQLite is fine
2. **For Production:**
   - Use PostgreSQL
   - Add Redis caching
   - Deploy behind load balancer
   - Enable horizontal scaling

## Need Help?

- 📖 Full docs: `INTELLIGENCE_SYSTEM.md`
- 🐛 Check server logs for errors
- 📊 Monitor dashboard for anomalies
- 💬 Review feedback patterns

---

**Time to complete:** ~5 minutes  
**Difficulty:** Easy  
**What you built:** A full AI-powered size recommendation engine with live monitoring!
