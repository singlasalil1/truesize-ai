#!/usr/bin/env python3
"""
Myntra Direct Scraper - Uses curated product URLs instead of auto-discovery.

This approach is more reliable than auto-discovery because:
1. Avoids brand discovery issues
2. Directly targets products with size charts
3. Bypasses Myntra's complex page structure
4. Works even with anti-bot protection

Usage:
    python3 myntra_direct_scrape.py
"""
from app.scrapers.myntra_scraper import MyntraScraper
from app.database import SessionLocal
from app.scraper_service import ScraperService


# Curated list of Myntra products with size charts
# You can find these by browsing Myntra and copying product URLs
MYNTRA_PRODUCTS = [
    # Men's T-Shirts
    {
        'url': 'https://www.myntra.com/tshirts/hrx-by-hrithik-roshan/hrx-by-hrithik-roshan-men-black-printed-round-neck-pure-cotton-t-shirt/10339990/buy',
        'brand': 'HRX',
        'category': 'tops',
        'product_type': 't-shirt',
        'gender': 'male',
        'region': 'IN'
    },
    {
        'url': 'https://www.myntra.com/tshirts/roadster/roadster-men-navy-blue-printed-round-neck-pure-cotton-t-shirt/11101110/buy',
        'brand': 'Roadster',
        'category': 'tops',
        'product_type': 't-shirt',
        'gender': 'male',
        'region': 'IN'
    },
    {
        'url': 'https://www.myntra.com/tshirts/highlander/highlander-men-green-typography-printed-pure-cotton-t-shirt/11464638/buy',
        'brand': 'Highlander',
        'category': 'tops',
        'product_type': 't-shirt',
        'gender': 'male',
        'region': 'IN'
    },

    # Men's Jeans/Bottoms
    {
        'url': 'https://www.myntra.com/jeans/levis/levis-men-511-slim-fit-mid-rise-clean-look-stretchable-jeans/1376577/buy',
        'brand': 'Levis',
        'category': 'bottoms',
        'product_type': 'jeans',
        'gender': 'male',
        'region': 'IN'
    },
    {
        'url': 'https://www.myntra.com/jeans/roadster/roadster-men-blue-slim-fit-mid-rise-clean-look-stretchable-jeans/2494441/buy',
        'brand': 'Roadster',
        'category': 'bottoms',
        'product_type': 'jeans',
        'gender': 'male',
        'region': 'IN'
    },

    # Women's Tops
    {
        'url': 'https://www.myntra.com/tshirts/roadster/roadster-women-black-printed-round-neck-t-shirt/2494461/buy',
        'brand': 'Roadster',
        'category': 'tops',
        'product_type': 't-shirt',
        'gender': 'female',
        'region': 'IN'
    },

    # Add more products here as you find them
]


def scrape_myntra_direct(save_to_db: bool = True):
    """
    Scrape Myntra using direct product URLs.

    This is more reliable than auto-discovery.
    """
    print("=" * 70)
    print("MYNTRA DIRECT SCRAPER")
    print("=" * 70)
    print()
    print(f"Products to scrape: {len(MYNTRA_PRODUCTS)}")
    print()

    # Create scraper with direct URLs
    scraper = MyntraScraper(
        brand_name="Myntra",
        test_urls=MYNTRA_PRODUCTS
    )

    print("🚀 Starting scraping...")
    print("⏳ This may take a few minutes (browser will open)...")
    print()

    try:
        # Run scraper
        results = scraper.scrape()

        print()
        print("=" * 70)
        print("✅ SCRAPING COMPLETE!")
        print("=" * 70)
        print()
        print(f"📊 Results:")
        print(f"   Total size chart entries: {len(results)}")

        # Show brands and categories
        brands = set(entry['brand'] for entry in results)
        categories = set(entry['category'] for entry in results)

        print(f"   Unique brands: {len(brands)}")
        print(f"   Brands: {', '.join(sorted(brands))}")
        print(f"   Categories: {', '.join(sorted(categories))}")

        # Show sample data
        if results:
            print()
            print("📋 Sample entries:")
            for i, entry in enumerate(results[:5], 1):
                print(f"\n   {i}. {entry['brand']} - Size {entry['size']} ({entry['category']})")
                if entry.get('chest_cm'):
                    print(f"      Chest: {entry['chest_cm']} cm")
                if entry.get('waist_cm'):
                    print(f"      Waist: {entry['waist_cm']} cm")
                if entry.get('inseam_cm'):
                    print(f"      Inseam: {entry['inseam_cm']} cm")

        # Save to database
        if save_to_db and results:
            print()
            print("=" * 70)
            print("💾 SAVING TO DATABASE")
            print("=" * 70)
            print()

            db = SessionLocal()
            try:
                service = ScraperService(db)

                # Group by brand and save
                brands_saved = {}
                for brand in brands:
                    brand_results = [r for r in results if r['brand'] == brand]
                    saved = service._update_database(brand, brand_results)
                    brands_saved[brand] = saved
                    print(f"   ✓ {brand}: {saved} entries")

                total_saved = sum(brands_saved.values())
                print()
                print(f"✅ Total entries saved: {total_saved}")

                # Show database stats
                stats = service.get_scraping_stats()
                print()
                print("📊 Database stats:")
                print(f"   Total brands in DB: {stats['total_brands']}")
                print(f"   Total entries in DB: {stats['total_entries']}")

            finally:
                db.close()

        print()
        print("=" * 70)
        print("🎉 SUCCESS!")
        print("=" * 70)
        print()
        if save_to_db:
            print("View results at: http://localhost:8000/dashboard")
            print("(Start server with: uvicorn app.main:app --reload)")

        return results

    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ERROR")
        print("=" * 70)
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return None


def add_more_products():
    """
    Instructions for adding more products to scrape.
    """
    print()
    print("=" * 70)
    print("HOW TO ADD MORE PRODUCTS")
    print("=" * 70)
    print()
    print("1. Go to https://www.myntra.com")
    print("2. Browse for products (t-shirts, jeans, etc.)")
    print("3. Click on a product")
    print("4. Check if it has a 'SIZE CHART' button")
    print("5. Copy the product URL")
    print("6. Add it to MYNTRA_PRODUCTS list in this file")
    print()
    print("Example:")
    print("""
    {
        'url': 'https://www.myntra.com/..../buy',
        'brand': 'Nike',
        'category': 'tops',
        'product_type': 't-shirt',
        'gender': 'male',
        'region': 'IN'
    }
    """)
    print()
    print("Categories:")
    print("  - tops (t-shirts, shirts, polos)")
    print("  - bottoms (jeans, pants, trousers)")
    print("  - dresses (dresses, gowns)")
    print()


if __name__ == "__main__":
    import sys

    if '--help' in sys.argv or '-h' in sys.argv:
        add_more_products()
        sys.exit(0)

    if '--no-save' in sys.argv:
        scrape_myntra_direct(save_to_db=False)
    else:
        scrape_myntra_direct(save_to_db=True)
