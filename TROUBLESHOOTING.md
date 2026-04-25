# Troubleshooting Guide

Common issues and solutions for the TrueSize project.

## Backend Issues

### 1. CORS Error: "405 Method Not Allowed" for OPTIONS

**Problem:**
```
"OPTIONS /recommend-size HTTP/1.1" 405 Method Not Allowed
```

**Solution:**
CORS middleware is already configured in `app/main.py`. If you see this error:

1. **Restart the FastAPI server:**
   ```bash
   # Stop current server (Ctrl+C)
   uvicorn app.main:app --reload
   ```

2. **Verify CORS middleware is loaded:**
   ```bash
   curl -X OPTIONS http://localhost:8000/recommend-size -v
   ```
   Should return `200 OK`

3. **Check the code includes:**
   ```python
   from fastapi.middleware.cors import CORSMiddleware

   app.add_middleware(
       CORSMiddleware,
       allow_origins=["*"],
       allow_credentials=True,
       allow_methods=["*"],
       allow_headers=["*"],
   )
   ```

### 2. Backend Not Running

**Problem:**
Extension shows "Could not connect to recommendation service"

**Solution:**
```bash
cd /Users/salilsingla/Desktop/personal/truesize-ai
uvicorn app.main:app --reload
```

Verify it's running:
```bash
curl http://localhost:8000/
# Should return: {"message":"Welcome to Size Recommendation Service","docs":"/docs"}
```

### 3. Import Errors

**Problem:**
```
ModuleNotFoundError: No module named 'fastapi'
```

**Solution:**
```bash
pip install -r requirements.txt
```

Or activate your virtual environment first:
```bash
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

---

## Chrome Extension Issues

### 1. Extension Not Loading

**Problem:**
Extension shows errors in `chrome://extensions/`

**Solution:**
1. Check all required files exist:
   ```
   extension/
   ├── manifest.json
   ├── background.js
   ├── content.js
   ├── popup.html
   ├── popup.js
   ├── styles.css
   └── icons/
       ├── icon16.png
       ├── icon48.png
       └── icon128.png
   ```

2. Click "Errors" button to see specific error messages

3. Try reloading: Click refresh icon on extension card

### 2. Overlay Not Appearing

**Problem:**
Visit product page, but no TrueSize overlay shows up

**Solutions:**

**Check 1: Backend is running**
```bash
curl http://localhost:8000/
```

**Check 2: User data is saved**
- Click extension icon
- Verify height, weight, and fit preference are set
- Click "Save Settings"

**Check 3: It's a product page**
- URL should contain: `/product`, `/p/`, `/item`, etc.
- Or page should have price + add-to-cart button

**Check 4: Check browser console**
- Open DevTools (F12)
- Look for `[TrueSize]` log messages
- Check for error messages

**Check 5: Extension permissions**
- Go to `chrome://extensions/`
- Click "Details" on TrueSize
- Ensure "Allow on all sites" is enabled

### 3. Overlay Appears but Shows Error

**Problem:**
Red error overlay: "Could not connect to recommendation service"

**Solution:**
Backend is not running or not accessible.

```bash
# Terminal 1: Start backend
cd /Users/salilsingla/Desktop/personal/truesize-ai
uvicorn app.main:app --reload

# Terminal 2: Test connection
curl -X POST http://localhost:8000/recommend-size \
  -H "Content-Type: application/json" \
  -d '{"height":175,"weight":70,"brand":"H&M","fit_preference":"regular"}'
```

### 4. "Set up your measurements" Message

**Problem:**
Overlay shows welcome message instead of size recommendation

**Solution:**
You haven't configured your measurements yet:
1. Click TrueSize extension icon in toolbar
2. Enter height, weight, and fit preference
3. Click "Save Settings"
4. Reload the product page

### 5. Wrong Brand Detected

**Problem:**
Extension shows wrong brand or "Unknown" brand

**Solution:**
Add brand to `content.js`:

```javascript
// Line ~10 in content.js
const BRAND_MAP = {
  'yourbrand.com': 'Your Brand Name',
  // ... existing brands
};
```

Then reload extension:
1. `chrome://extensions/`
2. Click refresh icon on TrueSize
3. Reload product page

---

## Debugging Tips

### Backend Debugging

**View all requests:**
FastAPI auto-logs all requests. Check your terminal where uvicorn is running.

**Test API directly:**
```bash
# Test size recommendation
curl -X POST http://localhost:8000/recommend-size \
  -H "Content-Type: application/json" \
  -d '{
    "height": 175,
    "weight": 70,
    "brand": "Zara",
    "fit_preference": "regular"
  }' | python -m json.tool
```

**Interactive API docs:**
Visit `http://localhost:8000/docs` to test endpoints in browser.

### Extension Debugging

**View content script logs:**
1. Open product page
2. Press F12 to open DevTools
3. Go to Console tab
4. Filter by `TrueSize`

**View background service worker logs:**
1. Go to `chrome://extensions/`
2. Find TrueSize extension
3. Click "Inspect views: service worker"
4. Check Console tab

**View stored user data:**
```javascript
// In browser console:
chrome.storage.local.get(['height', 'weight', 'fitPreference'], (result) => {
  console.log(result);
});
```

**Clear stored data (reset):**
```javascript
// In browser console:
chrome.storage.local.clear(() => {
  console.log('Storage cleared');
});
```

**Check if content script is injected:**
```javascript
// In browser console on product page:
document.getElementById('truesize-overlay')
// Should return null if not shown, or the overlay element if shown
```

---

## Network Issues

### Localhost Not Accessible

**Problem:**
Extension can't reach `http://localhost:8000`

**Solution:**

1. **Verify backend is running on port 8000:**
   ```bash
   lsof -i :8000
   # or
   netstat -an | grep 8000
   ```

2. **Try 127.0.0.1 instead of localhost:**
   Edit `extension/content.js`:
   ```javascript
   const API_URL = 'http://127.0.0.1:8000/recommend-size';
   ```

3. **Check firewall settings**
   Ensure localhost connections are allowed

---

## Common Error Messages

| Error | Cause | Solution |
|-------|-------|----------|
| `405 Method Not Allowed` | CORS not configured | Restart backend after adding CORS middleware |
| `Failed to fetch` | Backend not running | Start backend with `uvicorn app.main:app --reload` |
| `net::ERR_CONNECTION_REFUSED` | Backend not running or wrong port | Check backend is on port 8000 |
| `422 Unprocessable Entity` | Invalid request data | Check height/weight are numbers |
| `Extension not detected` | Not in developer mode | Enable developer mode in `chrome://extensions/` |

---

## Getting Help

If you're still having issues:

1. **Check the logs:**
   - Backend: Terminal where uvicorn is running
   - Extension: Browser DevTools console + service worker console

2. **Verify the setup:**
   - Backend is running: `curl http://localhost:8000/`
   - Extension is loaded: Check `chrome://extensions/`
   - User data is saved: Open extension popup

3. **Test individually:**
   - Test backend API with curl first
   - Then test extension on a known product page (e.g., H&M)

4. **Fresh start:**
   ```bash
   # Backend
   Ctrl+C to stop
   uvicorn app.main:app --reload

   # Extension
   chrome://extensions/ → Click refresh icon
   Reload product page
   ```

---

**Last Updated:** 2026-04-13
