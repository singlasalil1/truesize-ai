# Myntra HTML Parser - Practical Guide

## Overview

Since Myntra blocks automated scraping, this parser works with **manually saved HTML files**. This is a practical, working solution that extracts size charts from Myntra product pages.

## How It Works

1. **You** manually visit Myntra product pages in your browser
2. **You** save the HTML (with size chart visible)
3. **The parser** automatically extracts all size chart data
4. **The system** saves it to the database

## Step-by-Step Instructions

### Step 1: Save Myntra Product HTML

1. Open a Myntra product page in your browser:
   - Example: https://www.myntra.com/tshirts/hrx-by-hrithik-roshan/hrx-by-hrithik-roshan-men-black-printed-round-neck-pure-cotton-t-shirt/10339990/buy

2. Click the **"SIZE CHART"** button to make the size chart visible

3. Save the complete HTML:
   - **Chrome/Edge**: `Ctrl/Cmd + S` → Save as "Webpage, Complete"
   - **Firefox**: `Ctrl/Cmd + S` → Save as "Web Page, complete"
   - **Safari**: `File` → `Save As` → Format: "Web Archive"

4. Name the file descriptively:
   - Examples: `myntra_hrx_tshirt.html`, `myntra_nike_jeans.html`

### Step 2: Parse the HTML File

#### Option A: Command Line

```bash
python3 app/scrapers/myntra_html_parser.py myntra_hrx_tshirt.html "HRX" tops male IN
```

Arguments:
- `myntra_hrx_tshirt.html` - Path to HTML file
- `"HRX"` - Brand name
- `tops` - Category (tops/bottoms/dresses)
- `male` - Gender (male/female/unisex)
- `IN` - Region (IN for India)

#### Option B: Python Script

```python
from app.scrapers.myntra_html_parser import MyntraHTMLParser

# Create parser
parser = MyntraHTMLParser()

# Parse HTML file
size_charts = parser.parse_html_file(
    file_path="myntra_hrx_tshirt.html",
    brand="HRX",
    category="tops",
    gender="male",
    region="IN"
)

# Print results
print(f"Found {len(size_charts)} size entries")
for entry in size_charts:
    print(f"Size {entry['size']}: Chest={entry.get('chest_cm')}cm, Waist={entry.get('waist_cm')}cm")
```

#### Option C: Parse and Save to Database

```python
from app.scrapers.myntra_html_parser import MyntraHTMLParser
from app.database import get_db
from app.scraper_service import ScraperService

# Parse HTML
parser = MyntraHTMLParser()
size_charts = parser.parse_html_file(
    "myntra_hrx_tshirt.html",
    brand="HRX",
    category="tops",
    gender="male"
)

# Save to database
db = next(get_db())
service = ScraperService(db)
saved_count = service._update_database("HRX", size_charts)

print(f"Saved {saved_count} entries to database")
db.close()
```

### Step 3: Bulk Processing Multiple Files

Create a script to process multiple HTML files at once:

```python
from pathlib import Path
from app.scrapers.myntra_html_parser import MyntraHTMLParser
from app.database import get_db
from app.scraper_service import ScraperService

# Configuration: Map HTML files to brand info
html_files = [
    {"file": "myntra_hrx_tshirt.html", "brand": "HRX", "category": "tops", "gender": "male"},
    {"file": "myntra_nike_jeans.html", "brand": "Nike", "category": "bottoms", "gender": "male"},
    {"file": "myntra_levis_jeans.html", "brand": "Levis", "category": "bottoms", "gender": "male"},
    # Add more files...
]

# Process all files
parser = MyntraHTMLParser()
db = next(get_db())
service = ScraperService(db)

for config in html_files:
    print(f"\nProcessing {config['file']}...")

    # Parse HTML
    charts = parser.parse_html_file(
        file_path=config['file'],
        brand=config['brand'],
        category=config['category'],
        gender=config['gender']
    )

    if charts:
        # Save to database
        saved = service._update_database(config['brand'], charts)
        print(f"✓ Saved {saved} entries for {config['brand']}")
    else:
        print(f"✗ No charts found in {config['file']}")

db.close()
print("\n✓ All files processed!")
```

## Tips for Efficient Collection

### Organize Your HTML Files

Create a folder structure:
```
saved_html/
├── mens/
│   ├── tops/
│   │   ├── hrx_tshirt.html
│   │   ├── nike_tshirt.html
│   │   └── ...
│   └── bottoms/
│       ├── levis_jeans.html
│       └── ...
└── womens/
    ├── tops/
    └── dresses/
```

### Batch Save Multiple Brands

1. Open multiple Myntra products in tabs
2. For each tab:
   - Click "SIZE CHART"
   - Save HTML
3. Use bulk processing script to parse all at once

### Automate Naming

Name files consistently:
- Pattern: `myntra_{brand}_{category}_{id}.html`
- Example: `myntra_hrx_tops_10339990.html`

## What Gets Extracted

The parser automatically extracts:

| Measurement | Description |
|-------------|-------------|
| `size` | Size label (XS, S, M, L, XL, XXL) |
| `chest_cm` | Chest/Bust measurement in cm |
| `waist_cm` | Waist measurement in cm |
| `hip_cm` | Hip measurement in cm |
| `shoulder_cm` | Shoulder width in cm |
| `sleeve_cm` | Sleeve length in cm |
| `inseam_cm` | Inseam/Length in cm |

Plus metadata:
- `brand` - Brand name you provided
- `category` - Category (tops/bottoms/etc)
- `gender` - Gender (male/female/unisex)
- `region` - Region code (IN for India)

## Troubleshooting

### "No size chart entries found"

**Cause:** Size chart wasn't visible when HTML was saved

**Solution:**
1. Open product page again
2. Click "SIZE CHART" button
3. Wait for chart to fully load
4. Save HTML again

### "File not found"

**Cause:** Incorrect file path

**Solution:**
- Use absolute path: `/Users/name/Desktop/file.html`
- Or relative path from project root: `./saved_html/file.html`

### "Could not parse measurement"

**Cause:** Unusual measurement format

**Solution:**
- Check the HTML table manually
- Measurements should be in format: "97 cm" or "97"
- If needed, clean the HTML table manually

### Measurements seem wrong

**Cause:** Incorrect unit detection

**Solution:**
- Parser auto-converts inches to cm
- Values < 50 are assumed to be inches
- Manually verify measurements make sense

## Scaling Up

### For 10-20 Brands

Manual collection is feasible:
- 5-10 minutes per brand
- Total: 1-3 hours
- One-time effort

### For 100+ Brands

Consider:
1. **Hire data collectors**: Give them the instructions above
2. **User-generated content**: Let users submit size charts
3. **Data partnerships**: Buy from data providers
4. **Focus on popular brands**: Prioritize top 20-50 brands

### Keeping Data Fresh

- Revisit quarterly to check for changes
- Set up alerts when users report incorrect sizes
- Prioritize active brands/categories

## Integration with Existing Code

The HTML parser is designed to integrate seamlessly:

```python
# The parser returns the same format as automated scrapers
from app.scrapers.myntra_html_parser import MyntraHTMLParser
from app.scrapers.hm_scraper import HMScraper

# Both return List[Dict] with same structure:
# [{'brand': str, 'category': str, 'size': str, 'chest_cm': int, ...}]

manual_charts = MyntraHTMLParser().parse_html_file("file.html", "Brand")
auto_charts = HMScraper().scrape()

# Both can use same database save method
service._update_database("Brand", manual_charts)
service._update_database("H&M", auto_charts)
```

## Advantages of This Approach

✅ **Actually works** - No anti-bot issues
✅ **Reliable** - Direct HTML parsing, no navigation needed
✅ **Simple** - Easy to understand and execute
✅ **Legal** - You're manually accessing as a user
✅ **Fast parsing** - Once HTML is saved
✅ **Same output** - Compatible with automated scrapers

## Example Workflow

**Goal:** Add size charts for 5 popular Myntra brands

**Time estimate:** 30-60 minutes

1. **Identify brands** (5 min)
   - Example: HRX, Roadster, Nike, Levis, Puma

2. **Collect HTML files** (20-30 min)
   - Find one product per brand
   - Save HTML with size chart visible

3. **Create processing script** (5 min)
   - List all files and brand info
   - Use bulk processing script above

4. **Run parser** (1 min)
   - Extracts all size charts automatically

5. **Verify in database** (5 min)
   - Check that data looks correct
   - Test size recommendations

**Result:** 5 brands with complete size charts in database!

## Next Steps

1. **Test with one file first**
   - Save one Myntra product HTML
   - Parse it to verify the approach works
   - Check results in database

2. **Scale gradually**
   - Add 5 brands per session
   - Build up your database over time

3. **Integrate with your app**
   - Use the size chart data for recommendations
   - Show brand coverage to users

4. **Maintain data quality**
   - Set up user feedback loop
   - Update charts when users report issues

## Summary

| Aspect | Details |
|--------|---------|
| **Method** | Manual HTML save + Automatic parsing |
| **Time** | 5-10 min per brand (one-time) |
| **Difficulty** | Easy |
| **Reliability** | High (no bot detection) |
| **Scalability** | Good for 10-100 brands |
| **Code** | `myntra_html_parser.py` |

This approach is **practical, legal, and working** - perfect for building your size chart database!
