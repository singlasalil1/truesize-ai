# Myntra Scraper - How to Use Automatic Link Discovery

## 🎯 Overview

The Myntra scraper has **2 modes**:

| Mode | What it does | When to use |
|------|--------------|-------------|
| **Automatic Discovery** | Discovers brands and products automatically | Production use, scraping multiple brands |
| **Manual URLs** | Uses URLs you provide | Testing, scraping specific products |

---

## ✅ Mode 1: Automatic Discovery (RECOMMENDED)

### How it works:

```
1. Browse category pages
   ├─ men-tshirts
   ├─ women-tops
   ├─ men-jeans
   └─ women-dresses

2. Discover brands from listings
   ├─ Nike
   ├─ Levis
   ├─ H&M
   └─ ...

3. For each brand, find product URLs
   ├─ Nike → 2-3 product URLs
   ├─ Levis → 2-3 product URLs
   └─ ...

4. Extract size charts from products
   └─ Save to database
```

### Run it:

```bash
# Simple - discover 5 brands, 2 products each
python3 run_myntra_auto_discovery.py

# Custom - discover 10 brands, 3 products each
python3 run_myntra_auto_discovery.py 10 3
```

### Code example:

```python
from app.scrapers.myntra_scraper import MyntraScraper

# Create scraper WITHOUT test_urls
scraper = MyntraScraper(
    brand_name="Myntra",
    max_brands=5,              # Discover up to 5 brands
    products_per_brand=2       # Check 2 products per brand
)

# Run - it discovers everything automatically!
results = scraper.scrape()

print(f"Found {len(results)} size chart entries")
```

**Categories it explores:**
- `men-tshirts` → discovers men's apparel brands
- `women-tops` → discovers women's apparel brands
- `men-jeans` → discovers denim brands
- `women-dresses` → discovers dress brands

**Brands are discovered automatically** from product listings on these pages!

---

## 🧪 Mode 2: Manual URLs (For Testing)

### How it works:

```
1. You provide specific product URLs
2. Scraper goes directly to those URLs
3. Extracts size charts
4. Done
```

### Run it:

```bash
python3 test_myntra_with_urls.py
```

### Code example:

```python
from app.scrapers.myntra_scraper import MyntraScraper

# Create scraper WITH test_urls
scraper = MyntraScraper(
    test_urls=[
        {
            'url': 'https://www.myntra.com/tshirts/nike/...',
            'brand': 'Nike',
            'category': 'tops',
            'gender': 'male',
            'region': 'IN'
        }
    ]
)

# Run - uses only the URLs you provided
results = scraper.scrape()
```

**Use when:**
- Testing specific products
- You already know which products have size charts
- Quick testing without full discovery

---

## 📊 Comparison

### Automatic Discovery ✅

**Pros:**
- ✅ No manual work - finds brands and products automatically
- ✅ Discovers new brands you didn't know about
- ✅ Scalable - can scrape hundreds of products
- ✅ Production-ready

**Cons:**
- ⏱️ Takes longer (needs to browse category pages first)
- 🤖 Subject to anti-bot detection (but we use WebKit/Safari to bypass)

**Example output:**
```
Discovered brands: ['H&M', 'Levis', 'Nike', 'Puma', 'Roadster']
Total products scraped: 10
Total size entries: 52
```

---

### Manual URLs 🧪

**Pros:**
- ⚡ Fast - goes directly to products
- 🎯 Precise - scrape exactly what you want
- 🧪 Good for testing

**Cons:**
- 📝 Requires manual URL collection
- 🔄 Not scalable for many brands
- 👆 You need to find products with size charts yourself

**Example output:**
```
Using 3 test URLs (skipping brand discovery)
Total size entries: 12
```

---

## 🚀 Quick Start

### Step 1: Run automatic discovery

```bash
python3 run_myntra_auto_discovery.py
```

**What happens:**
```
1. Browser opens (Safari/WebKit)
2. Visits category pages (men-tshirts, women-tops, etc.)
3. Discovers brands from product listings
4. Finds product URLs for each brand
5. Extracts size charts
6. Saves to database
```

### Step 2: View results

```bash
# Start server
uvicorn app.main:app --reload

# Open browser
# http://localhost:8000/dashboard
# Click "Size Charts" tab
```

---

## 🔧 Customize Discovery

Edit the scraper to change which categories to explore:

```python
# In app/scrapers/myntra_scraper.py, line 364-369

categories = [
    ("men-tshirts", "tops", "male"),
    ("women-tops", "tops", "female"),
    ("men-jeans", "bottoms", "male"),
    ("women-dresses", "dresses", "female"),
    # Add more categories:
    ("men-shirts", "tops", "male"),
    ("women-jeans", "bottoms", "female"),
]
```

**Available Myntra categories:**
- `men-tshirts`
- `men-shirts`
- `men-jeans`
- `men-trousers`
- `women-tops`
- `women-tshirts`
- `women-jeans`
- `women-dresses`
- `women-skirts`

---

## 🎛️ Configuration Options

When creating the scraper:

```python
scraper = MyntraScraper(
    brand_name="Myntra",           # Database brand name
    max_brands=10,                 # Max brands to discover (default: 10)
    products_per_brand=3,          # Products to check per brand (default: 3)
    test_urls=None                 # None = auto-discovery, List = manual mode
)
```

**Recommended settings:**

| Scenario | max_brands | products_per_brand |
|----------|------------|-------------------|
| Quick test | 3 | 1 |
| Normal scraping | 5-10 | 2-3 |
| Full scraping | 20+ | 3-5 |

---

## ⚙️ How Brand Discovery Works

The scraper uses this strategy:

### Step 1: Load category page
```
https://www.myntra.com/men-tshirts
```

### Step 2: Find product cards
```html
<div class="product-base">
  <h3 class="product-brand">Nike</h3>
  <a href="/tshirts/nike/nike-men-solid-t-shirt/12345/buy">...</a>
</div>
```

### Step 3: Extract brand names
```python
brands = ["Nike", "Adidas", "Puma", "H&M", ...]
```

### Step 4: For each brand, find products
```
https://www.myntra.com/nike?f=Brand:Nike
```

### Step 5: Extract product URLs
```python
product_urls = [
    "https://www.myntra.com/tshirts/nike/.../buy",
    "https://www.myntra.com/tshirts/nike/.../buy",
]
```

### Step 6: Visit each product and extract size chart
```python
for url in product_urls:
    size_chart = extract_size_chart(url)
```

---

## 🐛 Troubleshooting

### "No brands discovered"

**Possible causes:**
- Anti-bot detection blocking access
- Myntra changed their HTML structure
- Network issues

**Solutions:**
1. Check that browser opens and loads pages
2. Try with fewer brands: `max_brands=2`
3. Check if Myntra is accessible in your region
4. Use manual URLs as fallback

### "Browser closes immediately"

**Solution:**
- The scraper uses WebKit (Safari) to bypass anti-bot protection
- If it fails, it should fall back to Chromium
- Check `app/scrapers/myntra_scraper.py` line 54-78

### "No size charts found"

**Possible causes:**
- Products don't have size charts
- Size chart button selector changed

**Solution:**
- Test with manual URLs first
- Check if product pages actually have "SIZE CHART" button
- Update selectors in `extract_size_chart_with_playwright()`

---

## 📖 Summary

| Task | Command |
|------|---------|
| **Automatic discovery** | `python3 run_myntra_auto_discovery.py` |
| **Manual URLs (testing)** | `python3 test_myntra_with_urls.py` |
| **View results** | `uvicorn app.main:app --reload` → http://localhost:8000/dashboard |
| **Check database** | `python3 scraper_cli.py stats` |

**Recommendation:** Use automatic discovery for production scraping! 🚀
