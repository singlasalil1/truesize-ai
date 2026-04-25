"""
Myntra scraper for extracting size charts from product pages.

Uses Playwright for JavaScript rendering and to bypass anti-bot protection.
Discovers unique brands and extracts size charts from their products.
"""
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import logging
import time
import json
from playwright.sync_api import sync_playwright, Page, Browser
from .base_scraper import BaseScraper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MyntraScraper(BaseScraper):
    """
    Myntra size chart scraper using Playwright for browser automation.

    Process:
    1. Discover unique brands from Myntra's catalog
    2. For each brand, find sample products
    3. Extract size charts from product pages
    """

    def __init__(
        self,
        brand_name: str = "Myntra",
        max_brands: int = 10,
        products_per_brand: int = 3,
        test_urls: Optional[List[Dict]] = None
    ):
        """
        Initialize Myntra scraper.

        Args:
            brand_name: Name to use in database (default: "Myntra")
            max_brands: Maximum number of brands to scrape
            products_per_brand: Number of products to check per brand
            test_urls: Optional list of product URLs for testing (bypasses brand discovery)
                       Format: [{'url': '...', 'brand': '...', 'category': '...', 'gender': '...'}]
        """
        super().__init__(brand_name)
        self.max_brands = max_brands
        self.products_per_brand = products_per_brand
        self.discovered_brands = set()
        self.browser: Optional[Browser] = None
        self.playwright = None
        self.test_urls = test_urls

    def _extract_gender_from_html(self, soup: BeautifulSoup, product_name: str = None) -> str:
        """
        Extract gender from HTML content (breadcrumbs, title, product details).

        Args:
            soup: BeautifulSoup object
            product_name: Product name (optional)

        Returns:
            Gender: 'male', 'female', or 'unisex'
        """
        gender = 'unisex'  # Default

        # Strategy 1: Check breadcrumbs
        breadcrumbs = soup.find_all(['div', 'nav', 'ul'], class_=lambda x: x and 'breadcrumb' in str(x).lower())
        for breadcrumb in breadcrumbs:
            text = breadcrumb.get_text().lower()
            if any(keyword in text for keyword in ['men', 'boys', 'male']):
                return 'male'
            elif any(keyword in text for keyword in ['women', 'girls', 'female']):
                return 'female'

        # Strategy 2: Check URL
        try:
            # Assuming product_url is in metadata or available
            if hasattr(self, 'current_url'):
                url_lower = self.current_url.lower()
                if '/men' in url_lower or '/boys' in url_lower:
                    return 'male'
                elif '/women' in url_lower or '/girls' in url_lower:
                    return 'female'
        except:
            pass

        # Strategy 3: Check product name/title
        if product_name:
            name_lower = product_name.lower()
            # Check if it starts with gender keywords
            if any(product_name.lower().startswith(keyword) for keyword in ['men', 'boys']):
                return 'male'
            elif any(product_name.lower().startswith(keyword) for keyword in ['women', 'girls']):
                return 'female'

        # Strategy 4: Check meta tags or product details
        meta_gender = soup.find(['meta', 'span', 'div'], attrs={'name': 'gender'})
        if meta_gender:
            content = meta_gender.get('content', '').lower() or meta_gender.get_text().lower()
            if 'male' in content or 'men' in content:
                return 'male'
            elif 'female' in content or 'women' in content:
                return 'female'

        logger.debug(f"Could not determine gender, defaulting to: {gender}")
        return gender

    def _extract_table_as_json(self, table) -> dict:
        """
        Extract table data as structured JSON.

        Args:
            table: BeautifulSoup table element

        Returns:
            Dict with headers and rows: {"headers": [...], "rows": [{...}, ...]}
        """
        rows = table.find_all('tr')
        if not rows:
            logger.debug("No <tr> tags found in table")
            return None

        # Extract headers (first row with th or first row with td)
        headers = []
        data_rows = []
        header_found = False
        first_col_is_empty = False

        for row_idx, row in enumerate(rows):
            cells = row.find_all(['th', 'td'])
            if not cells:
                continue

            cell_texts = [cell.get_text(strip=True) for cell in cells]
            
            # Skip empty rows
            if not any(cell_texts):
                continue

            # First row with data is header
            if not header_found and cell_texts:
                # Check if first column is empty (likely radio buttons/checkboxes)
                if not cell_texts[0] or len(cell_texts[0]) == 0:
                    first_col_is_empty = True
                    logger.debug("First column is empty (radio button/checkbox)")
                
                # Normalize header names and keep col_0
                headers = [h.lower().strip() if h.strip() else f"col_{i}" for i, h in enumerate(cell_texts)]
                header_found = True
                logger.debug(f"Found headers: {headers}")
                continue

            # Data rows - convert to dict
            if header_found:
                # If first column was empty in header row, INSERT blank at beginning for data rows
                # This shifts all values one position right
                if first_col_is_empty:
                    cell_texts.insert(0, '')  # INSERT blank for col_0, shift all values right
                
                # Handle rows with fewer cells than headers (add empty strings)
                while len(cell_texts) < len(headers):
                    cell_texts.append('')
                
                # Handle rows with more cells than headers (truncate)
                if len(cell_texts) > len(headers):
                    cell_texts = cell_texts[:len(headers)]
                
                row_dict = {}
                for i, header in enumerate(headers):
                    row_dict[header] = cell_texts[i]
                
                # Only add row if it has at least one non-empty value
                if any(cell_texts):
                    data_rows.append(row_dict)

        if not headers:
            logger.debug("No headers found in table")
            return None
            
        if not data_rows:
            logger.debug(f"No data rows found (headers: {headers})")
            return None

        logger.debug(f"Extracted {len(data_rows)} data rows with {len(headers)} columns")
        return {
            "headers": headers,
            "rows": data_rows
        }

    def _init_browser(self, use_webkit: bool = True):
        """Initialize Playwright browser with anti-detection."""
        if self.playwright is None:
            self.playwright = sync_playwright().start()

            if use_webkit:
                # Try WebKit (Safari) first - often better at bypassing detection
                self.browser = self.playwright.webkit.launch(
                    headless=False
                )
                logger.info("Playwright browser initialized with WebKit (Safari)")
            else:
                # Fallback to Chromium
                self.browser = self.playwright.chromium.launch(
                    headless=False,
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--disable-dev-shm-usage',
                        '--no-sandbox',
                        '--disable-web-security',
                        '--disable-features=IsolateOrigins,site-per-process',
                        '--disable-site-isolation-trials'
                    ]
                )
                logger.info("Playwright browser initialized with Chromium")

    def _close_browser(self):
        """Close Playwright browser."""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
            logger.info("Playwright browser closed")

    def _create_context(self):
        """Create a new browser context with realistic settings."""
        context = self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='en-US',
            timezone_id='America/New_York',
            permissions=['geolocation'],
            geolocation={'latitude': 28.6139, 'longitude': 77.2090},  # Delhi, India
            extra_http_headers={
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
        )
        return context

    def _create_stealth_page(self, context):
        """Create a page with stealth mode applied."""
        page = context.new_page()

        # Add anti-detection scripts
        page.add_init_script("""
            // Remove webdriver property
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });

            // Mock plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });

            // Mock languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en', 'en-IN']
            });

            // Add chrome object
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };

            // Mock permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );

            // Remove automation indicators
            delete navigator.__proto__.webdriver;
        """)

        return page

    def discover_brands_from_category(self, category: str = "men-tshirts") -> List[str]:
        """
        Discover brands by browsing a category page.

        Args:
            category: Myntra category slug (e.g., "men-tshirts", "women-tops")

        Returns:
            List of brand names discovered
        """
        url = f"https://www.myntra.com/{category}"
        brands = set()
        context = None
        page = None

        try:
            # Check browser is initialized
            if self.browser is None or not self.browser.is_connected():
                logger.error("Browser not initialized or disconnected")
                return []

            context = self._create_context()
            page = self._create_stealth_page(context)

            logger.info(f"Discovering brands from: {url}")

            # Try different wait strategies - networkidle might not work with Myntra
            try:
                page.goto(url, wait_until='domcontentloaded', timeout=60000)
            except Exception as nav_error:
                logger.warning(f"Navigation with domcontentloaded failed, trying load: {nav_error}")
                page.goto(url, wait_until='load', timeout=60000)

            # Wait for content to load
            time.sleep(5)  # Give extra time for JavaScript to render

            # Try multiple selectors for product listings
            product_loaded = False
            selectors_to_try = ['.product-base', 'li[class*="product"]', 'div[class*="product"]', 'ul.results-base']

            for selector in selectors_to_try:
                try:
                    page.wait_for_selector(selector, timeout=10000)
                    logger.info(f"Products loaded with selector: {selector}")
                    product_loaded = True
                    break
                except:
                    continue

            if not product_loaded:
                logger.warning(f"Could not find product listings on {url}, trying to extract anyway")

            # Scroll to load more products
            for i in range(3):
                try:
                    page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                    time.sleep(2)
                except Exception as scroll_error:
                    logger.warning(f"Scroll {i+1} failed: {scroll_error}")
                    break

            # Get page content
            html = page.content()
            soup = BeautifulSoup(html, 'html.parser')

            # Save HTML for debugging if needed
            logger.info(f"Page HTML length: {len(html)} characters")

            # Try multiple strategies to find brand names
            # Strategy 1: Look for brand-specific classes
            product_cards = soup.find_all(['div', 'li'], class_=lambda x: x and 'product' in str(x).lower())
            logger.info(f"Found {len(product_cards)} product cards with 'product' in class")

            for card in product_cards:
                # Look for brand name (usually in a specific class or h3/h4 tag)
                brand_elem = card.find(['h3', 'h4', 'div', 'span'], class_=lambda x: x and 'brand' in str(x).lower())
                if brand_elem:
                    brand = brand_elem.get_text(strip=True)
                    if brand and len(brand) < 50:  # Sanity check
                        brands.add(brand)
                        self.discovered_brands.add(brand)
                        logger.info(f"Found brand: {brand}")

                if len(brands) >= self.max_brands:
                    break

            # Strategy 2: If no brands found, look for any h3/h4 in product cards
            if len(brands) == 0:
                logger.info("Trying alternative brand extraction strategy")
                for card in product_cards[:20]:  # Check first 20
                    for tag in card.find_all(['h3', 'h4', 'h5']):
                        text = tag.get_text(strip=True)
                        if text and len(text) < 30 and len(text) > 2:
                            brands.add(text)
                            self.discovered_brands.add(text)
                            logger.info(f"Found brand (alt strategy): {text}")
                            if len(brands) >= self.max_brands:
                                break
                    if len(brands) >= self.max_brands:
                        break

            logger.info(f"Discovered {len(brands)} brands from {category}")

        except Exception as e:
            logger.error(f"Error discovering brands from {category}: {e}")
            import traceback
            logger.error(traceback.format_exc())

        finally:
            # Clean up
            if page:
                try:
                    page.close()
                except:
                    pass
            if context:
                try:
                    context.close()
                except:
                    pass

        return list(brands)[:self.max_brands]

    def scrape_brand_directly(self, brand: str, category: str = "men-tshirts") -> List[Dict]:
        """
        Scrape size charts by clicking on products directly on the page.

        This is more reliable than extracting URLs - we just click on visible products!

        Args:
            brand: Brand name
            category: Category to browse

        Returns:
            List of size chart entries
        """
        all_entries = []
        context = None
        page = None

        try:
            if self.browser is None or not self.browser.is_connected():
                logger.error("Browser not initialized or disconnected")
                return []

            context = self._create_context()
            page = self._create_stealth_page(context)

            # Try brand filter on category page
            url = f"https://www.myntra.com/{category}?f=Brand%3A{brand.replace(' ', '%20')}"
            logger.info(f"Loading products for {brand}: {url}")

            try:
                page.goto(url, wait_until='domcontentloaded', timeout=60000)
            except Exception as nav_error:
                logger.warning(f"Navigation failed: {nav_error}")
                return []

            # Wait for products to load
            time.sleep(5)

            # Scroll to load lazy content
            try:
                page.evaluate('window.scrollTo(0, document.body.scrollHeight / 2)')
                time.sleep(2)
            except:
                pass

            # Find product cards on the page
            product_selectors = [
                'li.product-base',
                'div.product-base',
                'li[class*="product"]',
                'a[href*="/buy"]'
            ]

            products_found = False
            for selector in product_selectors:
                try:
                    products = page.query_selector_all(selector)
                    if products and len(products) > 0:
                        logger.info(f"Found {len(products)} products with selector: {selector}")
                        products_found = True

                        # Click on first N products
                        products_to_click = min(len(products), self.products_per_brand)
                        logger.info(f"Will click on {products_to_click} products")

                        for i in range(products_to_click):
                            try:
                                logger.info(f"Clicking product {i+1}/{products_to_click}")

                                # Re-query products each time (DOM may have changed)
                                current_products = page.query_selector_all(selector)
                                if i >= len(current_products):
                                    logger.warning(f"Product {i} no longer available")
                                    continue

                                product = current_products[i]

                                # Click the product - it opens in a NEW WINDOW
                                logger.info(f"Clicking product {i+1} (opens in new window)...")

                                try:
                                    # Wait for new page to open when clicking
                                    with context.expect_page() as new_page_info:
                                        product.click(timeout=10000)

                                    # Get the new page
                                    product_page = new_page_info.value
                                    logger.info(f"New window opened")

                                    # Wait for product page to load
                                    product_page.wait_for_load_state('domcontentloaded', timeout=15000)
                                    time.sleep(2)

                                    product_url = product_page.url
                                    logger.info(f"✅ On product page: {product_url}")

                                except Exception as new_window_err:
                                    logger.warning(f"Failed to open product in new window: {new_window_err}")
                                    # Try clicking link inside instead
                                    try:
                                        link = product.query_selector('a')
                                        if link:
                                            with context.expect_page() as new_page_info:
                                                link.click(timeout=10000)
                                            product_page = new_page_info.value
                                            product_page.wait_for_load_state('domcontentloaded', timeout=15000)
                                            time.sleep(2)
                                            product_url = product_page.url
                                            logger.info(f"✅ On product page (via link): {product_url}")
                                        else:
                                            logger.warning(f"Could not click product {i}")
                                            continue
                                    except Exception as link_err:
                                        logger.warning(f"Link click also failed: {link_err}")
                                        continue

                                # Extract size chart from the NEW WINDOW (product_page)
                                try:
                                    metadata = {
                                        'brand': brand,
                                        'category': 'tops' if 'tshirt' in category or 'shirt' in category or 'top' in category else 'bottoms',
                                        'gender': 'male' if 'men' in category else 'female' if 'women' in category else 'unisex',
                                        'region': 'IN'
                                    }

                                    # Use product_page (new window), not page (category listing)
                                    entries = self.extract_size_chart_with_playwright(product_page, product_url, metadata)
                                    if entries:
                                        logger.info(f"  ✅ Extracted {len(entries)} products from product {i+1}")
                                        logger.info(f"     Product: {entries[0].get('product_name', 'Unknown')}")
                                        logger.info(f"     URL: {entries[0].get('product_url', 'Unknown')}")
                                        # Show size count from JSON instead of listing individual sizes
                                        size_chart = entries[0].get('size_chart_json', {})
                                        size_count = len(size_chart.get('rows', []))
                                        logger.info(f"     Size chart: {size_count} sizes")
                                        all_entries.extend(entries)

                                        # Save to database immediately
                                        self._save_to_db_immediately(brand, entries)
                                    else:
                                        logger.info(f"  ⚠️  No size chart found for product {i+1}")

                                finally:
                                    # Close the product window and return to category page
                                    try:
                                        product_page.close()
                                        logger.info(f"Closed product window")
                                    except:
                                        pass
                                    time.sleep(1)

                            except Exception as click_error:
                                logger.error(f"Error processing product {i+1}: {click_error}")
                                import traceback
                                logger.debug(traceback.format_exc())
                                continue

                        break  # Successfully processed products

                except Exception as selector_error:
                    logger.debug(f"Selector {selector} failed: {selector_error}")
                    continue

            if not products_found:
                logger.warning(f"No products found for {brand} on {url}")

        except Exception as e:
            logger.error(f"Error in scrape_brand_directly for {brand}: {e}")
            import traceback
            logger.error(traceback.format_exc())

        finally:
            if page:
                try:
                    page.close()
                except:
                    pass
            if context:
                try:
                    context.close()
                except:
                    pass

        logger.info(f"Total entries extracted for {brand}: {len(all_entries)}")
        return all_entries

    def find_brand_products(self, brand: str, category: str = "men-tshirts") -> List[str]:
        """
        Find product URLs for a specific brand.

        Args:
            brand: Brand name to search for
            category: Category to search in

        Returns:
            List of product URLs
        """
        product_urls = []
        context = None
        page = None

        try:
            # Check browser is initialized
            if self.browser is None or not self.browser.is_connected():
                logger.error("Browser not initialized or disconnected")
                return []

            context = self._create_context()
            page = self._create_stealth_page(context)

            logger.info(f"Finding products for brand: {brand}")

            # Try multiple URL strategies
            urls_to_try = [
                # Strategy 1: Brand filter on category page
                f"https://www.myntra.com/{category}?f=Brand%3A{brand.replace(' ', '%20')}",
                # Strategy 2: Brand page
                f"https://www.myntra.com/{brand.replace(' ', '-').lower()}",
                # Strategy 3: Search query
                f"https://www.myntra.com/{brand.replace(' ', '-').lower()}?rawQuery={brand.replace(' ', '%20')}"
            ]

            for url_idx, url in enumerate(urls_to_try):
                logger.info(f"Trying URL strategy {url_idx + 1}: {url}")

                try:
                    page.goto(url, wait_until='domcontentloaded', timeout=60000)
                except Exception as nav_error:
                    logger.warning(f"Navigation failed for strategy {url_idx + 1}: {nav_error}")
                    continue

                # Wait for content
                time.sleep(3)

                # Scroll to load lazy-loaded images/links
                try:
                    for i in range(2):
                        page.evaluate('window.scrollTo(0, document.body.scrollHeight / 2)')
                        time.sleep(1)
                except:
                    pass

                # Get product links with multiple selector strategies
                html = page.content()
                soup = BeautifulSoup(html, 'html.parser')

                # Strategy A: Links with /buy/ in href
                links = soup.find_all('a', href=lambda x: x and '/buy' in str(x))
                logger.info(f"  Strategy A (/buy): Found {len(links)} links")

                # Strategy B: Links in product containers
                if len(links) == 0:
                    product_containers = soup.find_all(['li', 'div'], class_=lambda x: x and 'product' in str(x).lower())
                    logger.info(f"  Strategy B (containers): Found {len(product_containers)} product containers")
                    for container in product_containers:
                        link = container.find('a', href=True)
                        if link:
                            links.append(link)

                # Strategy C: All links, filter by pattern
                if len(links) == 0:
                    all_links = soup.find_all('a', href=True)
                    links = [l for l in all_links if '/buy' in str(l.get('href', ''))]
                    logger.info(f"  Strategy C (all links filtered): Found {len(links)} links")

                # Extract URLs
                for link in links[:self.products_per_brand]:
                    href = link.get('href')
                    if href:
                        if href.startswith('/'):
                            product_urls.append(f"https://www.myntra.com{href}")
                        elif href.startswith('http'):
                            product_urls.append(href)

                # Remove duplicates
                product_urls = list(dict.fromkeys(product_urls))

                if len(product_urls) >= self.products_per_brand:
                    logger.info(f"Found {len(product_urls)} products for {brand} (strategy {url_idx + 1} worked!)")
                    break
                else:
                    logger.info(f"  Only found {len(product_urls)} products with strategy {url_idx + 1}, trying next...")

            logger.info(f"Final result: Found {len(product_urls)} products for {brand}")

        except Exception as e:
            logger.error(f"Error finding products for {brand}: {e}")
            import traceback
            logger.error(traceback.format_exc())

        finally:
            if page:
                try:
                    page.close()
                except:
                    pass
            if context:
                try:
                    context.close()
                except:
                    pass

        return product_urls[:self.products_per_brand]  # Limit results

    def get_size_chart_urls(self) -> List[Dict[str, str]]:
        """
        Discover brands and their products with size charts.
        If test_urls provided, use those instead of discovering.

        Returns:
            List of dicts with product URLs and metadata
        """
        # If test URLs provided, use them directly
        if self.test_urls:
            logger.info(f"Using {len(self.test_urls)} test URLs (skipping brand discovery)")
            return self.test_urls

        self._init_browser()

        url_list = []

        # Categories to explore for brand discovery
        categories = [
            ("men-tshirts", "tops", "male"),
            ("women-tops", "tops", "female"),
            ("men-jeans", "bottoms", "male"),
            ("women-dresses", "dresses", "female")
        ]

        # NEW APPROACH: Instead of collecting URLs, we'll scrape directly
        # Store brand-category pairs to scrape
        brands_to_scrape = []

        for category_slug, category_type, gender in categories[:2]:  # Start with 2 categories
            brands = self.discover_brands_from_category(category_slug)

            for brand in brands:
                brands_to_scrape.append({
                    'brand': brand,
                    'category_slug': category_slug,
                    'category_type': category_type,
                    'gender': gender
                })

        logger.info(f"Total brands to scrape: {len(brands_to_scrape)}")

        # Return the brands list (we'll handle them differently in scrape())
        return brands_to_scrape

    def _save_to_db_immediately(self, brand: str, entries: List[Dict]):
        """
        Save size chart entries to database immediately.

        Args:
            brand: Brand name
            entries: List of size chart entries to save
        """
        try:
            from app.database import SessionLocal
            from app.scraper_service import ScraperService

            db = SessionLocal()
            try:
                service = ScraperService(db)
                saved_count = service._update_database(brand, entries)
                logger.info(f"     💾 Saved {saved_count} entries to database for {brand}")
            finally:
                db.close()
        except Exception as e:
            logger.error(f"Failed to save to database: {e}")
            import traceback
            logger.error(traceback.format_exc())

    def parse_size_chart(self, soup: BeautifulSoup, metadata: Dict) -> List[Dict]:
        """
        Parse size chart from Myntra product page.

        Note: This method receives BeautifulSoup from the base scraper,
        but we override scrape() to use Playwright directly.

        Args:
            soup: BeautifulSoup object (not used, we use Playwright)
            metadata: Product metadata (category, gender, region, brand)

        Returns:
            List of size chart entries
        """
        # This is called from scrape() which we override
        # So this implementation is just for interface compliance
        return []

    def extract_size_chart_with_playwright(self, page: Page, product_url: str, metadata: Dict) -> List[Dict]:
        """
        Extract size chart from a Myntra product page using Playwright.

        Args:
            page: Playwright page object
            product_url: URL of the product
            metadata: Product metadata (category, gender, region, brand)

        Returns:
            List of size chart entries
        """
        size_entries = []
        brand = metadata.get('brand', self.brand_name)

        try:
            # If we're not already on the product page, navigate to it
            if page.url != product_url:
                logger.info(f"Navigating to: {product_url}")
                page.goto(product_url, wait_until='domcontentloaded', timeout=30000)
                time.sleep(3)
            else:
                logger.info(f"Already on product page: {product_url}")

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

            # Extract size chart in INCHES first (default)
            logger.info("Extracting size chart in INCHES...")
            html_in = page.content()
            soup_in = BeautifulSoup(html_in, 'html.parser')
            
            # Try to find and click CM toggle
            size_chart_json_cm = None
            try:
                # Look for CM toggle button - try multiple strategies
                cm_clicked = False
                
                # Strategy 1: Look for button/span with "cm" text
                try:
                    cm_elements = page.locator("text=/^cm$/i").all()
                    logger.info(f"Found {len(cm_elements)} elements with 'cm' text")
                    for elem in cm_elements:
                        try:
                            elem.click(timeout=3000)
                            logger.info("✅ Clicked CM toggle")
                            cm_clicked = True
                            time.sleep(2)  # Wait for table to update
                            break
                        except:
                            continue
                except Exception as e:
                    logger.debug(f"Strategy 1 (text=cm) failed: {e}")
                
                # Strategy 2: Look for buttons near IN/CM text
                if not cm_clicked:
                    try:
                        # Find any element containing "cm" within size chart modal
                        cm_button = page.locator("button:has-text('cm'), span:has-text('cm'), div:has-text('cm')").first
                        if cm_button.count() > 0:
                            cm_button.click(timeout=3000)
                            logger.info("✅ Clicked CM toggle (strategy 2)")
                            cm_clicked = True
                            time.sleep(2)
                    except Exception as e:
                        logger.debug(f"Strategy 2 failed: {e}")
                
                if cm_clicked:
                    # Extract size chart in CM
                    logger.info("Extracting size chart in CM...")
                    html_cm = page.content()
                    soup_cm = BeautifulSoup(html_cm, 'html.parser')
                    
                    # Find table and extract CM data
                    tables_cm = soup_cm.find_all('table')
                    logger.info(f"Found {len(tables_cm)} tables for CM extraction")
                    
                    for table_idx, table in enumerate(tables_cm):
                        headers_check = [th.get_text(strip=True).lower() for th in table.find_all(['th', 'td'])]
                        if any(keyword in ' '.join(headers_check) for keyword in ['size', 'chest', 'waist', 'hip', 'shoulder', 'bust']):
                            size_chart_json_cm = self._extract_table_as_json(table)
                            if size_chart_json_cm and size_chart_json_cm.get('rows'):
                                logger.info(f"✅ Extracted CM size chart with {len(size_chart_json_cm.get('rows', []))} rows from table {table_idx}")
                                break
                            else:
                                logger.debug(f"Table {table_idx} extraction returned no rows")
                    
                    if not size_chart_json_cm or not size_chart_json_cm.get('rows'):
                        logger.warning("⚠️  CM toggle clicked but could not extract CM data")
                else:
                    logger.info("No CM toggle found, only inches available")
                    
            except Exception as e:
                logger.error(f"Error extracting CM size chart: {e}")
                import traceback
                logger.debug(traceback.format_exc())

            # Use inches HTML for main extraction
            soup = soup_in

            # Extract product name from page using Myntra's specific structure
            # Myntra typically has: <h1 class="pdp-title">Brand</h1> followed by <h1 class="pdp-name">Product Description</h1>
            product_name = None
            brand_title = None
            product_description = None
            
            # Look for h1 tags - Myntra uses multiple h1s
            h1_tags = soup.find_all("h1", limit=3)
            
            for h1 in h1_tags:
                h1_class = h1.get('class', [])
                h1_text = h1.get_text(strip=True)
                
                if not h1_text or len(h1_text) > 200:
                    continue
                
                # First h1 is usually the brand
                if 'pdp-title' in str(h1_class).lower() or (brand_title is None and len(h1_text) < 50):
                    brand_title = h1_text
                    logger.info(f"Found brand in h1: {brand_title}")
                # Second h1 is usually the product description
                elif 'pdp-name' in str(h1_class).lower() or (product_description is None and h1_text != brand_title):
                    product_description = h1_text
                    logger.info(f"Found product description: {product_description}")
            
            # Product name should be just the description (brand is stored separately)
            if product_description:
                product_name = product_description
            elif brand_title:
                # If we only have brand title, use it
                product_name = brand_title
            else:
                # Fallback: Try any h1
                first_h1 = soup.find("h1")
                if first_h1:
                    product_name = first_h1.get_text(strip=True)
                else:
                    product_name = "Unknown Product"
            
            logger.info(f"Final product name: {product_name}")

            # Extract brand name from page if not in metadata
            brand_from_page = metadata.get('brand', self.brand_name)
            brand_elem = soup.find(['h1', 'h2', 'div', 'span'], class_=lambda x: x and 'brand' in str(x).lower())
            if brand_elem:
                brand_from_page = brand_elem.get_text(strip=True)

            # Use gender from metadata (from category) - more reliable than HTML parsing
            # Only try to extract from HTML if not already in metadata
            gender = metadata.get('gender')
            if not gender or gender == 'unisex':
                gender = self._extract_gender_from_html(soup, product_name)
                logger.info(f"Extracted gender from HTML: {gender}")
            else:
                logger.info(f"Using gender from category metadata: {gender}")

            # Store URL and product name in metadata
            metadata['product_name'] = product_name
            metadata['product_url'] = product_url
            metadata['brand'] = brand_from_page
            metadata['gender'] = gender

            # Find size chart table(s) and extract as JSON
            tables = soup.find_all('table')
            logger.info(f"Found {len(tables)} table(s) on page")

            if len(tables) == 0:
                logger.warning(f"⚠️  No tables found on {product_url} - size chart may not be visible")
                return []

            # Try to find size chart table
            size_chart_json = None

            for table_idx, table in enumerate(tables):
                # Extract table as JSON (exact structure from website)
                size_chart_json = self._extract_table_as_json(table)
                
                if not size_chart_json:
                    logger.debug(f"Table {table_idx} could not be extracted as JSON, skipping")
                    continue
                
                # Check if this looks like a size chart table by examining headers
                headers = size_chart_json.get('headers', [])
                
                # Must contain size-related keywords
                if not any(keyword in ' '.join(headers) for keyword in ['size', 'chest', 'waist', 'hip', 'shoulder', 'bust']):
                    logger.debug(f"Table {table_idx} doesn't contain size keywords, skipping")
                    continue

                logger.info(f"Found size chart table with headers: {headers}")
                logger.info(f"Extracted size chart JSON with {len(size_chart_json.get('rows', []))} rows")
                
                # Validate we have data rows
                if not size_chart_json.get('rows'):
                    logger.warning(f"Table {table_idx} has no data rows, skipping")
                    continue
                
                # Create ONE entry per product with the complete size chart (both units)
                # Combine both inch and cm data if available
                combined_size_chart = {
                    'headers': size_chart_json.get('headers', []),
                    'rows_in': size_chart_json.get('rows', []),  # Inches data
                    'rows_cm': size_chart_json_cm.get('rows', []) if size_chart_json_cm else []  # CM data
                }
                
                entry = {
                    'brand': brand,
                    'category': metadata.get('category', 'tops'),
                    'product_type': metadata.get('product_type'),
                    'product_name': metadata.get('product_name'),
                    'product_url': metadata.get('product_url'),
                    'gender': metadata.get('gender', 'unisex'),
                    'region': metadata.get('region', 'IN'),
                    'size_chart_json': combined_size_chart  # Complete size chart with both units
                }
                
                size_entries.append(entry)
                rows_in_count = len(combined_size_chart['rows_in'])
                rows_cm_count = len(combined_size_chart['rows_cm'])
                logger.info(f"✅ Created 1 entry with size chart (IN: {rows_in_count} rows, CM: {rows_cm_count} rows)")
                break  # Found size chart, no need to check other tables

        except Exception as e:
            logger.error(f"Error extracting size chart from {product_url}: {e}")

        return size_entries

    def scrape(self) -> List[Dict]:
        """
        Override base scrape() to use Playwright for all operations.

        Returns:
            List of all size chart entries
        """
        all_charts = []

        logger.info(f"Starting Myntra scrape (max {self.max_brands} brands)")

        try:
            # Initialize browser
            self._init_browser()

            # Get items to scrape
            items_to_scrape = self.get_size_chart_urls()

            # Check if we're using test URLs (direct product URLs)
            if self.test_urls:
                # OLD APPROACH: Direct product URLs provided
                logger.info("Using direct product URLs")
                context = self._create_context()

                for url_info in items_to_scrape:
                    url = url_info['url']
                    metadata = {
                        'category': url_info.get('category', 'tops'),
                        'gender': url_info.get('gender', 'unisex'),
                        'region': url_info.get('region', 'IN'),
                        'brand': url_info.get('brand', self.brand_name),
                        'product_type': url_info.get('product_type')
                    }

                    # Create new page for each product
                    page = self._create_stealth_page(context)

                    try:
                        # Extract size chart using Playwright
                        charts = self.extract_size_chart_with_playwright(page, url, metadata)
                        all_charts.extend(charts)

                        if charts:
                            logger.info(f"Extracted {len(charts)} sizes from {url}")

                    except Exception as e:
                        logger.error(f"Error processing {url}: {e}")

                    finally:
                        page.close()

                    # Rate limiting
                    time.sleep(self.request_delay)

                context.close()

            else:
                # NEW APPROACH: Click on products directly
                logger.info("Using direct click approach")

                for brand_info in items_to_scrape:
                    brand = brand_info['brand']
                    category_slug = brand_info['category_slug']

                    logger.info(f"Scraping {brand} from {category_slug}")

                    # Scrape this brand by clicking on products directly
                    charts = self.scrape_brand_directly(brand, category_slug)
                    all_charts.extend(charts)

                    if charts:
                        logger.info(f"Extracted {len(charts)} total sizes from {brand}")

                    # Rate limiting between brands
                    time.sleep(self.request_delay)

        finally:
            # Always close browser
            self._close_browser()

        logger.info(f"Scraping complete. Total entries: {len(all_charts)}")
        logger.info(f"Discovered brands: {sorted(self.discovered_brands)}")

        return all_charts
