"""
Base scraper class for size chart extraction.

Provides common functionality for all brand-specific scrapers.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """
    Abstract base class for brand size chart scrapers.

    Each brand scraper should inherit from this and implement:
    - get_size_chart_urls(): Return URLs to scrape
    - parse_size_chart(): Parse HTML and extract size data
    """

    def __init__(self, brand_name: str):
        """
        Initialize scraper.

        Args:
            brand_name: Name of the brand (e.g., "H&M", "Zara")
        """
        self.brand_name = brand_name
        self.session = requests.Session()

        # Set realistic headers to avoid being blocked
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        })

        # Rate limiting
        self.request_delay = 2  # seconds between requests
        self.last_request_time = 0

    def _rate_limit(self):
        """Implement rate limiting between requests."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time

        if time_since_last < self.request_delay:
            sleep_time = self.request_delay - time_since_last
            logger.info(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)

        self.last_request_time = time.time()

    def fetch_page(self, url: str, timeout: int = 10) -> Optional[BeautifulSoup]:
        """
        Fetch a web page and return BeautifulSoup object.

        Args:
            url: URL to fetch
            timeout: Request timeout in seconds

        Returns:
            BeautifulSoup object or None if fetch failed
        """
        self._rate_limit()

        try:
            logger.info(f"Fetching: {url}")
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()

            return BeautifulSoup(response.content, 'html.parser')

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching {url}: {e}")
            return None

    @abstractmethod
    def get_size_chart_urls(self) -> List[Dict[str, str]]:
        """
        Get list of size chart URLs to scrape.

        Returns:
            List of dicts with keys: 'url', 'category', 'gender', 'region'

        Example:
            [
                {
                    'url': 'https://www2.hm.com/en_us/customer-service/size-guide.html',
                    'category': 'tops',
                    'gender': 'male',
                    'region': 'US'
                }
            ]
        """
        pass

    @abstractmethod
    def parse_size_chart(self, soup: BeautifulSoup, metadata: Dict) -> List[Dict]:
        """
        Parse size chart from HTML.

        Args:
            soup: BeautifulSoup object of the page
            metadata: Additional metadata (category, gender, region)

        Returns:
            List of size chart entries, each with:
                - brand: str
                - category: str
                - size: str
                - chest_cm: int (optional)
                - waist_cm: int (optional)
                - hip_cm: int (optional)
                - gender: str
                - region: str

        Example:
            [
                {
                    'brand': 'H&M',
                    'category': 'tops',
                    'size': 'M',
                    'chest_cm': 97,
                    'waist_cm': 84,
                    'gender': 'male',
                    'region': 'US'
                }
            ]
        """
        pass

    def scrape(self) -> List[Dict]:
        """
        Main scraping method. Fetches all size charts for the brand.

        Returns:
            List of all size chart entries
        """
        all_charts = []

        logger.info(f"Starting scrape for {self.brand_name}")

        # Get URLs to scrape
        urls_to_scrape = self.get_size_chart_urls()

        for url_info in urls_to_scrape:
            url = url_info['url']
            metadata = {
                'category': url_info.get('category', 'tops'),
                'gender': url_info.get('gender', 'unisex'),
                'region': url_info.get('region', 'US')
            }

            # Fetch page
            soup = self.fetch_page(url)

            if soup is None:
                logger.warning(f"Skipping {url} - fetch failed")
                continue

            # Parse size chart
            try:
                charts = self.parse_size_chart(soup, metadata)
                all_charts.extend(charts)
                logger.info(f"Extracted {len(charts)} sizes from {url}")
            except Exception as e:
                logger.error(f"Error parsing {url}: {e}")
                continue

        logger.info(f"Scraping complete. Total entries: {len(all_charts)}")
        return all_charts

    @staticmethod
    def clean_measurement(text: str) -> Optional[int]:
        """
        Clean and convert measurement text to integer (cm).

        Handles formats like:
        - "97 cm"
        - "97cm"
        - "38 in" (converts to cm)
        - "97-100" (takes first value)

        Args:
            text: Measurement text

        Returns:
            Measurement in cm as integer, or None if parsing failed
        """
        if not text:
            return None

        text = text.strip().lower()

        # Remove common units and whitespace
        text = text.replace('cm', '').replace('in', '').replace('"', '').strip()

        # Handle ranges (e.g., "97-100" -> 97)
        if '-' in text:
            text = text.split('-')[0].strip()

        # Handle fractions (e.g., "38 1/2" -> 38.5)
        if '/' in text:
            parts = text.split()
            if len(parts) == 2:
                whole = float(parts[0])
                frac_parts = parts[1].split('/')
                if len(frac_parts) == 2:
                    text = str(whole + float(frac_parts[0]) / float(frac_parts[1]))

        try:
            value = float(text)

            # If value is too small, might be in inches
            if value < 50:
                value = value * 2.54  # Convert inches to cm

            return int(round(value))

        except ValueError:
            logger.warning(f"Could not parse measurement: {text}")
            return None

    @staticmethod
    def normalize_size(size: str, category: str = "tops") -> str:
        """
        Normalize size labels based on category.

        Args:
            size: Raw size text
            category: Product category (tops, bottoms, dresses)

        Returns:
            Normalized size (e.g., "XS", "S", "M", "L", "XL" for tops; "28", "30", "32" for bottoms)
        """
        size = size.strip().upper()

        # For bottoms (jeans, pants), keep numeric sizes as-is (28, 30, 32, etc.)
        # These are waist sizes and should NOT be converted to S, M, L
        if category.lower() in ['bottoms', 'jeans', 'pants', 'trousers']:
            # Numeric sizes for bottoms are waist sizes - keep them!
            if size.isdigit():
                return size
            # Also keep sizes like "28W", "30W" - just remove the W
            if size.endswith('W') and size[:-1].isdigit():
                return size[:-1]
            # Remove extra whitespace
            return ' '.join(size.split())

        # For tops, dresses - convert numeric to letter sizes
        # Handle numeric sizes
        size_map = {
            '0': 'XXS', '2': 'XS', '4': 'S', '6': 'S',
            '8': 'M', '10': 'M', '12': 'L', '14': 'L',
            '16': 'XL', '18': 'XL', '20': 'XXL'
        }

        if size in size_map:
            return size_map[size]

        # Handle European sizes (for tops/dresses only)
        if size.isdigit() and int(size) >= 30:
            eu_size = int(size)
            if eu_size <= 42:
                return 'XS'
            elif eu_size <= 46:
                return 'S'
            elif eu_size <= 50:
                return 'M'
            elif eu_size <= 54:
                return 'L'
            elif eu_size <= 58:
                return 'XL'
            else:
                return 'XXL'

        # Remove extra whitespace
        size = ' '.join(size.split())

        return size
