// Configuration
const API_URL = 'http://localhost:8000/recommend-size';
const FEEDBACK_API_URL = 'http://localhost:8000/api/v1/feedback';
const OVERLAY_ID = 'truesize-overlay';

// Brand mapping based on URL patterns
const BRAND_MAP = {
  'hm.com': 'H&M',
  'zara.com': 'Zara',
  'myntra.com': 'Myntra',
  'ajio.com': 'AJIO',
  'uniqlo.com': 'Uniqlo',
  'gap.com': 'Gap',
  'nike.com': 'Nike',
  'adidas.com': 'Adidas',
  'amazon.com': 'Amazon',
  'flipkart.com': 'Flipkart'
};

// Global state to track current recommendation
let currentRecommendation = null;

// Main initialization
(async function init() {
  // Check if this is a product page
  if (!isProductPage()) {
    return;
  }

  // Ensure user has a unique ID
  await ensureUserId();

  // Check if user has configured their measurements
  const userData = await getUserData();
  if (!userData) {
    showSetupPrompt();
    return;
  }

  // Extract page information
  const pageInfo = extractPageInfo();
  if (!pageInfo.brand) {
    console.log('[TrueSize] Could not detect brand');
    return;
  }

  // Call API and show recommendation
  await fetchAndShowRecommendation(userData, pageInfo);
})();

/**
 * Ensure user has a unique ID for tracking feedback
 */
async function ensureUserId() {
  try {
    const result = await chrome.storage.local.get(['userId']);

    if (!result.userId) {
      // Generate a unique user ID
      const userId = 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
      await chrome.storage.local.set({ userId });
      console.log('[TrueSize] Generated new user ID:', userId);
    }
  } catch (error) {
    console.error('[TrueSize] Error ensuring user ID:', error);
  }
}

/**
 * Get user ID from storage
 */
async function getUserId() {
  try {
    const result = await chrome.storage.local.get(['userId']);
    return result.userId || null;
  } catch (error) {
    console.error('[TrueSize] Error getting user ID:', error);
    return null;
  }
}

/**
 * Detect if current page is a product page
 */
function isProductPage() {
  const url = window.location.href.toLowerCase();
  const pathname = window.location.pathname.toLowerCase();

  // Check URL patterns
  const productKeywords = [
    '/product',
    '/p/',
    '/item',
    '/buy',
    '/dp/',
    '/pd/',
    '-p-',
    '/products/'
  ];

  const hasProductUrl = productKeywords.some(keyword =>
    url.includes(keyword) || pathname.includes(keyword)
  );

  if (hasProductUrl) return true;

  // Check for common product page elements
  const hasPrice = document.querySelector([
    '[class*="price"]',
    '[id*="price"]',
    '[class*="Price"]',
    '.product-price',
    '#product-price'
  ].join(','));

  const hasAddToCart = document.querySelector([
    'button[class*="cart"]',
    'button[id*="cart"]',
    'button[class*="add-to-bag"]',
    '[class*="addToCart"]'
  ].join(','));

  return !!(hasPrice && hasAddToCart);
}

/**
 * Extract brand and product information from page
 */
function extractPageInfo() {
  const hostname = window.location.hostname;

  // Detect brand from URL
  let brand = null;
  for (const [domain, brandName] of Object.entries(BRAND_MAP)) {
    if (hostname.includes(domain)) {
      brand = brandName;
      break;
    }
  }

  // Fallback: try to extract from page
  if (!brand) {
    const metaBrand = document.querySelector('meta[property="og:site_name"]');
    brand = metaBrand?.content || 'Unknown';
  }

  // Extract product title
  let title = document.querySelector('h1')?.textContent?.trim() ||
              document.querySelector('[class*="product-title"]')?.textContent?.trim() ||
              document.querySelector('[class*="productTitle"]')?.textContent?.trim() ||
              'Product';

  return { brand, title };
}

/**
 * Get user data from Chrome storage
 */
async function getUserData() {
  try {
    const result = await chrome.storage.local.get(['height', 'weight', 'fitPreference', 'userId']);

    if (!result.height || !result.weight) {
      return null;
    }

    return {
      height: result.height,
      weight: result.weight,
      fitPreference: result.fitPreference || 'regular',
      userId: result.userId
    };
  } catch (error) {
    console.error('[TrueSize] Error getting user data:', error);
    return null;
  }
}

/**
 * Call backend API to get size recommendation
 */
async function fetchAndShowRecommendation(userData, pageInfo) {
  try {
    const response = await fetch(API_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        height: userData.height,
        weight: userData.weight,
        brand: pageInfo.brand,
        fit_preference: userData.fitPreference,
        user_id: userData.userId  // Include user_id for personalization
      })
    });

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    const recommendation = await response.json();

    // Store current recommendation for feedback
    currentRecommendation = {
      ...recommendation,
      brand: pageInfo.brand,
      userId: userData.userId
    };

    showOverlay(recommendation, pageInfo.brand);

  } catch (error) {
    console.error('[TrueSize] Error fetching recommendation:', error);
    showError('Could not connect to recommendation service. Make sure the backend is running.');
  }
}

/**
 * Show recommendation overlay on page
 */
function showOverlay(recommendation, brand) {
  // Remove existing overlay if any
  const existing = document.getElementById(OVERLAY_ID);
  if (existing) {
    existing.remove();
  }

  // Create overlay element
  const overlay = document.createElement('div');
  overlay.id = OVERLAY_ID;
  overlay.innerHTML = `
    <div class="truesize-header">
      <span class="truesize-icon">🎯</span>
      <span class="truesize-title">Perfect Fit</span>
      <button class="truesize-close" id="truesize-close-btn">&times;</button>
    </div>
    <div class="truesize-content">
      <div class="truesize-size">
        <span class="truesize-label">Your Size:</span>
        <span class="truesize-value">${recommendation.recommended_size}</span>
      </div>
      <div class="truesize-confidence">
        <span class="truesize-label">Confidence:</span>
        <div class="truesize-confidence-bar">
          <div class="truesize-confidence-fill" style="width: ${recommendation.confidence * 100}%"></div>
        </div>
        <span class="truesize-confidence-text">${Math.round(recommendation.confidence * 100)}%</span>
      </div>
      <div class="truesize-reason">
        ✓ ${recommendation.reason}
      </div>

      <!-- NEW: Feedback Buttons -->
      <div class="truesize-feedback">
        <div class="truesize-feedback-header">Did this size fit well?</div>
        <div class="truesize-feedback-buttons">
          <button class="truesize-feedback-btn" data-feedback="tight">
            <span class="feedback-emoji">😣</span>
            <span class="feedback-text">Too Tight</span>
          </button>
          <button class="truesize-feedback-btn" data-feedback="perfect">
            <span class="feedback-emoji">👍</span>
            <span class="feedback-text">Perfect</span>
          </button>
          <button class="truesize-feedback-btn" data-feedback="loose">
            <span class="feedback-emoji">😐</span>
            <span class="feedback-text">Too Loose</span>
          </button>
        </div>
      </div>

      <!-- Feedback confirmation (hidden initially) -->
      <div id="truesize-feedback-confirmation" class="truesize-feedback-confirmation" style="display: none;">
        <span class="confirmation-icon">✅</span>
        <span class="confirmation-text">Thanks! We'll improve your fit next time.</span>
      </div>
    </div>
  `;

  document.body.appendChild(overlay);

  // Add close button handler
  document.getElementById('truesize-close-btn').addEventListener('click', () => {
    overlay.remove();
  });

  // Add feedback button handlers
  const feedbackButtons = overlay.querySelectorAll('.truesize-feedback-btn');
  feedbackButtons.forEach(button => {
    button.addEventListener('click', () => handleFeedbackClick(button));
  });

  // Auto-hide after 30 seconds (increased from 15 to give time for feedback)
  setTimeout(() => {
    if (document.getElementById(OVERLAY_ID)) {
      overlay.style.animation = 'truesizeFadeOut 0.3s ease-out';
      setTimeout(() => overlay.remove(), 300);
    }
  }, 30000);
}

/**
 * Handle feedback button click
 */
async function handleFeedbackClick(button) {
  const fitResult = button.getAttribute('data-feedback');

  if (!currentRecommendation) {
    console.error('[TrueSize] No recommendation to provide feedback for');
    return;
  }

  // Disable all feedback buttons
  const allButtons = document.querySelectorAll('.truesize-feedback-btn');
  allButtons.forEach(btn => {
    btn.disabled = true;
    btn.style.opacity = '0.5';
  });

  // Highlight selected button
  button.style.opacity = '1';
  button.style.transform = 'scale(1.05)';

  try {
    // Send feedback to backend
    const response = await fetch(FEEDBACK_API_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        user_id: currentRecommendation.userId,
        brand: currentRecommendation.brand,
        category: 'clothing',
        recommended_size: currentRecommendation.recommended_size,
        fit_result: fitResult
      })
    });

    if (!response.ok) {
      throw new Error(`Feedback API error: ${response.status}`);
    }

    const result = await response.json();
    console.log('[TrueSize] Feedback submitted successfully:', result);

    // Show confirmation message
    const feedbackSection = document.querySelector('.truesize-feedback');
    const confirmationSection = document.getElementById('truesize-feedback-confirmation');

    if (feedbackSection && confirmationSection) {
      feedbackSection.style.display = 'none';
      confirmationSection.style.display = 'flex';

      // Auto-hide overlay after showing confirmation
      setTimeout(() => {
        const overlay = document.getElementById(OVERLAY_ID);
        if (overlay) {
          overlay.style.animation = 'truesizeFadeOut 0.3s ease-out';
          setTimeout(() => overlay.remove(), 300);
        }
      }, 3000);
    }

  } catch (error) {
    console.error('[TrueSize] Error submitting feedback:', error);

    // Re-enable buttons on error
    allButtons.forEach(btn => {
      btn.disabled = false;
      btn.style.opacity = '1';
    });

    alert('Failed to submit feedback. Please try again.');
  }
}

/**
 * Show setup prompt if user hasn't configured measurements
 */
function showSetupPrompt() {
  const existing = document.getElementById(OVERLAY_ID);
  if (existing) return;

  const overlay = document.createElement('div');
  overlay.id = OVERLAY_ID;
  overlay.innerHTML = `
    <div class="truesize-header">
      <span class="truesize-icon">👋</span>
      <span class="truesize-title">Welcome to TrueSize</span>
      <button class="truesize-close" id="truesize-close-btn">&times;</button>
    </div>
    <div class="truesize-content">
      <p style="margin: 0 0 12px 0; color: #666; font-size: 14px;">
        Set up your measurements to get personalized size recommendations!
      </p>
      <button class="truesize-setup-btn" id="truesize-setup-btn">
        Open Settings
      </button>
    </div>
  `;

  document.body.appendChild(overlay);

  // Close button
  document.getElementById('truesize-close-btn').addEventListener('click', () => {
    overlay.remove();
  });

  // Setup button - opens extension popup
  document.getElementById('truesize-setup-btn').addEventListener('click', () => {
    alert('Click the TrueSize extension icon in your browser toolbar to set up your measurements!');
  });
}

/**
 * Show error message
 */
function showError(message) {
  const existing = document.getElementById(OVERLAY_ID);
  if (existing) return;

  const overlay = document.createElement('div');
  overlay.id = OVERLAY_ID;
  overlay.innerHTML = `
    <div class="truesize-header" style="background: #f44336;">
      <span class="truesize-icon">⚠️</span>
      <span class="truesize-title">Error</span>
      <button class="truesize-close" id="truesize-close-btn">&times;</button>
    </div>
    <div class="truesize-content">
      <p style="margin: 0; color: #666; font-size: 13px;">${message}</p>
    </div>
  `;

  document.body.appendChild(overlay);

  document.getElementById('truesize-close-btn').addEventListener('click', () => {
    overlay.remove();
  });

  // Auto-hide errors after 5 seconds
  setTimeout(() => overlay.remove(), 5000);
}

// Listen for messages from popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'userDataUpdated') {
    // Reload recommendations with new data
    const existing = document.getElementById(OVERLAY_ID);
    if (existing) {
      existing.remove();
    }
    init();
  }
});
