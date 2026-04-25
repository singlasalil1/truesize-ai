"""
Temporal activities for size chart scraping.

Activities are the atomic units of work in Temporal workflows.
Each activity should be idempotent and handle its own errors.
"""
from temporalio import activity
from typing import Dict, List
from app.database import SessionLocal
from app.scraper_service import ScraperService
import logging
import asyncio
from functools import partial

logger = logging.getLogger(__name__)


def _scrape_brand_sync(brand_name: str) -> Dict:
    """
    Synchronous scraping function to run in thread pool.

    This is needed because Playwright sync API cannot run in asyncio event loop.
    """
    db = SessionLocal()
    try:
        service = ScraperService(db)
        result = service.scrape_brand(brand_name, update_db=True)
        return result
    except Exception as e:
        logger.error(f"Error scraping {brand_name}: {e}")
        return {
            'brand': brand_name,
            'success': False,
            'error': str(e)
        }
    finally:
        db.close()


def _scrape_all_brands_sync() -> List[Dict]:
    """
    Synchronous scraping function to run in thread pool.

    This is needed because Playwright sync API cannot run in asyncio event loop.
    """
    db = SessionLocal()
    try:
        service = ScraperService(db)
        results = service.scrape_all_brands(update_db=True)
        return results
    except Exception as e:
        logger.error(f"Error scraping all brands: {e}")
        return [{
            'brand': 'all',
            'success': False,
            'error': str(e)
        }]
    finally:
        db.close()


@activity.defn
async def scrape_brand_activity(brand_name: str) -> Dict:
    """
    Activity to scrape size charts for a single brand.

    Args:
        brand_name: Name of the brand to scrape

    Returns:
        Dict with scraping results
    """
    activity.logger.info(f"Activity: Scraping {brand_name}")

    # Run sync scraper in thread pool to avoid asyncio conflict
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,  # Use default executor
        partial(_scrape_brand_sync, brand_name)
    )

    activity.logger.info(
        f"Scraping {brand_name} complete: "
        f"{result.get('entries_scraped', 0)} entries"
    )

    return result


@activity.defn
async def scrape_all_brands_activity() -> List[Dict]:
    """
    Activity to scrape size charts for all available brands.

    Returns:
        List of scraping results for each brand
    """
    activity.logger.info("Activity: Scraping all brands")

    # Run sync scraper in thread pool to avoid asyncio conflict
    loop = asyncio.get_event_loop()
    results = await loop.run_in_executor(
        None,  # Use default executor
        _scrape_all_brands_sync
    )

    total_scraped = sum(r.get('entries_scraped', 0) for r in results)
    success_count = sum(1 for r in results if r.get('success', False))

    activity.logger.info(
        f"Scraped all brands: {success_count}/{len(results)} successful, "
        f"{total_scraped} total entries"
    )

    return results


def _scrape_custom_url_sync(
    brand_name: str,
    url: str,
    category: str,
    gender: str,
    region: str
) -> Dict:
    """
    Synchronous custom URL scraping function to run in thread pool.
    """
    db = SessionLocal()
    try:
        service = ScraperService(db)
        result = service.scrape_custom_url(
            brand_name=brand_name,
            url=url,
            category=category,
            gender=gender,
            region=region,
            update_db=True
        )
        return result
    except Exception as e:
        logger.error(f"Error scraping custom URL: {e}")
        return {
            'brand': brand_name,
            'success': False,
            'error': str(e)
        }
    finally:
        db.close()


@activity.defn
async def scrape_custom_url_activity(
    brand_name: str,
    url: str,
    category: str = 'tops',
    gender: str = 'unisex',
    region: str = 'US'
) -> Dict:
    """
    Activity to scrape a custom URL.

    Args:
        brand_name: Brand name
        url: URL to scrape
        category: Product category
        gender: Gender
        region: Region

    Returns:
        Scraping result dict
    """
    activity.logger.info(f"Activity: Scraping custom URL for {brand_name}: {url}")

    # Run sync scraper in thread pool to avoid asyncio conflict
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,
        partial(_scrape_custom_url_sync, brand_name, url, category, gender, region)
    )

    activity.logger.info(
        f"Custom URL scraping complete: "
        f"{result.get('entries_scraped', 0)} entries"
    )

    return result


@activity.defn
async def get_scraping_stats_activity() -> Dict:
    """
    Activity to get scraping statistics.

    Returns:
        Dict with scraping stats
    """
    activity.logger.info("Activity: Getting scraping stats")

    db = SessionLocal()
    try:
        service = ScraperService(db)
        stats = service.get_scraping_stats()

        activity.logger.info(
            f"Stats: {stats['total_brands']} brands, "
            f"{stats['total_entries']} entries"
        )

        return stats

    except Exception as e:
        activity.logger.error(f"Error in get_scraping_stats_activity: {e}")
        return {
            'error': str(e)
        }
    finally:
        db.close()


def _scrape_myntra_direct_sync() -> Dict:
    """
    Synchronous Myntra direct scraping function using curated product URLs.

    This uses the working direct URL approach from myntra_direct_scrape.py.
    """
    from app.scrapers.myntra_scraper import MyntraScraper

    # Curated list of Myntra products with size charts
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
    ]

    db = SessionLocal()
    try:
        # Create scraper with direct URLs
        scraper = MyntraScraper(
            brand_name="Myntra",
            test_urls=MYNTRA_PRODUCTS
        )

        # Run scraper
        results = scraper.scrape()

        # Save to database
        if results:
            service = ScraperService(db)
            brands_saved = {}
            brands = set(entry['brand'] for entry in results)

            for brand in brands:
                brand_results = [r for r in results if r['brand'] == brand]
                saved = service._update_database(brand, brand_results)
                brands_saved[brand] = saved

            total_saved = sum(brands_saved.values())

            return {
                'success': True,
                'entries_scraped': len(results),
                'entries_saved': total_saved,
                'brands': list(brands),
                'brands_saved': brands_saved
            }
        else:
            return {
                'success': False,
                'entries_scraped': 0,
                'error': 'No results returned from scraper'
            }

    except Exception as e:
        logger.error(f"Error in Myntra direct scraping: {e}")
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'error': str(e)
        }
    finally:
        db.close()


@activity.defn
async def scrape_myntra_direct_activity() -> Dict:
    """
    Activity to scrape Myntra using the working direct URL approach.

    This uses curated product URLs instead of auto-discovery, which is
    more reliable and bypasses anti-bot issues.

    Returns:
        Dict with scraping results
    """
    activity.logger.info("Activity: Scraping Myntra with direct URLs")

    # Run sync scraper in thread pool to avoid asyncio conflict
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,
        _scrape_myntra_direct_sync
    )

    if result.get('success'):
        activity.logger.info(
            f"Myntra direct scraping complete: "
            f"{result.get('entries_saved', 0)} entries saved "
            f"for brands: {', '.join(result.get('brands', []))}"
        )
    else:
        activity.logger.error(
            f"Myntra direct scraping failed: {result.get('error', 'Unknown error')}"
        )

    return result


def _init_myntra_browser_sync() -> Dict:
    """
    Initialize Myntra scraper browser.
    
    Returns:
        Dict with success status and scraper instance ID
    """
    from app.scrapers.myntra_scraper import MyntraScraper
    
    try:
        scraper = MyntraScraper(brand_name="Myntra")
        scraper._init_browser(use_webkit=True)
        
        # Store scraper in thread-local storage for reuse
        import threading
        if not hasattr(threading.current_thread(), 'myntra_scraper'):
            threading.current_thread().myntra_scraper = scraper
        
        return {
            'success': True,
            'message': 'Browser initialized successfully'
        }
    except Exception as e:
        logger.error(f"Error initializing browser: {e}")
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'error': str(e)
        }


def _discover_brands_sync(category: str, max_brands: int) -> Dict:
    """
    Discover brands from a Myntra category page.
    
    Args:
        category: Category slug (e.g., "men-tshirts")
        max_brands: Maximum number of brands to discover
        
    Returns:
        Dict with discovered brands list
    """
    from app.scrapers.myntra_scraper import MyntraScraper
    import threading
    
    try:
        # Get or create scraper
        if hasattr(threading.current_thread(), 'myntra_scraper'):
            scraper = threading.current_thread().myntra_scraper
        else:
            scraper = MyntraScraper(brand_name="Myntra", max_brands=max_brands)
            scraper._init_browser(use_webkit=True)
            threading.current_thread().myntra_scraper = scraper
        
        scraper.max_brands = max_brands
        brands = scraper.discover_brands_from_category(category)
        
        return {
            'success': True,
            'brands': brands,
            'count': len(brands),
            'category': category
        }
    except Exception as e:
        logger.error(f"Error discovering brands from {category}: {e}")
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'error': str(e),
            'brands': [],
            'category': category
        }


def _scrape_brand_products_sync(brand: str, category: str, products_per_brand: int) -> Dict:
    """
    Scrape products for a specific brand.
    
    Args:
        brand: Brand name
        category: Category slug
        products_per_brand: Number of products to scrape
        
    Returns:
        Dict with scraping results
    """
    from app.scrapers.myntra_scraper import MyntraScraper
    import threading
    
    try:
        # Get or create scraper
        if hasattr(threading.current_thread(), 'myntra_scraper'):
            scraper = threading.current_thread().myntra_scraper
        else:
            scraper = MyntraScraper(brand_name="Myntra", products_per_brand=products_per_brand)
            scraper._init_browser(use_webkit=True)
            threading.current_thread().myntra_scraper = scraper
        
        scraper.products_per_brand = products_per_brand
        entries = scraper.scrape_brand_directly(brand, category)
        
        # Entries are already saved to DB by scraper
        # Extract size count from size_chart_json instead of individual size field
        total_sizes = 0
        if entries:
            for e in entries:
                size_chart_json = e.get('size_chart_json', {})
                total_sizes += len(size_chart_json.get('rows', []))
        
        return {
            'success': True,
            'brand': brand,
            'category': category,
            'entries_scraped': len(entries),  # Number of products
            'entries_saved': len(entries),
            'total_sizes': total_sizes  # Total sizes across all products
        }
    except Exception as e:
        logger.error(f"Error scraping brand {brand}: {e}")
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'brand': brand,
            'category': category,
            'error': str(e),
            'entries_scraped': 0,
            'entries_saved': 0
        }


def _close_myntra_browser_sync() -> Dict:
    """
    Close Myntra scraper browser.
    
    Returns:
        Dict with success status
    """
    import threading
    
    try:
        if hasattr(threading.current_thread(), 'myntra_scraper'):
            scraper = threading.current_thread().myntra_scraper
            scraper._close_browser()
            delattr(threading.current_thread(), 'myntra_scraper')
        
        return {
            'success': True,
            'message': 'Browser closed successfully'
        }
    except Exception as e:
        logger.error(f"Error closing browser: {e}")
        return {
            'success': False,
            'error': str(e)
        }


@activity.defn
async def init_myntra_browser_activity() -> Dict:
    """
    Activity to initialize Myntra browser for scraping.
    
    Returns:
        Dict with initialization result
    """
    activity.logger.info("Activity: Initializing Myntra browser")
    
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _init_myntra_browser_sync)
    
    if result.get('success'):
        activity.logger.info("Myntra browser initialized successfully")
    else:
        activity.logger.error(f"Failed to initialize browser: {result.get('error')}")
    
    return result


@activity.defn
async def discover_myntra_brands_activity(category: str, max_brands: int = 5) -> Dict:
    """
    Activity to discover brands from a Myntra category.
    
    Args:
        category: Category slug (e.g., "men-tshirts", "women-tops")
        max_brands: Maximum number of brands to discover
        
    Returns:
        Dict with discovered brands
    """
    activity.logger.info(f"Activity: Discovering brands from {category} (max: {max_brands})")
    
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,
        partial(_discover_brands_sync, category, max_brands)
    )
    
    if result.get('success'):
        brands = result.get('brands', [])
        activity.logger.info(f"Discovered {len(brands)} brands: {', '.join(brands)}")
    else:
        activity.logger.error(f"Failed to discover brands: {result.get('error')}")
    
    return result


@activity.defn
async def scrape_myntra_brand_activity(brand: str, category: str, products_per_brand: int = 2) -> Dict:
    """
    Activity to scrape products for a specific Myntra brand.
    
    Args:
        brand: Brand name to scrape
        category: Category slug
        products_per_brand: Number of products to scrape
        
    Returns:
        Dict with scraping results
    """
    activity.logger.info(f"Activity: Scraping {brand} from {category} ({products_per_brand} products)")
    
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,
        partial(_scrape_brand_products_sync, brand, category, products_per_brand)
    )
    
    if result.get('success'):
        activity.logger.info(
            f"Scraped {brand}: {result.get('entries_saved', 0)} entries saved, "
            f"sizes: {', '.join(result.get('sizes', []))}"
        )
    else:
        activity.logger.error(f"Failed to scrape {brand}: {result.get('error')}")
    
    return result


@activity.defn
async def close_myntra_browser_activity() -> Dict:
    """
    Activity to close Myntra browser.
    
    Returns:
        Dict with close result
    """
    activity.logger.info("Activity: Closing Myntra browser")
    
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _close_myntra_browser_sync)
    
    if result.get('success'):
        activity.logger.info("Myntra browser closed successfully")
    else:
        activity.logger.error(f"Failed to close browser: {result.get('error')}")
    
    return result


@activity.defn
async def scrape_myntra_auto_discovery_activity(max_brands: int = 5, products_per_brand: int = 2) -> Dict:
    """
    Activity to scrape Myntra using automatic brand discovery.
    
    DEPRECATED: Use the granular activities instead (init_myntra_browser_activity, 
    discover_myntra_brands_activity, scrape_myntra_brand_activity, close_myntra_browser_activity).
    
    This activity is kept for backward compatibility.

    Args:
        max_brands: Maximum brands to discover (default: 5)
        products_per_brand: Products to scrape per brand (default: 2)

    Returns:
        Dict with scraping results
    """
    activity.logger.warning(
        "Using deprecated scrape_myntra_auto_discovery_activity. "
        "Consider using granular activities for better observability."
    )
    
    from app.scrapers.myntra_scraper import MyntraScraper

    def _scrape_sync():
        try:
            scraper = MyntraScraper(
                brand_name="Myntra",
                max_brands=max_brands,
                products_per_brand=products_per_brand
            )
            results = scraper.scrape()

            if results:
                brands = set(entry['brand'] for entry in results)
                return {
                    'success': True,
                    'entries_scraped': len(results),
                    'entries_saved': len(results),
                    'brands': list(brands),
                    'max_brands': max_brands,
                    'products_per_brand': products_per_brand
                }
            else:
                return {
                    'success': False,
                    'entries_scraped': 0,
                    'error': 'No results returned from auto-discovery'
                }
        except Exception as e:
            logger.error(f"Error in Myntra auto-discovery scraping: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e)
            }
    
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _scrape_sync)

    if result.get('success'):
        activity.logger.info(
            f"Myntra auto-discovery complete: "
            f"{result.get('entries_saved', 0)} entries saved "
            f"for brands: {', '.join(result.get('brands', []))}"
        )
    else:
        activity.logger.error(
            f"Myntra auto-discovery failed: {result.get('error', 'Unknown error')}"
        )

    return result


@activity.defn
async def send_notification_activity(message: str, level: str = "info") -> Dict:
    """
    Activity to send notifications about scraping results.

    This is a placeholder - you can integrate with email, Slack, etc.

    Args:
        message: Notification message
        level: Level (info, warning, error)

    Returns:
        Dict with notification result
    """
    activity.logger.info(f"Notification [{level}]: {message}")

    # TODO: Integrate with actual notification service
    # - Email via SendGrid/SES
    # - Slack webhook
    # - Discord webhook
    # - PagerDuty for errors

    return {
        'success': True,
        'message': message,
        'level': level
    }
