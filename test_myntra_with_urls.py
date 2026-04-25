"""
Test Myntra scraper with direct product URLs.

This script tests the size chart extraction by providing direct Myntra product URLs,
bypassing the brand discovery phase which may fail due to anti-bot protection.
"""
from app.scrapers.myntra_scraper import MyntraScraper
from app.database import get_db
from app.scraper_service import ScraperService

# Sample Myntra product URLs to test with
# You can replace these with any Myntra product URLs that have size charts
TEST_URLS = [
    {
        'url': 'https://www.myntra.com/tshirts/hrx-by-hrithik-roshan/hrx-by-hrithik-roshan-men-black-printed-round-neck-pure-cotton-t-shirt/10339990/buy',
        'brand': 'HRX',
        'category': 'tops',
        'gender': 'male',
        'region': 'IN'
    },
    {
        'url': 'https://www.myntra.com/shirts/roadster/roadster-men-blue-slim-fit-casual-sustainable-shirt/2494441/buy',
        'brand': 'Roadster',
        'category': 'tops',
        'gender': 'male',
        'region': 'IN'
    },
    {
        'url': 'https://www.myntra.com/jeans/levis/levis-men-511-slim-fit-mid-rise-clean-look-stretchable-jeans/1376577/buy',
        'brand': 'Levis',
        'category': 'bottoms',
        'gender': 'male',
        'region': 'IN'
    }
]


def test_with_direct_urls():
    """Test scraper with direct product URLs."""
    print("=" * 70)
    print("Testing Myntra Scraper with Direct Product URLs")
    print("=" * 70)
    print()

    print(f"Testing with {len(TEST_URLS)} product URLs:")
    for i, url_info in enumerate(TEST_URLS, 1):
        print(f"  {i}. {url_info['brand']} - {url_info['category']}")
    print()

    # Create scraper with test URLs
    scraper = MyntraScraper(
        brand_name="Myntra_Test",
        test_urls=TEST_URLS
    )

    print("Running scraper...")
    print("-" * 70)

    try:
        # Run the scraper
        results = scraper.scrape()

        print()
        print("=" * 70)
        print("Results")
        print("=" * 70)
        print(f"Total size chart entries extracted: {len(results)}")
        print()

        if results:
            print("Sample entries:")
            for i, entry in enumerate(results[:5], 1):
                print(f"\n{i}. Brand: {entry.get('brand')}, "
                      f"Size: {entry.get('size')}, "
                      f"Category: {entry.get('category')}")
                if entry.get('chest_cm'):
                    print(f"   Chest: {entry.get('chest_cm')} cm")
                if entry.get('waist_cm'):
                    print(f"   Waist: {entry.get('waist_cm')} cm")
                if entry.get('hip_cm'):
                    print(f"   Hip: {entry.get('hip_cm')} cm")

            # Show all brands discovered
            brands = set(entry['brand'] for entry in results)
            print(f"\n\nBrands found: {', '.join(sorted(brands))}")

            print()
            print("-" * 70)
            print("SUCCESS! Size charts extracted successfully.")
            print("-" * 70)

        else:
            print("⚠️  No size chart entries found.")
            print("This could mean:")
            print("  - The products don't have size charts")
            print("  - The size chart selectors need updating")
            print("  - Anti-bot protection is blocking access")

    except Exception as e:
        print()
        print("=" * 70)
        print("ERROR")
        print("=" * 70)
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


def test_and_save_to_db():
    """Test scraper and save results to database."""
    print("\n" + "=" * 70)
    print("Testing with Database Save")
    print("=" * 70)
    print()

    # Get database session
    db = next(get_db())

    try:
        # Create service
        service = ScraperService(db)

        # Create scraper with test URLs
        scraper = MyntraScraper(
            brand_name="Myntra",
            test_urls=TEST_URLS
        )

        # Run scraper
        results = scraper.scrape()

        if results:
            # Save to database
            print(f"Saving {len(results)} entries to database...")
            saved_count = service._update_database("Myntra", results)
            print(f"✓ Saved {saved_count} entries to database")

            # Get stats
            stats = service.get_scraping_stats()
            print(f"\nDatabase stats:")
            print(f"  Total brands: {stats['total_brands']}")
            print(f"  Total entries: {stats['total_entries']}")
            print(f"  Brands: {', '.join(stats['brands'])}")

        else:
            print("No results to save.")

    finally:
        db.close()


if __name__ == "__main__":
    # Test 1: Basic scraping
    success = test_with_direct_urls()

    if success:
        # Test 2: Save to database (optional, comment out if not needed)
        response = input("\nDo you want to save results to database? (y/n): ")
        if response.lower() == 'y':
            test_and_save_to_db()

    print("\n" + "=" * 70)
    print("Testing Complete")
    print("=" * 70)
    print()
    print("To use custom URLs, edit the TEST_URLS list in this script.")
    print("To scrape with brand discovery, use: python scraper_cli.py scrape --brand Myntra")
