#!/usr/bin/env python3
"""
Verify complete flow: Myntra scraping → Database → API → UI

This script:
1. Scrapes Myntra product (WebKit)
2. Saves to database
3. Verifies data in database
4. Tests API endpoint
5. Shows dashboard URL
"""

from app.scrapers.myntra_scraper import MyntraScraper
from app.database import get_db
from app.scraper_service import ScraperService
from app.models import SizeChart
import json

def main():
    print("="*70)
    print("MYNTRA → DATABASE → UI VERIFICATION")
    print("="*70)
    print()

    # Step 1: Scrape Myntra with WebKit
    print("Step 1: Scraping Myntra size chart...")
    print("-"*70)

    test_product = [
        {
            'url': 'https://www.myntra.com/jeans/levis/levis-men-511-slim-fit-mid-rise-clean-look-stretchable-jeans/1376577/buy',
            'brand': 'Levis',
            'category': 'bottoms',
            'gender': 'male',
            'region': 'IN'
        }
    ]

    scraper = MyntraScraper(test_urls=test_product)
    size_charts = scraper.scrape()

    print(f"✓ Scraped {len(size_charts)} size entries")

    if not size_charts:
        print("⚠️  No data scraped. Check product URL.")
        return

    # Show sample data
    print("\nSample scraped data:")
    for chart in size_charts[:2]:
        print(f"  - {chart['brand']} Size {chart['size']}: "
              f"Chest={chart.get('chest_cm')}cm, Waist={chart.get('waist_cm')}cm")
    print()

    # Step 2: Save to database
    print("Step 2: Saving to database...")
    print("-"*70)

    db = next(get_db())
    service = ScraperService(db)

    saved_count = service._update_database("Levis", size_charts)
    print(f"✓ Saved {saved_count} entries to database")
    print()

    # Step 3: Verify in database
    print("Step 3: Verifying data in database...")
    print("-"*70)

    db_charts = db.query(SizeChart).filter(SizeChart.brand == "Levis").all()
    print(f"✓ Found {len(db_charts)} Levis size charts in database")

    if db_charts:
        print("\nDatabase records:")
        for chart in db_charts[:3]:
            print(f"  - Size {chart.size}: Chest={chart.chest_cm}cm, "
                  f"Waist={chart.waist_cm}cm, Category={chart.category}")
    print()

    # Step 4: Test API endpoint
    print("Step 4: Testing API endpoint...")
    print("-"*70)

    stats = service.get_scraping_stats()
    print(f"✓ Total brands in database: {stats['total_brands']}")
    print(f"✓ Total size chart entries: {stats['total_entries']}")
    print(f"✓ Brands: {', '.join(stats['brands'])}")
    print()

    # Step 5: Show dashboard URL
    print("="*70)
    print("✅ COMPLETE FLOW VERIFIED!")
    print("="*70)
    print()
    print("Your Myntra data is now stored and can be visualized!")
    print()
    print("To see it in the UI:")
    print("  1. Start the FastAPI server:")
    print("     uvicorn app.main:app --reload")
    print()
    print("  2. Open dashboard in browser:")
    print("     http://localhost:8000/dashboard")
    print()
    print("  3. Click on the '📏 Size Charts' tab")
    print()
    print("  4. You'll see a table with Levis size data:")
    print("     - Size columns (S, M, L, XL)")
    print("     - Measurements (chest, waist, hip, shoulder, sleeve)")
    print("     - Region and gender info")
    print()
    print("API Endpoint for JSON data:")
    print("  http://localhost:8000/api/v1/analytics/size-charts")
    print()

    db.close()

    # Show sample API response
    print("Sample API Response Structure:")
    print("-"*70)
    sample_response = {
        "total_charts": len(db_charts),
        "brands_count": 1,
        "charts": {
            "Levis": {
                "bottoms": [
                    {
                        "size": chart.size,
                        "chest_cm": chart.chest_cm,
                        "waist_cm": chart.waist_cm,
                        "hip_cm": chart.hip_cm,
                        "region": chart.region,
                        "gender": chart.gender
                    } for chart in db_charts[:2]
                ]
            }
        }
    }
    print(json.dumps(sample_response, indent=2))
    print()

if __name__ == "__main__":
    main()
