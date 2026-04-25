// Configuration
const API_URL = 'http://localhost:8000/recommend-size';
const FEEDBACK_API_URL = 'http://localhost:8000/api/v1/feedback';
const INTERACTIONS_API_URL = 'http://localhost:8000/api/v1/interactions';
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

  // Set up size selection tracking
  setupSizeSelectionTracking();
})();

/**
 * Set up listeners to track when users select sizes on the product page
 */
function setupSizeSelectionTracking() {
  // Common selectors for size buttons across different e-commerce sites
  const sizeSelectors = [
    'button[class*="size"]',
    'button[class*="Size"]',
    'div[class*="size"]',
    'li[class*="size"]',
    'span[class*="size"]',
    'a[class*="size"]',
    '[data-size]',
    '[data-option-value]',
    '.product-size',
    '.size-option',
    '.size-selector'
  ].join(', ');

  // Add click listeners to size elements
  document.addEventListener('click', (event) => {
    const target = event.target;

    // Check if clicked element or its parent is a size selector
    const sizeElement = target.closest(sizeSelectors);

    if (sizeElement) {
      // Try to extract the size from various attributes
      const size = extractSizeFromElement(sizeElement);

      if (size && currentRecommendation) {
        console.log('[TrueSize] User selected size:', size);
        trackInteraction('size_selected', size);
      }
    }
  }, true); // Use capture phase to catch events early

  console.log('[TrueSize] Size selection tracking enabled');
}

/**
 * Extract size value from a DOM element
 */
function extractSizeFromElement(element) {
  // Try various attributes and properties
  const size =
    element.getAttribute('data-size') ||
    element.getAttribute('data-option-value') ||
    element.getAttribute('aria-label') ||
    element.getAttribute('title') ||
    element.textContent?.trim();

  if (!size) return null;

  // Clean up the size string
  const cleaned = size.trim().toUpperCase();

  // Check if it looks like a size (XS, S, M, L, XL, XXL, or numeric sizes)
  const sizePattern = /^(XXS|XS|S|M|L|XL|XXL|XXXL|\d+[A-Z]?|\d+\/\d+)$/i;

  if (sizePattern.test(cleaned)) {
    return cleaned;
  }

  // Try to extract size from longer strings like "Size: M" or "Select M"
  const match = cleaned.match(/\b(XXS|XS|S|M|L|XL|XXL|XXXL)\b/i);
  if (match) {
    return match[1].toUpperCase();
  }

  return null;
}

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
 * Track user interaction with product recommendation
 */
async function trackInteraction(interactionType, selectedSize = null) {
  if (!currentRecommendation) {
    console.log('[TrueSize] No recommendation to track');
    return;
  }

  try {
    const pageInfo = extractPageInfo();

    await fetch(INTERACTIONS_API_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        user_id: currentRecommendation.userId,
        brand: currentRecommendation.brand,
        product_url: window.location.href,
        product_title: pageInfo.title,
        interaction_type: interactionType,
        recommended_size: currentRecommendation.recommended_size,
        selected_size: selectedSize
      })
    });

    console.log(`[TrueSize] Tracked interaction: ${interactionType}`);
  } catch (error) {
    console.error('[TrueSize] Error tracking interaction:', error);
    // Don't block user experience if tracking fails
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
    </div>
  `;

  document.body.appendChild(overlay);

  // Track that user viewed the recommendation
  trackInteraction('viewed');

  // Add close button handler
  document.getElementById('truesize-close-btn').addEventListener('click', () => {
    overlay.remove();
  });

  // Auto-hide after 15 seconds
  setTimeout(() => {
    if (document.getElementById(OVERLAY_ID)) {
      overlay.style.animation = 'truesizeFadeOut 0.3s ease-out';
      setTimeout(() => overlay.remove(), 300);
    }
  }, 15000);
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
