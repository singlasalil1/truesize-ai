# Feedback Loop Documentation

Complete guide to the TrueSize feedback system that enables continuous improvement of size recommendations.

---

## 🎯 Overview

The feedback loop allows users to provide feedback on whether recommended sizes fit well, which is then used to personalize future recommendations.

### How It Works

```
┌─────────────┐     ┌──────────────┐     ┌───────────────┐
│   User gets │ ──> │  User tries  │ ──> │ User provides │
│  size rec.  │     │  the product │     │   feedback    │
└─────────────┘     └──────────────┘     └───────────────┘
                                                 │
                                                 ▼
┌─────────────────────────────────────────────────────────┐
│         Feedback stored in database & published         │
│             as event for ML pipeline                    │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
                  ┌───────────────────────┐
                  │   Next recommendation │
                  │   is automatically    │
                  │     personalized      │
                  └───────────────────────┘
```

---

## 🏗️ Architecture

### Backend Components

```
app/
├── database.py              # SQLAlchemy setup & session management
├── models.py                # Database & API models
│   ├── Feedback (DB table)
│   ├── FeedbackRequest (API)
│   └── FeedbackResponse (API)
├── feedback_repository.py   # Data access layer
├── feedback_service.py      # Business logic & event publishing
└── main.py                  # API endpoints
```

### Database Schema

```sql
CREATE TABLE feedback (
    id INTEGER PRIMARY KEY,
    user_id VARCHAR NOT NULL,
    brand VARCHAR NOT NULL,
    category VARCHAR NOT NULL DEFAULT 'clothing',
    recommended_size VARCHAR NOT NULL,
    fit_result VARCHAR NOT NULL,  -- 'tight', 'perfect', or 'loose'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_user_brand (user_id, brand),
    INDEX idx_brand_fit (brand, fit_result)
);
```

---

## 📡 API Endpoints

### 1. Submit Feedback

**Endpoint:** `POST /api/v1/feedback`

**Request:**
```json
{
  "user_id": "user_123abc",
  "brand": "Zara",
  "category": "clothing",
  "recommended_size": "M",
  "fit_result": "tight"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Thank you! Your feedback will improve future recommendations.",
  "feedback_id": 42
}
```

**Fit Result Options:**
- `"tight"` - Size was too small, recommend larger next time
- `"perfect"` - Size was perfect, keep same recommendation
- `"loose"` - Size was too large, recommend smaller next time

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/api/v1/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_123",
    "brand": "H&M",
    "category": "clothing",
    "recommended_size": "M",
    "fit_result": "perfect"
  }'
```

---

### 2. Get Recommendation (with feedback personalization)

**Endpoint:** `POST /recommend-size`

**Request:**
```json
{
  "height": 175,
  "weight": 70,
  "brand": "Zara",
  "fit_preference": "regular",
  "user_id": "user_123abc"
}
```

**Response (first time - no feedback):**
```json
{
  "recommended_size": "M",
  "confidence": 0.8,
  "reason": "Based on BMI (22.86), adjusted for Zara fit"
}
```

**Response (after "tight" feedback):**
```json
{
  "recommended_size": "L",
  "confidence": 0.85,
  "reason": "Based on BMI (22.86), adjusted for Zara fit, personalized based on your feedback"
}
```

---

### 3. Get Brand Statistics

**Endpoint:** `GET /api/v1/feedback/stats/{brand}`

**Example:**
```bash
curl "http://localhost:8000/api/v1/feedback/stats/Zara"
```

**Response:**
```json
{
  "brand": "Zara",
  "total_feedback": 127,
  "tight_percentage": 45.67,
  "perfect_percentage": 38.58,
  "loose_percentage": 15.75
}
```

---

## 🔄 Feedback Flow

### 1. Backend Processing

```python
# feedback_service.py

def submit_feedback(user_id, brand, size, fit_result):
    # 1. Validate input
    if fit_result not in ['tight', 'perfect', 'loose']:
        raise ValueError("Invalid fit_result")

    # 2. Save to database
    feedback = repository.save_feedback(...)

    # 3. Publish event (placeholder for Kafka)
    _publish_feedback_event(feedback)

    return feedback
```

### 2. Recommendation Adjustment

```python
# size_logic.py

def adjust_for_feedback(size, fit_result):
    size_order = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]

    if fit_result == "tight":
        return size_order[current_index + 1]  # One size up
    elif fit_result == "loose":
        return size_order[current_index - 1]  # One size down

    return size  # "perfect" - no change
```

### 3. Event Publishing (Future)

```python
# Placeholder for Kafka integration

def _publish_feedback_event(feedback):
    event = {
        'event_type': 'feedback_submitted',
        'user_id': feedback.user_id,
        'brand': feedback.brand,
        'recommended_size': feedback.recommended_size,
        'fit_result': feedback.fit_result,
        'timestamp': feedback.created_at.isoformat()
    }

    # TODO: Publish to Kafka topic 'feedback-events'
    # kafka_producer.send('feedback-events', event)

    print(f"[EVENT] {event}")
```

---

## 🌐 Chrome Extension Integration

### User ID Generation

```javascript
// content.js

async function ensureUserId() {
  const result = await chrome.storage.local.get(['userId']);

  if (!result.userId) {
    const userId = 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    await chrome.storage.local.set({ userId });
  }
}
```

### Feedback Submission

```javascript
// content.js

async function handleFeedbackClick(button) {
  const fitResult = button.getAttribute('data-feedback');

  const response = await fetch(FEEDBACK_API_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      user_id: currentRecommendation.userId,
      brand: currentRecommendation.brand,
      category: 'clothing',
      recommended_size: currentRecommendation.recommended_size,
      fit_result: fitResult
    })
  });

  // Show confirmation message
  showConfirmation("Thanks! We'll improve your fit next time.");
}
```

### UI Components

The extension shows three feedback buttons:

```
┌─────────────────────────────────────────┐
│  Did this size fit well?                │
│                                         │
│  [😣 Too Tight] [👍 Perfect] [😐 Too Loose] │
└─────────────────────────────────────────┘
```

---

## 🧪 Testing the Feedback Loop

### Step 1: Initialize Database

```bash
python init_db.py
```

### Step 2: Start Backend

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Step 3: Test Feedback Endpoint

```bash
# Submit feedback
curl -X POST "http://localhost:8000/api/v1/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test_user_1",
    "brand": "Zara",
    "category": "clothing",
    "recommended_size": "M",
    "fit_result": "tight"
  }'

# Expected: {"success": true, "message": "...", "feedback_id": 1}
```

### Step 4: Test Personalized Recommendation

```bash
# First recommendation (no feedback)
curl -X POST "http://localhost:8000/recommend-size" \
  -H "Content-Type: application/json" \
  -d '{
    "height": 175,
    "weight": 70,
    "brand": "Zara",
    "fit_preference": "regular",
    "user_id": "test_user_1"
  }'

# Expected: Size M, reason includes "adjusted for Zara fit, personalized based on your feedback"
# Because of "tight" feedback, recommendation adjusted from M → L
```

### Step 5: Test in Chrome Extension

1. Load the extension in Chrome
2. Visit a product page (e.g., H&M, Zara)
3. Get size recommendation
4. Click one of the feedback buttons
5. Refresh the page
6. Verify next recommendation is adjusted

---

## 📊 Analyzing Feedback Data

### Query Database Directly

```bash
# Using SQLite CLI
sqlite3 truesize.db

SELECT * FROM feedback ORDER BY created_at DESC LIMIT 10;

SELECT brand, fit_result, COUNT(*) as count
FROM feedback
GROUP BY brand, fit_result
ORDER BY brand, count DESC;
```

### Using Python

```python
from app.database import SessionLocal
from app.models import Feedback

db = SessionLocal()

# Get all feedback for a user
feedbacks = db.query(Feedback).filter(
    Feedback.user_id == "user_123"
).all()

for f in feedbacks:
    print(f"{f.brand}: {f.recommended_size} → {f.fit_result}")
```

---

## 🚀 Future Enhancements

### 1. Kafka Integration

When ready to scale:

```python
# Install Kafka client
# pip install kafka-python

from kafka import KafkaProducer

producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

def _publish_feedback_event(feedback):
    event = create_feedback_event(feedback)
    producer.send('feedback-events', event)
    producer.flush()
```

### 2. ML Pipeline

```
Kafka Topic: feedback-events
       │
       ▼
┌──────────────────┐
│  Spark Streaming │ ──> Feature Engineering
└──────────────────┘
       │
       ▼
┌──────────────────┐
│  ML Model        │ ──> Train/Update Size Model
│  (TensorFlow)    │
└──────────────────┘
       │
       ▼
┌──────────────────┐
│  Model Serving   │ ──> Updated Recommendations
└──────────────────┘
```

### 3. Advanced Analytics

- A/B testing different recommendation strategies
- Cohort analysis (brand-specific patterns)
- Seasonal adjustments
- Product category-specific models

---

## 🔐 Privacy & Data

- User IDs are randomly generated and stored locally
- No personal data collected beyond measurements
- Feedback is anonymized for analytics
- Users can clear their data via extension settings

---

## 📝 API Changelog

### v2.0.0 (Current)
- ✅ Added feedback endpoint (`/api/v1/feedback`)
- ✅ Added `user_id` to recommendation request
- ✅ Personalized recommendations based on feedback
- ✅ Brand statistics endpoint
- ✅ Database layer with SQLAlchemy
- ✅ Event publishing placeholder for Kafka

### v1.0.0
- Basic size recommendation based on BMI
- Brand-specific adjustments
- CORS support for extension

---

## 🐛 Troubleshooting

### Feedback Not Saving

**Check database connection:**
```bash
sqlite3 truesize.db "SELECT COUNT(*) FROM feedback;"
```

**Check backend logs:**
```
[EVENT] Feedback submitted: {...}
```

### Recommendations Not Personalizing

**Verify user_id is consistent:**
```javascript
// In browser console
chrome.storage.local.get(['userId'], (result) => {
  console.log('User ID:', result.userId);
});
```

**Check feedback exists:**
```bash
sqlite3 truesize.db "SELECT * FROM feedback WHERE user_id = 'user_xxx';"
```

---

## 📚 Related Documentation

- [README.md](./README.md) - Backend setup
- [extension/README.md](./extension/README.md) - Extension setup
- [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) - Common issues
- [API Docs](http://localhost:8000/docs) - Interactive API documentation

---

**Built with ❤️ for better online shopping experiences**
