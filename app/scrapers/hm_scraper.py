"""
H&M size chart scraper.

Scrapes size charts from H&M's official website.
"""
from typing import List, Dict
from bs4 import BeautifulSoup
from app.scrapers.base_scraper import BaseScraper
import logging

logger = logging.getLogger(__name__)


class HMScraper(BaseScraper):
    """Scraper for H&M size charts."""

    def __init__(self):
        super().__init__("H&M")

    def get_size_chart_urls(self) -> List[Dict[str, str]]:
        """Get H&M size chart URLs."""
        return [
            {
                'url': 'https://www2.hm.com/en_us/customer-service/sizeguide/mens.html',
                'category': 'tops',
                'gender': 'male',
                'region': 'US'
            },
            # Add more categories as needed
            # {
            #     'url': 'https://www2.hm.com/en_us/customer-service/sizeguide/ladies.html',
            #     'category': 'tops',
            #     'gender': 'female',
            #     'region': 'US'
            # },
        ]

    def parse_size_chart(self, soup: BeautifulSoup, metadata: Dict) -> List[Dict]:
        """
        Parse H&M size chart from HTML.

        H&M typically uses tables for size charts with headers like:
        Size | Chest (in) | Waist (in) | etc.
        """
        charts = []

        # Try to find size chart table
        # H&M often uses specific CSS classes, but these change
        # So we'll look for tables with size-related headers

        tables = soup.find_all('table')

        for table in tables:
            # Look for table headers
            headers = table.find_all('th')
            if not headers:
                continue

            header_text = [h.get_text().strip().lower() for h in headers]

            # Check if this looks like a size chart
            if 'size' not in ' '.join(header_text):
                continue

            # Find column indices
            size_idx = None
            chest_idx = None
            waist_idx = None

            for i, header in enumerate(header_text):
                if 'size' in header:
                    size_idx = i
                if 'chest' in header or 'bust' in header:
                    chest_idx = i
                if 'waist' in header:
                    waist_idx = i

            if size_idx is None:
                continue

            # Parse rows
            rows = table.find_all('tr')

            for row in rows:
                cells = row.find_all(['td', 'th'])

                if len(cells) <= size_idx:
                    continue

                size_text = cells[size_idx].get_text().strip()

                # Skip header rows
                if not size_text or 'size' in size_text.lower():
                    continue

                # Get measurements
                chest_cm = None
                waist_cm = None

                if chest_idx is not None and len(cells) > chest_idx:
                    chest_cm = self.clean_measurement(cells[chest_idx].get_text())

                if waist_idx is not None and len(cells) > waist_idx:
                    waist_cm = self.clean_measurement(cells[waist_idx].get_text())

                # Only add if we have at least one measurement
                if chest_cm or waist_cm:
                    charts.append({
                        'brand': self.brand_name,
                        'category': metadata['category'],
                        'size': self.normalize_size(size_text),
                        'chest_cm': chest_cm,
                        'waist_cm': waist_cm,
                        'gender': metadata['gender'],
                        'region': metadata['region']
                    })

        return charts
