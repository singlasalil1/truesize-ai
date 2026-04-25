# Myntra Scraper Guide

## Overview

The Myntra scraper automatically discovers unique brands from Myntra's catalog and extracts their size charts from product pages. It uses Playwright for browser automation to handle JavaScript rendering and bypass anti-bot protection.

## Features

- **Automatic Brand Discovery**: Browses Myntra categories to find unique brands
- **Size Chart Extraction**: Extracts detailed size measurements from product pages
- **Playwright Integration**: Uses real browser automation for reliable scraping
- **Configurable**: Set limits on brands and products to scrape
- **Multi-Category Support**: Searches across different product categories (tops, bottoms, dresses, etc.)

## Installation

1. Install Playwright:
```bash
pip3 install playwright==1.40.0
```

2. Install Playwright browsers:
```bash
python3 -m playwright install chromium
```

## Usage

### Quick Test (Recommended First)

Test the scraper without saving to database:
```bash
python3 test_myntra_scraper.py
```

### Full Scrape

Scrape Myntra brands and save to database:
```bash
python scraper_cli.py scrape --brand Myntra
```

### Custom Configuration

Modify the scraper initialization in `app/scraper_service.py`:

```python
'Myntra': MyntraScraper(
    max_brands=10,        # Maximum number of brands to discover
    products_per_brand=3  # Number of products to check per brand
)
```

## How It Works

### 1. Brand Discovery
- Navigates to Myntra category pages (e.g., men-tshirts, women-tops)
- Scrolls to load more products
- Extracts unique brand names from product cards
- Limits discovery to `max_brands` brands

### 2. Product Finding
- For each discovered brand, searches for their products
- Finds product URLs with size charts
- Limits to `products_per_brand` per brand

### 3. Size Chart Extraction
- Opens each product page with Playwright
- Clicks the "SIZE CHART" button to reveal the chart
- Parses the size chart table
- Extracts measurements (chest, waist, hip, shoulder, etc.)
- Normalizes sizes to standard labels (XS, S, M, L, XL, XXL)
- Saves data with brand, category, gender, and region metadata

## Categories Scraped

By default, the scraper explores these categories:
- **Men's T-Shirts** (`men-tshirts`) → tops, male
- **Women's Tops** (`women-tops`) → tops, female
- **Men's Jeans** (`men-jeans`) → bottoms, male
- **Women's Dresses** (`women-dresses`) → dresses, female

You can modify the categories in `myntra_scraper.py` → `get_size_chart_urls()` method.

## Configuration Options

### MyntraScraper Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `brand_name` | "Myntra" | Name used in database |
| `max_brands` | 10 | Maximum brands to discover |
| `products_per_brand` | 3 | Products to check per brand |

### Rate Limiting

The scraper includes built-in rate limiting:
- 2-second delay between product page requests (inherited from `BaseScraper`)
- Additional 1-second waits for JavaScript rendering
- Network idle waits for page loads

## Output Format

Size chart entries are saved with this structure:

```python
{
    'brand': 'Nike',           # Discovered brand name
    'category': 'tops',        # Product category
    'size': 'M',              # Normalized size
    'chest_cm': 97,           # Chest measurement in cm
    'waist_cm': 84,           # Waist measurement in cm
    'hip_cm': 100,            # Hip measurement in cm
    'shoulder_cm': 45,        # Shoulder measurement in cm
    'gender': 'male',         # male/female/unisex
    'region': 'IN'            # India (Myntra's region)
}
```

## Troubleshooting

### Playwright Installation Issues

If you encounter issues installing Playwright browsers:
```bash
# Try installing with --force
python3 -m playwright install --force chromium

# Or install all browsers
python3 -m playwright install
```

### Timeout Errors

If scraping times out, increase timeouts in `myntra_scraper.py`:
```python
page.goto(url, wait_until='networkidle', timeout=60000)  # 60 seconds
```

### No Size Charts Found

Some products may not have size charts. The scraper will:
- Log warnings for products without charts
- Continue to the next product
- Only save entries with at least one measurement

### Anti-Bot Detection

If Myntra blocks the scraper:
- The scraper uses realistic browser settings
- Consider adding longer delays between requests
- Try running at different times of day
- Use different category URLs

## Performance

Typical scraping times:
- **10 brands × 3 products** = ~5-10 minutes
- **Per product**: ~10-20 seconds (page load + extraction)
- **Brand discovery**: ~30 seconds per category

## Database Storage

Size charts are stored in the `size_charts` table with automatic deduplication:
- Old entries for the same brand/category are deleted before inserting new data
- Ensures fresh, up-to-date size chart information
- No duplicate entries for the same brand

## CLI Commands

```bash
# Scrape Myntra
python scraper_cli.py scrape --brand Myntra

# Scrape without saving (dry run)
python scraper_cli.py scrape --brand Myntra --no-save

# View database stats
python scraper_cli.py stats

# Scrape all brands (including H&M, Uniqlo, Myntra)
python scraper_cli.py scrape-all
```

## Code Structure

```
app/scrapers/
├── base_scraper.py          # Base class with common utilities
├── myntra_scraper.py        # Myntra-specific implementation
├── hm_scraper.py            # H&M scraper
├── uniqlo_scraper.py        # Uniqlo scraper
└── generic_scraper.py       # Generic fallback scraper

app/scraper_service.py       # Service layer (registration)
scraper_cli.py               # CLI interface
test_myntra_scraper.py       # Test script
```

## Future Enhancements

Potential improvements:
- Add more categories (jackets, shoes, etc.)
- Support for Myntra's API (if available)
- Parallel scraping for faster performance
- Image-based size chart extraction (if charts are images)
- Temporal workflow integration for scheduled scraping

## API Usage (via FastAPI)

If you're running the FastAPI server:

```bash
# Start server
uvicorn app.main:app --reload

# Trigger scrape via API
POST /scrape/{brand}
# Example: POST /scrape/Myntra
```

## Notes

- **Region**: All Myntra data is tagged as region `IN` (India)
- **Measurements**: All measurements are converted to centimeters
- **Size Normalization**: Numeric and EU sizes are converted to standard labels
- **Browser**: Uses headless Chromium (can be changed to headed for debugging)
- **Discovered Brands**: Logged at the end of each scrape run

## Example Output

```
INFO:app.scrapers.myntra_scraper:Starting Myntra scrape (max 10 brands)
INFO:app.scrapers.myntra_scraper:Discovering brands from: https://www.myntra.com/men-tshirts
INFO:app.scrapers.myntra_scraper:Discovered 10 brands from men-tshirts
INFO:app.scrapers.myntra_scraper:Finding products for brand: Nike
INFO:app.scrapers.myntra_scraper:Found 3 products for Nike
INFO:app.scrapers.myntra_scraper:Extracting size chart from: https://www.myntra.com/buy/...
INFO:app.scrapers.myntra_scraper:Extracted 6 size entries from table
INFO:app.scrapers.myntra_scraper:Scraping complete. Total entries: 180
INFO:app.scrapers.myntra_scraper:Discovered brands: ['Adidas', 'H&M', 'Levis', 'Nike', ...]
```
