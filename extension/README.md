# TrueSize Chrome Extension

A Chrome extension that provides personalized clothing size recommendations while shopping online.

## Features

- 🎯 Automatic product page detection
- 📏 Personalized size recommendations based on body measurements
- 🏷️ Brand-specific fit adjustments (H&M, Zara, Myntra, etc.)
- 💾 Secure local storage of user measurements
- 🎨 Beautiful overlay UI that doesn't disrupt shopping
- ⚡ Real-time API integration with backend service

## Project Structure

```
extension/
├── manifest.json        # Extension configuration (Manifest v3)
├── background.js        # Service worker for background tasks
├── content.js          # Main logic: page detection, API calls, UI injection
├── popup.html          # Extension popup for user settings
├── popup.js            # Popup logic and storage management
├── styles.css          # Overlay UI styles
├── icons/              # Extension icons
│   ├── icon16.png
│   ├── icon48.png
│   └── icon128.png
└── README.md
```

## Prerequisites

1. **Backend API running**: Make sure the FastAPI backend is running at `http://localhost:8000`
   ```bash
   cd ../
   uvicorn app.main:app --reload
   ```

2. **Chrome Browser**: Version 88 or higher (for Manifest v3 support)

## Installation & Setup

### Step 1: Load the Extension

1. Open Chrome and navigate to `chrome://extensions/`
2. Enable **Developer mode** (toggle in top-right corner)
3. Click **Load unpacked**
4. Select the `extension` folder from this project

The extension icon should now appear in your Chrome toolbar!

### Step 2: Configure Your Measurements

1. Click the TrueSize extension icon in the toolbar
2. Enter your measurements:
   - **Height** (in centimeters)
   - **Weight** (in kilograms)
   - **Fit Preference** (regular, slim, or loose)
3. Click **Save Settings**

Your measurements are stored securely in Chrome's local storage and never leave your device except when calling the recommendation API.

### Step 3: Test It Out

1. Visit any supported shopping website:
   - H&M: https://www.hm.com
   - Zara: https://www.zara.com
   - Myntra: https://www.myntra.com
   - Amazon: https://www.amazon.com
   - Or any product page with URL containing `/product`, `/p/`, `/item`, etc.

2. Navigate to a product page (e.g., a t-shirt or jeans)

3. The TrueSize overlay should appear in the top-right corner showing:
   - Your recommended size
   - Confidence score
   - Reasoning

## How It Works

### 1. Page Detection

The content script (`content.js`) automatically detects product pages by:
- Checking URL patterns (`/product`, `/p/`, `/item`, etc.)
- Looking for common product page elements (price, add-to-cart button)

### 2. Brand Extraction

The extension identifies the brand from:
- URL hostname (e.g., `zara.com` → Zara)
- Page metadata
- Predefined brand mapping

### 3. API Call

When a product page is detected:
```javascript
POST http://localhost:8000/recommend-size
{
  "height": 175,
  "weight": 70,
  "brand": "Zara",
  "fit_preference": "regular"
}
```

### 4. UI Overlay

The response is displayed in a beautiful, non-intrusive overlay:
```json
{
  "recommended_size": "M",
  "confidence": 0.8,
  "reason": "Based on BMI (22.86), adjusted for Zara fit"
}
```

## Supported Websites

Currently configured for:
- H&M
- Zara
- Myntra
- AJIO
- Uniqlo
- Gap
- Nike
- Adidas
- Amazon
- Flipkart

**Adding more brands:** Edit the `BRAND_MAP` in `content.js:10`

## Development

### Debugging

1. **View Extension Logs:**
   - Go to `chrome://extensions/`
   - Click "Details" on TrueSize
   - Click "Inspect views: background page" for service worker logs
   - Open DevTools on any page and check console for content script logs

2. **Common Issues:**

   | Issue | Solution |
   |-------|----------|
   | Overlay not appearing | Check if backend is running at `http://localhost:8000` |
   | "Could not connect to service" | Start the FastAPI backend |
   | No size recommendation | Make sure you've set your measurements in the popup |
   | Extension not loading | Check `chrome://extensions/` for errors |

### Hot Reload

After making code changes:
1. Go to `chrome://extensions/`
2. Click the refresh icon on the TrueSize extension
3. Reload any product pages you're testing on

## API Configuration

To change the backend URL, edit `content.js:4`:
```javascript
const API_URL = 'http://localhost:8000/recommend-size';
```

For production, you would change this to your deployed API endpoint.

## Privacy & Security

- All user measurements are stored locally in Chrome's storage
- No data is sent to external servers except the backend API you control
- The extension only activates on product pages
- No tracking or analytics

## Permissions Explained

The extension requires these permissions:

- `activeTab`: To detect and interact with product pages
- `storage`: To save user measurements locally
- `scripting`: To inject the overlay UI
- `<all_urls>`: To work across all shopping websites

## Extending the Extension

### Add New Brand Support

Edit `content.js` and add to `BRAND_MAP`:
```javascript
const BRAND_MAP = {
  'newbrand.com': 'New Brand',
  // ... existing brands
};
```

### Customize UI

Edit `styles.css` to change colors, positioning, or animations.

### Add Features

Some ideas:
- Size conversion (US/EU/UK)
- Product category detection
- Price tracking
- Wishlist integration

## Testing

### Manual Testing Checklist

- [ ] Install extension successfully
- [ ] Set user measurements in popup
- [ ] Visit H&M product page - overlay appears
- [ ] Visit Zara product page - size adjusted for Zara fit
- [ ] Close overlay manually
- [ ] Update measurements - overlay refreshes
- [ ] Test on non-product page - no overlay appears

### Backend Connection Test

```bash
curl http://localhost:8000/
# Should return: {"message":"Welcome to Size Recommendation Service"}
```

## Troubleshooting

### Backend Not Running

```
Error: Could not connect to recommendation service
```

**Solution:** Start the backend:
```bash
cd ../
uvicorn app.main:app --reload
```

### CORS Issues

If you see CORS errors in console, update the FastAPI backend to allow extension origins:

```python
# In app/main.py
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Extension Not Detecting Pages

The extension may not recognize some websites. Check:
1. URL contains product keywords
2. Page has price and add-to-cart elements
3. Check browser console for `[TrueSize]` logs

## Publishing (Future)

To publish to Chrome Web Store:

1. Create a ZIP of the extension folder
2. Go to [Chrome Web Store Developer Dashboard](https://chrome.google.com/webstore/devconsole)
3. Pay one-time $5 developer fee
4. Upload ZIP and fill out listing details
5. Submit for review

**Before publishing:**
- Update `API_URL` to production endpoint
- Add proper icons
- Write store description
- Create promotional images

## License

MIT License - Feel free to modify and extend!

## Contributing

Ideas for contributions:
- More brand mappings
- Machine learning integration
- User feedback system
- A/B testing for confidence scores
- Multi-language support

---

Built with ❤️ for better online shopping
