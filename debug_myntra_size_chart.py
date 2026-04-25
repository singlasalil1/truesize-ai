#!/usr/bin/env python3
"""
Debug Myntra Size Chart Clicking

This script helps debug why the size chart button isn't being clicked.
It will:
1. Open a product page
2. Search for all elements containing "size"
3. Show you what it finds
4. Try to click the size chart button
5. Take a screenshot
"""
from playwright.sync_api import sync_playwright
import time


def debug_size_chart():
    """Debug size chart button detection."""

    # Test product URL - replace with any Myntra product
    product_url = "https://www.myntra.com/tshirts/hrx-by-hrithik-roshan/hrx-by-hrithik-roshan-men-black-printed-round-neck-pure-cotton-t-shirt/10339990/buy"

    print("=" * 70)
    print("MYNTRA SIZE CHART DEBUG")
    print("=" * 70)
    print()
    print(f"Product URL: {product_url}")
    print()

    with sync_playwright() as p:
        # Launch browser (NOT headless so you can see)
        browser = p.webkit.launch(headless=False)
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        )
        page = context.new_page()

        # Navigate to product
        print("📱 Loading product page...")
        page.goto(product_url, wait_until='domcontentloaded')
        time.sleep(5)  # Wait for page to fully load

        print("✅ Page loaded")
        print()

        # Take screenshot before clicking
        page.screenshot(path='before_click.png')
        print("📸 Screenshot saved: before_click.png")
        print()

        # Search for all elements containing "size"
        print("🔍 Searching for elements containing 'size'...")
        print()

        # Strategy 1: Search by text
        print("Strategy 1: Text search")
        print("-" * 50)
        try:
            all_elements = page.query_selector_all('*')
            size_elements = []

            for elem in all_elements[:500]:  # Check first 500 elements
                try:
                    text = elem.text_content().strip().lower()
                    if 'size' in text and len(text) < 100:
                        tag = elem.evaluate('el => el.tagName')
                        classes = elem.evaluate('el => el.className')
                        size_elements.append({
                            'tag': tag,
                            'class': classes,
                            'text': text[:50]
                        })
                except:
                    continue

            print(f"Found {len(size_elements)} elements with 'size' in text:")
            for i, elem in enumerate(size_elements[:10], 1):  # Show first 10
                print(f"  {i}. <{elem['tag']}> class='{elem['class'][:50]}' | {elem['text']}")

        except Exception as e:
            print(f"Error in text search: {e}")

        print()

        # Strategy 2: Find all buttons
        print("Strategy 2: All buttons on page")
        print("-" * 50)
        try:
            buttons = page.query_selector_all('button, a, [role="button"]')
            print(f"Found {len(buttons)} clickable elements")
            print()
            print("First 20 clickable elements:")
            for i, btn in enumerate(buttons[:20], 1):
                try:
                    text = btn.text_content().strip()[:50]
                    if text:
                        print(f"  {i}. {text}")
                except:
                    pass
        except Exception as e:
            print(f"Error finding buttons: {e}")

        print()

        # Strategy 3: Try to find and click size chart
        print("Strategy 3: Attempting to click SIZE CHART button")
        print("-" * 50)

        size_chart_clicked = False

        # Method 1: Exact text
        try:
            print("Trying: page.get_by_text('SIZE CHART')")
            button = page.get_by_text('SIZE CHART', exact=False)
            count = button.count()
            print(f"  Found {count} matches")
            if count > 0:
                print(f"  Clicking first match...")
                button.first.click(timeout=5000)
                print("  ✅ SUCCESS!")
                size_chart_clicked = True
                time.sleep(3)
        except Exception as e:
            print(f"  ❌ Failed: {e}")

        # Method 2: Case insensitive
        if not size_chart_clicked:
            try:
                print()
                print("Trying: page.locator('button:has-text(\"SIZE\")')")
                button = page.locator('button:has-text("SIZE")').first
                print(f"  Found: {button.count()} matches")
                if button.count() > 0:
                    print(f"  Clicking...")
                    button.click(timeout=5000)
                    print("  ✅ SUCCESS!")
                    size_chart_clicked = True
                    time.sleep(3)
            except Exception as e:
                print(f"  ❌ Failed: {e}")

        # Method 3: Class-based
        if not size_chart_clicked:
            try:
                print()
                print("Trying: CSS selector with 'size' in class")
                selectors = [
                    '[class*="sizeChart"]',
                    '[class*="size-chart"]',
                    '[class*="sizeGuide"]'
                ]
                for sel in selectors:
                    try:
                        elem = page.locator(sel).first
                        if elem.count() > 0:
                            print(f"  Found with: {sel}")
                            elem.click(timeout=5000)
                            print("  ✅ SUCCESS!")
                            size_chart_clicked = True
                            time.sleep(3)
                            break
                    except:
                        pass
            except Exception as e:
                print(f"  ❌ Failed: {e}")

        print()

        if size_chart_clicked:
            print("✅ SIZE CHART BUTTON CLICKED!")
            print()

            # Take screenshot after clicking
            page.screenshot(path='after_click.png')
            print("📸 Screenshot saved: after_click.png")
            print()

            # Check for tables
            tables = page.query_selector_all('table')
            print(f"📊 Found {len(tables)} table(s) on page")

            if tables:
                print()
                print("Table headers:")
                for i, table in enumerate(tables):
                    headers = table.query_selector_all('th, td')
                    header_texts = [h.text_content().strip() for h in headers[:10]]
                    print(f"  Table {i+1}: {', '.join(header_texts)}")

        else:
            print("❌ Could not click SIZE CHART button")
            print()
            print("Suggestions:")
            print("1. Check the screenshots (before_click.png)")
            print("2. Look at the element list above")
            print("3. The button might have a different text or class")
            print("4. The size chart might be on a different part of the page")

        print()
        print("=" * 70)
        print("Browser will stay open for 30 seconds so you can inspect...")
        print("=" * 70)
        time.sleep(30)

        browser.close()


if __name__ == "__main__":
    debug_size_chart()
