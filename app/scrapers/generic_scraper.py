"""
Generic size chart scraper.

Attempts to extract size charts from any brand website using
common patterns and heuristics.
"""
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from app.scrapers.base_scraper import BaseScraper
import logging
import re

logger = logging.getLogger(__name__)


class GenericScraper(BaseScraper):
    """
    Generic scraper that can attempt to extract size charts from any website.

    Uses heuristics to identify and parse size chart tables.
    """

    def __init__(self, brand_name: str, urls: List[Dict[str, str]]):
        """
        Initialize generic scraper.

        Args:
            brand_name: Name of the brand
            urls: List of URL configurations to scrape
        """
        super().__init__(brand_name)
        self.urls = urls

    def get_size_chart_urls(self) -> List[Dict[str, str]]:
        """Return provided URLs."""
        return self.urls

    def parse_size_chart(self, soup: BeautifulSoup, metadata: Dict) -> List[Dict]:
        """
        Parse size chart using generic heuristics.

        Attempts multiple strategies to find and parse size chart data.
        """
        charts = []

        # Strategy 1: Look for tables with size-related content
        charts.extend(self._parse_tables(soup, metadata))

        # Strategy 2: Look for structured lists (dl, ul)
        charts.extend(self._parse_lists(soup, metadata))

        return charts

    def _parse_tables(self, soup: BeautifulSoup, metadata: Dict) -> List[Dict]:
        """Parse size charts from HTML tables."""
        charts = []
        tables = soup.find_all('table')

        for table in tables:
            # Get all text in table to check if it's size-related
            table_text = table.get_text().lower()

            # Skip if doesn't look like a size chart
            size_keywords = ['size', 'chest', 'waist', 'bust', 'hip']
            if not any(keyword in table_text for keyword in size_keywords):
                continue

            # Try to parse as standard table
            parsed = self._parse_standard_table(table, metadata)
            charts.extend(parsed)

        return charts

    def _parse_standard_table(self, table, metadata: Dict) -> List[Dict]:
        """Parse a standard HTML table with headers."""
        charts = []

        # Find header row
        header_row = table.find('thead')
        if header_row:
            header_row = header_row.find('tr')
        else:
            # Try first row
            header_row = table.find('tr')

        if not header_row:
            return charts

        # Extract headers
        headers = header_row.find_all(['th', 'td'])
        header_text = [h.get_text().strip().lower() for h in headers]

        # Identify columns
        size_idx = self._find_column_index(header_text, ['size', 'us', 'us size'])
        chest_idx = self._find_column_index(header_text, ['chest', 'bust'])
        waist_idx = self._find_column_index(header_text, ['waist'])
        hip_idx = self._find_column_index(header_text, ['hip', 'hips'])

        if size_idx is None:
            return charts

        # Parse data rows
        body = table.find('tbody')
        rows = body.find_all('tr') if body else table.find_all('tr')[1:]

        for row in rows:
            cells = row.find_all(['td', 'th'])

            if len(cells) <= size_idx:
                continue

            size_text = cells[size_idx].get_text().strip()

            # Skip header-like rows
            if not size_text or any(keyword in size_text.lower() for keyword in ['size', 'us', 'eu']):
                continue

            # Extract measurements
            chart_entry = {
                'brand': self.brand_name,
                'category': metadata['category'],
                'size': self.normalize_size(size_text),
                'gender': metadata['gender'],
                'region': metadata['region']
            }

            # Add measurements if available
            if chest_idx is not None and len(cells) > chest_idx:
                chest_cm = self.clean_measurement(cells[chest_idx].get_text())
                if chest_cm:
                    chart_entry['chest_cm'] = chest_cm

            if waist_idx is not None and len(cells) > waist_idx:
                waist_cm = self.clean_measurement(cells[waist_idx].get_text())
                if waist_cm:
                    chart_entry['waist_cm'] = waist_cm

            if hip_idx is not None and len(cells) > hip_idx:
                hip_cm = self.clean_measurement(cells[hip_idx].get_text())
                if hip_cm:
                    chart_entry['hip_cm'] = hip_cm

            # Only add if we have at least one measurement
            if any(key.endswith('_cm') for key in chart_entry.keys()):
                charts.append(chart_entry)

        return charts

    def _parse_lists(self, soup: BeautifulSoup, metadata: Dict) -> List[Dict]:
        """Parse size charts from definition lists or structured lists."""
        # This is a placeholder for future enhancement
        # Could parse <dl>, <ul> structures that some sites use
        return []

    def _find_column_index(self, headers: List[str], keywords: List[str]) -> Optional[int]:
        """
        Find index of column matching any of the keywords.

        Args:
            headers: List of header texts (lowercase)
            keywords: List of keywords to match

        Returns:
            Index of matching column, or None
        """
        for i, header in enumerate(headers):
            for keyword in keywords:
                if keyword in header:
                    return i
        return None
