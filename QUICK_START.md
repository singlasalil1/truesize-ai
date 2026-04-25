# Quick Start Guide - TrueSize v2.0 with Feedback Loop

Get the complete TrueSize system up and running in 5 minutes.

---

## 📋 Prerequisites

- Python 3.8+
- Chrome browser
- Terminal/Command Line

---

## 🚀 Step-by-Step Setup

### 1. Install Python Dependencies

```bash
cd /Users/salilsingla/Desktop/personal/truesize-ai
pip install -r requirements.txt
```

**Expected output:**
```
Successfully installed fastapi-0.115.0 uvicorn-0.32.0 pydantic-2.9.0 sqlalchemy-2.0.23
```

---

### 2. Initialize Database

```bash
python init_db.py
```

**What to choose:**
- Type `c` to create sample data (recommended for testing)
- Type `s` to skip sample data

**Expected output:**
```
✓ Database schema created successfully
✓ Created 50 sample feedback records
✅ Database initialization complete!
```

---

### 3. Start Backend Server

```bash
uvicorn app.main:app --reload
```

**Expected output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
✓ Database initialized successfully
🚀 Size Recommendation Service started successfully
```

**Keep this terminal open!**

---

### 4. Test the API (New Terminal)

Open a new terminal and run:

```bash
./test_feedback_loop.sh
```

**Expected output:**
```
✅ Feedback loop working correctly!
   Size was increased after 'tight' feedback.
```

---

### 5. Load Chrome Extension

1. Open Chrome and go to `chrome://extensions/`

2. Enable **Developer mode** (toggle in top-right)

3. Click **Load unpacked**

4. Select folder: `/Users/salilsingla/Desktop/personal/truesize-ai/extension`

5. Extension should appear with TrueSize icon

---

### 6. Configure Your Measurements

1. Click the **TrueSize** icon in Chrome toolbar

2. Enter your details:
   - Height: 175 cm (example)
   - Weight: 70 kg (example)
   - Fit Preference: Regular

3. Click **Save Settings**

---

### 7. Test on a Product Page

Visit any of these sites:
- https://www.hm.com/ → Search for "t-shirt" → Click any product
- https://www.zara.com/ → Click any clothing item
- https://www.myntra.com/ → Click any product

**Expected result:**
A purple overlay appears in top-right with:
- Your recommended size
- Confidence score
- Three feedback buttons

---

### 8. Test the Feedback Loop

1. **Click one of the feedback buttons:**
   - 😣 Too Tight
   - 👍 Perfect
   - 😐 Too Loose

2. **See confirmation:**
   ```
   ✅ Thanks! We'll improve your fit next time.
   ```

3. **Refresh the page**

4. **Verify personalization:**
   - If you clicked "Too Tight" → Size should increase (M → L)
   - If you clicked "Too Loose" → Size should decrease (L → M)
   - Reason should say "personalized based on your feedback"

---

## ✅ Verification Checklist

- [ ] Backend running on http://localhost:8000
- [ ] Database file created: `truesize.db`
- [ ] Test script passes
- [ ] Extension loaded in Chrome
- [ ] Measurements saved in extension
- [ ] Overlay appears on product pages
- [ ] Feedback buttons work
- [ ] Next recommendation is personalized

---

## 🔍 Quick Tests

### Test 1: Check API is running

```bash
curl http://localhost:8000/
```

**Expected:**
```json
{
  "message": "Welcome to Size Recommendation Service",
  "version": "2.0.0",
  "features": ["BMI-based recommendations", "Feedback loop", "Brand adjustments"]
}
```

### Test 2: Check database

```bash
sqlite3 truesize.db "SELECT COUNT(*) FROM feedback;"
```

**Expected:**
```
50
```
(or more if you've added feedback via extension)

### Test 3: Get recommendation

```bash
curl -X POST "http://localhost:8000/recommend-size" \
  -H "Content-Type: application/json" \
  -d '{
    "height": 175,
    "weight": 70,
    "brand": "Zara",
    "fit_preference": "regular"
  }'
```

**Expected:**
```json
{
  "recommended_size": "M",
  "confidence": 0.9,
  "reason": "Based on BMI (22.86), adjusted for Zara fit"
}
```

### Test 4: Submit feedback

```bash
curl -X POST "http://localhost:8000/api/v1/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test_123",
    "brand": "Zara",
    "category": "clothing",
    "recommended_size": "M",
    "fit_result": "tight"
  }'
```

**Expected:**
```json
{
  "success": true,
  "message": "Thank you! Your feedback will improve future recommendations.",
  "feedback_id": 51
}
```

---

## 🐛 Common Issues

### Issue: "ModuleNotFoundError: No module named 'fastapi'"

**Fix:**
```bash
pip install -r requirements.txt
```

### Issue: "Database locked" or "table already exists"

**Fix:**
```bash
rm truesize.db
python init_db.py
```

### Issue: Extension not appearing on product pages

**Fix:**
1. Check backend is running: `curl http://localhost:8000/`
2. Open browser console (F12) → Look for `[TrueSize]` logs
3. Reload extension: `chrome://extensions/` → Click refresh icon

### Issue: Feedback not personalizing

**Fix:**
1. Ensure `user_id` is consistent - check browser console:
   ```javascript
   chrome.storage.local.get(['userId'], (r) => console.log(r));
   ```

2. Check feedback was saved:
   ```bash
   sqlite3 truesize.db "SELECT * FROM feedback ORDER BY created_at DESC LIMIT 5;"
   ```

---

## 📚 Next Steps

### Explore the API

Visit: http://localhost:8000/docs

Interactive API documentation with "Try it out" buttons!

### View Database

```bash
sqlite3 truesize.db
```

Useful queries:
```sql
-- View all feedback
SELECT * FROM feedback ORDER BY created_at DESC LIMIT 10;

-- Count feedback by brand
SELECT brand, COUNT(*) as count FROM feedback GROUP BY brand;

-- See fit patterns
SELECT brand, fit_result, COUNT(*) as count
FROM feedback
GROUP BY brand, fit_result
ORDER BY brand, count DESC;
```

### Read Documentation

- **[FEEDBACK_LOOP.md](./FEEDBACK_LOOP.md)** - Complete API & architecture
- **[FEEDBACK_FEATURE_SUMMARY.md](./FEEDBACK_FEATURE_SUMMARY.md)** - Implementation details
- **[TROUBLESHOOTING.md](./TROUBLESHOOTING.md)** - Common issues & solutions

---

## 🎯 What You Just Built

✅ **Backend API** with size recommendations
✅ **Feedback system** to capture user experiences
✅ **Machine learning-ready** data pipeline (Kafka placeholder)
✅ **Chrome extension** with interactive UI
✅ **Personalization engine** that learns from feedback
✅ **Analytics** to track brand-specific patterns

**Total code:** ~2,000 lines
**Technologies:** FastAPI, SQLAlchemy, Chrome Extension API, JavaScript
**Ready for:** Production deployment with PostgreSQL + Kafka

---

## 🚀 Production Deployment

To deploy to production:

1. **Switch to PostgreSQL:**
   ```python
   # app/database.py
   DATABASE_URL = "postgresql://user:password@host/dbname"
   ```

2. **Enable Kafka:**
   ```bash
   # requirements.txt
   kafka-python==2.0.2  # Uncomment
   ```

   Update `feedback_service.py` to use real Kafka producer

3. **Secure CORS:**
   ```python
   # app/main.py
   allow_origins=["https://yourdomain.com"]
   ```

4. **Deploy backend:**
   ```bash
   # Using Docker, Heroku, AWS, etc.
   ```

5. **Update extension:**
   ```javascript
   // extension/content.js
   const API_URL = 'https://api.yourdomain.com/recommend-size';
   ```

6. **Publish extension** to Chrome Web Store

---

**🎉 Congratulations! You have a fully functional size recommendation system with feedback loop!**

For questions or issues, check [TROUBLESHOOTING.md](./TROUBLESHOOTING.md)
