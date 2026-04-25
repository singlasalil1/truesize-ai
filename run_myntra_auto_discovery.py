#!/usr/bin/env python3
"""
Run Myntra scraper with AUTOMATIC link discovery.

This script will:
1. Browse Myntra category pages
2. Discover unique brands automatically
3. Find product URLs for each brand
4. Extract size charts from those products
5. Save to database

No manual URL input needed!
"""
from app.scrapers.myntra_scraper import MyntraScraper
from app.database import SessionLocal
from app.scraper_service import ScraperService
import logging
import time
from typing import Dict, List
from bs4 import BeautifulSoup
from playwright.sync_api import Page

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def extract_size_chart_with_playwright_local(
    scraper: MyntraScraper,
    page: Page,
    product_url: str,
    metadata: Dict
) -> List[Dict]:
    """
    Local copy of Myntra size-chart extraction logic.
    Clicks size chart button and parses table rows into normalized entries.
    """
    size_entries = []
    brand = metadata.get("brand", scraper.brand_name)

    try:
        if page.url != product_url:
            logger.info(f"Navigating to: {product_url}")
            page.goto(product_url, wait_until="domcontentloaded", timeout=30000)
            time.sleep(3)

        # Look for SIZE CHART button - it's near the "select size" area on the left
        size_chart_clicked = False
        logger.info("Looking for SIZE CHART button near 'select size' area...")

        try:
            # Strategy 1: Look for any clickable element with "SIZE CHART" text
            # This covers buttons, links, divs, spans
            size_chart_elements = page.locator("text=/SIZE CHART/i").all()
            logger.info(f"Found {len(size_chart_elements)} elements with 'SIZE CHART' text")

            for elem in size_chart_elements:
                try:
                    # Try to click this element
                    elem.click(timeout=5000)
                    logger.info(f"✅ Clicked SIZE CHART element")
                    size_chart_clicked = True
                    time.sleep(3)  # Wait for modal to appear
                    break
                except Exception as click_err:
                    logger.debug(f"Could not click element: {click_err}")
                    continue

        except Exception as e:
            logger.debug(f"Strategy 1 failed: {e}")

        # Strategy 2: If not found, look near "SELECT SIZE" text
        if not size_chart_clicked:
            try:
                logger.info("Looking for SIZE CHART near 'SELECT SIZE' section...")
                # Find the parent container of "SELECT SIZE"
                select_size_parent = page.locator("text=/SELECT SIZE/i").first.locator("..").first

                # Look for SIZE CHART within this parent or nearby
                nearby_size_chart = select_size_parent.locator("text=/SIZE CHART/i").first
                if nearby_size_chart.count() > 0:
                    nearby_size_chart.click(timeout=5000)
                    logger.info(f"✅ Clicked SIZE CHART near SELECT SIZE")
                    size_chart_clicked = True
                    time.sleep(3)
            except Exception as e:
                logger.debug(f"Strategy 2 failed: {e}")

        if not size_chart_clicked:
            logger.warning(f"⚠️  Could not find SIZE CHART button on {product_url}")
            logger.info("Proceeding without clicking - checking if size chart is already visible...")

        html = page.content()
        soup = BeautifulSoup(html, "html.parser")

        # Extract actual product type from the page
        product_type = metadata.get("product_type")

        # Try to extract product type from page title or breadcrumbs
        if not product_type:
            # Strategy 1: Look for product type in page title
            title = soup.find("h1")
            if title:
                title_text = title.get_text(strip=True).lower()
                # Extract product type from title (e.g., "Men Blue T-Shirt" -> "T-Shirt")
                for ptype in ["t-shirt", "tshirt", "shirt", "jeans", "trousers", "pants", "dress", "top", "jacket", "sweater", "hoodie"]:
                    if ptype in title_text:
                        product_type = ptype.replace("-", " ").title()
                        logger.info(f"Extracted product type from title: {product_type}")
                        break

            # Strategy 2: Look in breadcrumbs
            if not product_type:
                breadcrumbs = soup.find_all(class_=lambda x: x and "breadcrumb" in str(x).lower())
                for breadcrumb in breadcrumbs:
                    bc_text = breadcrumb.get_text(strip=True).lower()
                    for ptype in ["t-shirt", "tshirt", "shirt", "jeans", "trousers", "pants", "dress", "top", "jacket"]:
                        if ptype in bc_text:
                            product_type = ptype.replace("-", " ").title()
                            logger.info(f"Extracted product type from breadcrumbs: {product_type}")
                            break

        # Update metadata with extracted product type
        metadata["product_type"] = product_type

        tables = soup.find_all("table")

        for table in tables:
            headers = [th.get_text(strip=True).lower() for th in table.find_all(["th", "td"])]
            if not any(keyword in " ".join(headers) for keyword in ["size", "chest", "waist", "hip", "shoulder"]):
                continue

            rows = table.find_all("tr")
            header_row = None
            for row in rows:
                cells = row.find_all(["th", "td"])
                if cells and any("size" in cell.get_text(strip=True).lower() for cell in cells):
                    header_row = [cell.get_text(strip=True).lower() for cell in cells]
                    break

            if not header_row:
                continue

            size_idx = next((i for i, h in enumerate(header_row) if "size" in h and "brand" not in h), None)
            chest_idx = next((i for i, h in enumerate(header_row) if "chest" in h or "bust" in h), None)
            waist_idx = next((i for i, h in enumerate(header_row) if "waist" in h), None)
            hip_idx = next((i for i, h in enumerate(header_row) if "hip" in h), None)
            shoulder_idx = next((i for i, h in enumerate(header_row) if "shoulder" in h), None)
            sleeve_idx = next((i for i, h in enumerate(header_row) if "sleeve" in h), None)
            inseam_idx = next((i for i, h in enumerate(header_row) if "inseam" in h), None)
            front_length_idx = next((i for i, h in enumerate(header_row) if "front" in h and "length" in h), None)

            for row in rows:
                cells = row.find_all(["td", "th"])
                if len(cells) <= 1:
                    continue

                cell_texts = [cell.get_text(strip=True) for cell in cells]
                if any("size" in text.lower() for text in cell_texts):
                    continue

                if size_idx is not None and size_idx < len(cell_texts):
                    category = metadata.get("category", "tops")
                    size = scraper.normalize_size(cell_texts[size_idx], category)
                    if not size or len(size) > 10:
                        continue

                    entry = {
                        "brand": brand,
                        "category": metadata.get("category", "tops"),
                        "product_type": metadata.get("product_type"),
                        "size": size,
                        "gender": metadata.get("gender", "unisex"),
                        "region": metadata.get("region", "IN"),
                    }

                    if chest_idx is not None and chest_idx < len(cell_texts):
                        entry["chest_cm"] = scraper.clean_measurement(cell_texts[chest_idx])
                    if waist_idx is not None and waist_idx < len(cell_texts):
                        entry["waist_cm"] = scraper.clean_measurement(cell_texts[waist_idx])
                    if hip_idx is not None and hip_idx < len(cell_texts):
                        entry["hip_cm"] = scraper.clean_measurement(cell_texts[hip_idx])
                    if shoulder_idx is not None and shoulder_idx < len(cell_texts):
                        entry["shoulder_cm"] = scraper.clean_measurement(cell_texts[shoulder_idx])
                    if sleeve_idx is not None and sleeve_idx < len(cell_texts):
                        entry["sleeve_cm"] = scraper.clean_measurement(cell_texts[sleeve_idx])
                    if inseam_idx is not None and inseam_idx < len(cell_texts):
                        entry["inseam_cm"] = scraper.clean_measurement(cell_texts[inseam_idx])
                    if front_length_idx is not None and front_length_idx < len(cell_texts):
                        entry["front_length_cm"] = scraper.clean_measurement(cell_texts[front_length_idx])

                    if any(key.endswith("_cm") for key in entry):
                        size_entries.append(entry)

            if size_entries:
                break

    except Exception as e:
        logger.error(f"Error extracting size chart from {product_url}: {e}")

    return size_entries


def extract_single_product_with_playwright(
    product_url: str,
    brand: str = "Myntra",
    category: str = "tops",
    gender: str = "unisex",
):
    """
    Extract size chart from one product URL using MyntraScraper's
    extract_size_chart_with_playwright() directly.
    """
    scraper = MyntraScraper(
        brand_name=brand,
        max_brands=1,
        products_per_brand=1
    )

    results = []
    context = None
    page = None

    try:
        scraper._init_browser()
        context = scraper._create_context()
        page = scraper._create_stealth_page(context)

        metadata = {
            "brand": brand,
            "category": category,
            "gender": gender,
            "region": "IN",
        }

        results = extract_size_chart_with_playwright_local(scraper, page, product_url, metadata)
        time.sleep(scraper.request_delay)
    finally:
        if page:
            try:
                page.close()
            except Exception:
                pass
        if context:
            try:
                context.close()
            except Exception:
                pass
        scraper._close_browser()

    return results


def run_auto_discovery(
    max_brands: int = 5,
    products_per_brand: int = 2,
    save_to_db: bool = True
):
    """
    Run scraper with automatic brand and product discovery.

    Args:
        max_brands: Maximum number of brands to discover (default: 5)
        products_per_brand: Products to check per brand (default: 2)
        save_to_db: Whether to save results to database (default: True)
    """
    print("=" * 70)
    print("Myntra Scraper - AUTOMATIC DISCOVERY MODE")
    print("=" * 70)
    print()
    print(f"Configuration:")
    print(f"  Max brands to discover: {max_brands}")
    print(f"  Products per brand: {products_per_brand}")
    print(f"  Save to database: {save_to_db}")
    print()
    print("The scraper will:")
    print("  1. Browse category pages (men-tshirts, women-tops, etc.)")
    print("  2. Discover brands automatically")
    print("  3. Click on products directly (no URL extraction)")
    print("  4. Extract size charts from each product")
    print()
    print("=" * 70)
    print()

    # Create scraper WITHOUT test_urls - this enables auto-discovery
    scraper = MyntraScraper(
        brand_name="Myntra",
        max_brands=max_brands,
        products_per_brand=products_per_brand
        # Note: NO test_urls parameter = automatic discovery!
    )

    print("🚀 Starting automatic discovery...")
    print("⏳ This may take a few minutes...")
    print()

    try:
        # Auto-discover brands and click products directly (no URL extraction)
        results = []
        scraper._init_browser()
        items_to_scrape = scraper.get_size_chart_urls()

        try:
            for brand_info in items_to_scrape:
                brand = brand_info["brand"]
                category_slug = brand_info["category_slug"]
                category_type = brand_info["category_type"]
                gender = brand_info["gender"]

                logger.info(f"Scraping {brand} from {category_slug} using direct click approach")

                # Use scrape_brand_directly which clicks products instead of extracting URLs
                entries = scraper.scrape_brand_directly(brand, category_slug)

                if entries:
                    logger.info(f"{brand}: extracted {len(entries)} total entries")
                    results.extend(entries)
                else:
                    logger.info(f"{brand}: no size charts found")

                time.sleep(scraper.request_delay)
        finally:
            scraper._close_browser()

        print()
        print("=" * 70)
        print("✅ SCRAPING COMPLETE!")
        print("=" * 70)
        print()
        print(f"📊 Results:")
        print(f"   Total size chart entries: {len(results)}")

        # Show discovered brands
        brands = set(entry['brand'] for entry in results)
        print(f"   Unique brands found: {len(brands)}")
        print(f"   Brands: {', '.join(sorted(brands))}")

        # Show categories
        categories = set(entry['category'] for entry in results)
        print(f"   Categories: {', '.join(sorted(categories))}")

        # Show sample entries
        if results:
            print()
            print("📋 Sample entries:")
            for i, entry in enumerate(results[:5], 1):
                print(f"\n   {i}. {entry['brand']} - Size {entry['size']} ({entry['category']})")
                if entry.get('chest_cm'):
                    print(f"      Chest: {entry['chest_cm']} cm")
                if entry.get('waist_cm'):
                    print(f"      Waist: {entry['waist_cm']} cm")

        # Save to database
        if save_to_db and results:
            print()
            print("=" * 70)
            print("💾 Saving to database...")
            print("=" * 70)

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

                # Show stats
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


if __name__ == "__main__":
    import sys

    # Parse command line arguments
    max_brands = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    products_per_brand = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    product_url = sys.argv[3] if len(sys.argv) > 3 else None

    print("\nUsage: python run_myntra_auto_discovery.py [max_brands] [products_per_brand] [optional_product_url]")
    print(f"Using: max_brands={max_brands}, products_per_brand={products_per_brand}\n")

    # Optional direct extraction mode for one product URL.
    # Example:
    # python run_myntra_auto_discovery.py 5 2 "https://www.myntra.com/.../buy"
    if product_url:
        single_results = extract_single_product_with_playwright(product_url=product_url)
        if single_results:
            print(f"\n✅ Extracted {len(single_results)} entries from single URL")
        else:
            print("\n⚠️ No size chart found for single URL")
        sys.exit(0)

    # Run with automatic discovery
    results = run_auto_discovery(
        max_brands=max_brands,
        products_per_brand=products_per_brand,
        save_to_db=True
    )

    if results:
        print(f"\n✅ Successfully scraped {len(results)} size chart entries!")
    else:
        print("\n❌ Scraping failed. Check the errors above.")
        sys.exit(1)
