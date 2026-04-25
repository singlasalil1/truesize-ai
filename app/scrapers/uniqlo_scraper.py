"""
Uniqlo size chart scraper.

Scrapes size charts from Uniqlo's official website.
"""
from typing import List, Dict
from bs4 import BeautifulSoup
from app.scrapers.base_scraper import BaseScraper
import logging
import json
import re

logger = logging.getLogger(__name__)


class UniqloScraper(BaseScraper):
    """Scraper for Uniqlo size charts."""

    def __init__(self):
        super().__init__("Uniqlo")

    def get_size_chart_urls(self) -> List[Dict[str, str]]:
        """Get Uniqlo size chart URLs."""
        return [
            {
                'url': 'https://www.uniqlo.com/us/en/size-charts/mens-tops',
                'category': 'tops',
                'gender': 'male',
                'region': 'US'
            },
        ]

    def parse_size_chart(self, soup: BeautifulSoup, metadata: Dict) -> List[Dict]:
        """
        Parse Uniqlo size chart from HTML.

        Uniqlo often uses structured tables or JSON-LD data.
        """
        charts = []

        # Method 1: Try to find JSON-LD data (Uniqlo sometimes embeds data)
        json_ld_scripts = soup.find_all('script', {'type': 'application/ld+json'})
        for script in json_ld_scripts:
            try:
                data = json.loads(script.string)
                # Process if it contains size chart data
                # This structure varies, so this is a placeholder
            except:
                pass

        # Method 2: Parse HTML tables
        tables = soup.find_all('table')

        for table in tables:
            # Find headers
            headers = table.find_all('th')
            if not headers:
                headers = table.find('tr')
                if headers:
                    headers = headers.find_all(['th', 'td'])

            if not headers:
                continue

            header_text = [h.get_text().strip().lower() for h in headers]

            # Find column indices
            size_idx = None
            chest_idx = None
            waist_idx = None

            for i, header in enumerate(header_text):
                if header in ['size', 'us size', 'us']:
                    size_idx = i
                if 'chest' in header or 'bust' in header:
                    chest_idx = i
                if 'waist' in header:
                    waist_idx = i

            if size_idx is None:
                continue

            # Parse data rows
            rows = table.find_all('tr')

            for row in rows[1:]:  # Skip header row
                cells = row.find_all(['td', 'th'])

                if len(cells) <= size_idx:
                    continue

                size_text = cells[size_idx].get_text().strip()

                if not size_text or 'size' in size_text.lower():
                    continue

                chest_cm = None
                waist_cm = None

                if chest_idx is not None and len(cells) > chest_idx:
                    chest_cm = self.clean_measurement(cells[chest_idx].get_text())

                if waist_idx is not None and len(cells) > waist_idx:
                    waist_cm = self.clean_measurement(cells[waist_idx].get_text())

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
