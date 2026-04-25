"""
Scraper service layer.

Coordinates web scraping and database updates for size charts.
"""
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from app.size_chart_repository import SizeChartRepository
from app.scrapers.hm_scraper import HMScraper
from app.scrapers.uniqlo_scraper import UniqloScraper
from app.scrapers.generic_scraper import GenericScraper
from app.scrapers.myntra_scraper import MyntraScraper
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ScraperService:
    """
    Service for managing size chart scraping and updates.

    Responsibilities:
    - Coordinate scraping from multiple brands
    - Update database with scraped data
    - Handle conflicts and deduplication
    - Track scraping metadata (last updated, success/failure)
    """

    def __init__(self, db: Session):
        """
        Initialize scraper service.

        Args:
            db: Database session
        """
        self.db = db
        self.repo = SizeChartRepository(db)

    def get_available_scrapers(self) -> Dict[str, object]:
        """
        Get dictionary of available brand scrapers.

        Returns:
            Dict mapping brand name to scraper instance
        """
        return {
            'H&M': HMScraper(),
            'Uniqlo': UniqloScraper(),
            'Myntra': MyntraScraper(),
            # Add more scrapers as implemented
        }

    def scrape_brand(self, brand_name: str, update_db: bool = True) -> Dict:
        """
        Scrape size charts for a specific brand.

        Args:
            brand_name: Name of the brand to scrape
            update_db: Whether to update database with results

        Returns:
            Dict with scraping results:
                - brand: str
                - success: bool
                - entries_scraped: int
                - entries_saved: int (if update_db=True)
                - error: str (if success=False)
        """
        logger.info(f"Starting scrape for {brand_name}")

        scrapers = self.get_available_scrapers()

        if brand_name not in scrapers:
            return {
                'brand': brand_name,
                'success': False,
                'error': f"No scraper available for {brand_name}"
            }

        try:
            scraper = scrapers[brand_name]
            charts = scraper.scrape()

            result = {
                'brand': brand_name,
                'success': True,
                'entries_scraped': len(charts)
            }

            if update_db:
                saved_count = self._update_database(brand_name, charts)
                result['entries_saved'] = saved_count

            return result

        except Exception as e:
            logger.error(f"Error scraping {brand_name}: {e}")
            import traceback
            traceback.print_exc()

            return {
                'brand': brand_name,
                'success': False,
                'error': str(e),
                'entries_scraped': 0
            }

    def scrape_all_brands(self, update_db: bool = True) -> List[Dict]:
        """
        Scrape size charts for all available brands.

        Args:
            update_db: Whether to update database with results

        Returns:
            List of scraping results for each brand
        """
        scrapers = self.get_available_scrapers()
        results = []

        for brand_name in scrapers.keys():
            result = self.scrape_brand(brand_name, update_db=update_db)
            results.append(result)

        return results

    def scrape_custom_url(
        self,
        brand_name: str,
        url: str,
        category: str = 'tops',
        gender: str = 'unisex',
        region: str = 'US',
        update_db: bool = True
    ) -> Dict:
        """
        Scrape a custom URL using the generic scraper.

        Useful for brands that don't have dedicated scrapers yet.

        Args:
            brand_name: Name of the brand
            url: URL of the size chart page
            category: Product category
            gender: Gender (male/female/unisex)
            region: Region (US/EU/UK/etc)
            update_db: Whether to update database

        Returns:
            Scraping result dict
        """
        logger.info(f"Scraping custom URL for {brand_name}: {url}")

        try:
            scraper = GenericScraper(
                brand_name=brand_name,
                urls=[{
                    'url': url,
                    'category': category,
                    'gender': gender,
                    'region': region
                }]
            )

            charts = scraper.scrape()

            result = {
                'brand': brand_name,
                'success': True,
                'entries_scraped': len(charts)
            }

            if update_db:
                saved_count = self._update_database(brand_name, charts)
                result['entries_saved'] = saved_count

            return result

        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return {
                'brand': brand_name,
                'success': False,
                'error': str(e),
                'entries_scraped': 0
            }

    def _update_database(self, brand_name: str, charts: List[Dict]) -> int:
        """
        Update database with scraped size charts.

        Strategy (ADDITIVE - NO DELETION):
        1. Check if entry already exists (by brand, product_url, size)
        2. If exists → Skip (keep existing data)
        3. If new → Insert

        Args:
            brand_name: Brand name
            charts: List of size chart entries

        Returns:
            Number of entries saved
        """
        logger.info(f"Updating database for {brand_name} (additive mode - no deletion)")

        from app.models import SizeChart

        saved_count = 0
        skipped_count = 0

        for chart in charts:
            try:
                # NEW: 1 row per product approach
                # Check uniqueness by: brand + product_url (or product_name if no URL)
                product_url = chart.get('product_url')
                product_name = chart.get('product_name')
                category = chart.get('category')

                # Check if this product already exists
                query = self.db.query(SizeChart).filter(
                    SizeChart.brand == brand_name,
                    SizeChart.category == category
                )

                # Add product-specific filters if available
                if product_url:
                    query = query.filter(SizeChart.product_url == product_url)
                elif product_name:
                    query = query.filter(SizeChart.product_name == product_name)

                existing = query.first()

                if existing:
                    # Product already exists, skip
                    skipped_count += 1
                    logger.debug(f"Skipped existing product: {brand_name} - {product_name or product_url}")
                else:
                    # New product, insert it
                    logger.debug(f"Inserting product with keys: {list(chart.keys())}")
                    logger.debug(f"size_chart_json type: {type(chart.get('size_chart_json'))}")
                    self.repo.add_size_chart_entry(**chart)
                    saved_count += 1
                    logger.debug(f"Inserted new product: {brand_name} - {product_name or product_url}")

            except Exception as e:
                logger.error(f"Error processing chart entry for {brand_name}: {e}")
                logger.error(f"Chart keys: {list(chart.keys())}")
                logger.error(f"Chart data: {chart}")
                import traceback
                logger.error(traceback.format_exc())
                continue

        self.db.commit()
        logger.info(f"Database update complete: {saved_count} new entries saved, {skipped_count} existing entries skipped")

        return saved_count

    def get_scraping_stats(self) -> Dict:
        """
        Get statistics about scraped size charts in database.

        Returns:
            Dict with:
                - total_brands: int
                - total_entries: int
                - brands: List[str]
                - last_updated: datetime (if tracked)
        """
        from app.models import SizeChart

        total_entries = self.db.query(SizeChart).count()

        brands = self.db.query(SizeChart.brand).distinct().all()
        brands = [b[0] for b in brands]

        stats = {
            'total_brands': len(brands),
            'total_entries': total_entries,
            'brands': brands
        }

        # Per-brand stats
        brand_stats = {}
        for brand in brands:
            count = self.db.query(SizeChart).filter(
                SizeChart.brand == brand
            ).count()
            brand_stats[brand] = count

        stats['by_brand'] = brand_stats

        return stats
