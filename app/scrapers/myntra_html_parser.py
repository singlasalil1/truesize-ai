"""
Myntra HTML Parser - Parse size charts from saved HTML files.

This parser works with HTML files saved manually from Myntra product pages,
bypassing the need for automated scraping which is blocked by anti-bot protection.
"""
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MyntraHTMLParser:
    """
    Parse Myntra size charts from saved HTML files.

    Usage:
        parser = MyntraHTMLParser()

        # From file
        charts = parser.parse_html_file("myntra_product.html", brand="Nike")

        # From HTML string
        charts = parser.parse_html_string(html_content, brand="Nike")
    """

    @staticmethod
    def clean_measurement(text: str) -> Optional[int]:
        """
        Clean and convert measurement text to integer (cm).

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

        # Handle fractions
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
            Normalized size
        """
        size = size.strip().upper()

        # For bottoms (jeans, pants), keep numeric sizes as-is (28, 30, 32, etc.)
        if category.lower() in ['bottoms', 'jeans', 'pants', 'trousers']:
            # Numeric sizes for bottoms are waist sizes - keep them!
            if size.isdigit():
                return size
            # Also keep sizes like "28W", "30W" - just remove the W
            if size.endswith('W') and size[:-1].isdigit():
                return size[:-1]
            return size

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

        return size

    def parse_html_file(
        self,
        file_path: str,
        brand: str,
        category: str = "tops",
        product_type: str = None,
        gender: str = "unisex",
        region: str = "IN"
    ) -> List[Dict]:
        """
        Parse size chart from a saved HTML file.

        Args:
            file_path: Path to HTML file
            brand: Brand name
            category: Product category
            product_type: Product type (e.g., t-shirt, jeans, etc.)
            gender: Gender (male/female/unisex)
            region: Region code (IN for India)

        Returns:
            List of size chart entries
        """
        path = Path(file_path)

        if not path.exists():
            logger.error(f"File not found: {file_path}")
            return []

        with open(path, 'r', encoding='utf-8') as f:
            html_content = f.read()

        logger.info(f"Parsing HTML file: {file_path} ({len(html_content)} bytes)")

        return self.parse_html_string(html_content, brand, category, product_type, gender, region)

    def parse_html_string(
        self,
        html_content: str,
        brand: str,
        category: str = "tops",
        product_type: str = None,
        gender: str = "unisex",
        region: str = "IN"
    ) -> List[Dict]:
        """
        Parse size chart from HTML string.

        Args:
            html_content: HTML content as string
            brand: Brand name
            category: Product category
            product_type: Product type (e.g., t-shirt, jeans, etc.)
            gender: Gender (male/female/unisex)
            region: Region code

        Returns:
            List of size chart entries
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        size_entries = []

        # Find all tables
        tables = soup.find_all('table')
        logger.info(f"Found {len(tables)} tables in HTML")

        for table_idx, table in enumerate(tables):
            # Check if this looks like a size chart table
            all_text = table.get_text().lower()

            if not any(keyword in all_text for keyword in ['size', 'chest', 'waist', 'hip', 'shoulder', 'bust']):
                logger.debug(f"Table {table_idx} doesn't look like a size chart, skipping")
                continue

            logger.info(f"Parsing table {table_idx} as size chart")

            # Get all rows
            rows = table.find_all('tr')

            if len(rows) < 2:
                logger.debug(f"Table {table_idx} has too few rows")
                continue

            # Find header row
            header_row = None
            header_row_idx = 0

            for idx, row in enumerate(rows):
                cells = row.find_all(['th', 'td'])
                cell_texts = [cell.get_text(strip=True).lower() for cell in cells]

                if any('size' in text for text in cell_texts):
                    header_row = cell_texts
                    header_row_idx = idx
                    logger.info(f"Found header row at index {idx}: {header_row}")
                    break

            if not header_row:
                logger.warning(f"No header row found in table {table_idx}")
                continue

            # Find column indices
            size_idx = next((i for i, h in enumerate(header_row) if 'size' in h and 'brand' not in h), None)

            # Chest/Bust (tops, dresses)
            chest_idx = next((i for i, h in enumerate(header_row) if 'chest' in h or 'bust' in h), None)

            # Waist - handle both "Waist" and "To Fit Waist" (common in bottoms)
            waist_idx = next((i for i, h in enumerate(header_row) if 'waist' in h), None)

            # Hips - handle both "Hip" and "Hips"
            hip_idx = next((i for i, h in enumerate(header_row) if 'hip' in h), None)

            # Shoulder (tops)
            shoulder_idx = next((i for i, h in enumerate(header_row) if 'shoulder' in h), None)

            # Sleeve (tops)
            sleeve_idx = next((i for i, h in enumerate(header_row) if 'sleeve' in h), None)

            # Inseam - handle "Inseam", "Inseam Length" (bottoms)
            inseam_idx = next((i for i, h in enumerate(header_row) if 'inseam' in h or ('length' in h and 'inseam' in header_row[i-1] if i > 0 else False)), None)

            # Front length (tops)
            front_length_idx = next((i for i, h in enumerate(header_row) if 'front' in h and 'length' in h), None)

            logger.info(f"Column indices - Size: {size_idx}, Chest: {chest_idx}, Waist: {waist_idx}, Hip: {hip_idx}")

            # Parse data rows
            entries_from_table = 0
            for row_idx, row in enumerate(rows[header_row_idx + 1:], start=header_row_idx + 1):
                cells = row.find_all(['td', 'th'])

                if len(cells) <= 1:
                    continue

                cell_texts = [cell.get_text(strip=True) for cell in cells]

                # Skip header rows
                if any('size' in text.lower() for text in cell_texts):
                    continue

                # Extract size
                if size_idx is not None and size_idx < len(cell_texts):
                    size_raw = cell_texts[size_idx]
                    size = self.normalize_size(size_raw, category)

                    if not size or len(size) > 10:  # Sanity check
                        continue

                    entry = {
                        'brand': brand,
                        'category': category,
                        'product_type': product_type,
                        'size': size,
                        'gender': gender,
                        'region': region
                    }

                    # Extract measurements
                    if chest_idx is not None and chest_idx < len(cell_texts):
                        chest_cm = self.clean_measurement(cell_texts[chest_idx])
                        if chest_cm:
                            entry['chest_cm'] = chest_cm

                    if waist_idx is not None and waist_idx < len(cell_texts):
                        waist_cm = self.clean_measurement(cell_texts[waist_idx])
                        if waist_cm:
                            entry['waist_cm'] = waist_cm

                    if hip_idx is not None and hip_idx < len(cell_texts):
                        hip_cm = self.clean_measurement(cell_texts[hip_idx])
                        if hip_cm:
                            entry['hip_cm'] = hip_cm

                    if shoulder_idx is not None and shoulder_idx < len(cell_texts):
                        shoulder_cm = self.clean_measurement(cell_texts[shoulder_idx])
                        if shoulder_cm:
                            entry['shoulder_cm'] = shoulder_cm

                    if sleeve_idx is not None and sleeve_idx < len(cell_texts):
                        sleeve_cm = self.clean_measurement(cell_texts[sleeve_idx])
                        if sleeve_cm:
                            entry['sleeve_cm'] = sleeve_cm

                    if inseam_idx is not None and inseam_idx < len(cell_texts):
                        inseam_cm = self.clean_measurement(cell_texts[inseam_idx])
                        if inseam_cm:
                            entry['inseam_cm'] = inseam_cm

                    if front_length_idx is not None and front_length_idx < len(cell_texts):
                        front_length_cm = self.clean_measurement(cell_texts[front_length_idx])
                        if front_length_cm:
                            entry['front_length_cm'] = front_length_cm

                    # Only add if we have at least one measurement
                    if any(key.endswith('_cm') for key in entry.keys()):
                        size_entries.append(entry)
                        entries_from_table += 1
                        logger.debug(f"Added entry: {entry}")

            logger.info(f"Extracted {entries_from_table} entries from table {table_idx}")

        logger.info(f"Total size chart entries extracted: {len(size_entries)}")
        return size_entries


# CLI usage
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: python myntra_html_parser.py <html_file> <brand_name> [category] [product_type] [gender] [region]")
        print("Example: python myntra_html_parser.py myntra_nike.html Nike tops t-shirt male IN")
        sys.exit(1)

    html_file = sys.argv[1]
    brand = sys.argv[2]
    category = sys.argv[3] if len(sys.argv) > 3 else "tops"
    product_type = sys.argv[4] if len(sys.argv) > 4 else None
    gender = sys.argv[5] if len(sys.argv) > 5 else "unisex"
    region = sys.argv[6] if len(sys.argv) > 6 else "IN"

    parser = MyntraHTMLParser()
    results = parser.parse_html_file(html_file, brand, category, product_type, gender, region)

    print(f"\n{'='*70}")
    print(f"Parsed Size Chart for {brand}")
    print(f"{'='*70}\n")

    if results:
        print(f"Found {len(results)} size entries:\n")
        for entry in results:
            print(f"Size {entry['size']}:")
            if entry.get('chest_cm'):
                print(f"  Chest: {entry['chest_cm']} cm")
            if entry.get('waist_cm'):
                print(f"  Waist: {entry['waist_cm']} cm")
            if entry.get('hip_cm'):
                print(f"  Hip: {entry['hip_cm']} cm")
            print()
    else:
        print("No size chart entries found.")
        print("\nMake sure the HTML file contains a size chart table.")
