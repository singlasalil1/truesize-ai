"""
Test script for Myntra scraper.

This script tests the basic functionality of the Myntra scraper
without running a full scrape (which would take a long time).
"""
import sys
from app.scrapers.myntra_scraper import MyntraScraper

def test_scraper_import():
    """Test that scraper can be imported."""
    print("✓ MyntraScraper imported successfully")

def test_scraper_init():
    """Test scraper initialization."""
    scraper = MyntraScraper(max_brands=2, products_per_brand=1)
    print(f"✓ MyntraScraper initialized")
    print(f"  - Max brands: {scraper.max_brands}")
    print(f"  - Products per brand: {scraper.products_per_brand}")
    print(f"  - Brand name: {scraper.brand_name}")
    return scraper

def test_browser_init(scraper):
    """Test browser initialization."""
    try:
        scraper._init_browser()
        print("✓ Playwright browser initialized")
        scraper._close_browser()
        print("✓ Playwright browser closed")
        return True
    except Exception as e:
        print(f"✗ Browser initialization failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("Testing Myntra Scraper")
    print("=" * 60)
    print()

    # Test 1: Import
    test_scraper_import()

    # Test 2: Initialize scraper
    scraper = test_scraper_init()
    print()

    # Test 3: Browser initialization
    print("Testing browser initialization (this may take a moment)...")
    success = test_browser_init(scraper)
    print()

    if success:
        print("=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)
        print()
        print("To run a full scrape, use:")
        print("  python scraper_cli.py scrape --brand Myntra")
        print()
        print("Note: Full scrape will take several minutes and will")
        print("discover brands and extract size charts automatically.")
    else:
        print("=" * 60)
        print("Some tests failed ✗")
        print("=" * 60)
        sys.exit(1)
