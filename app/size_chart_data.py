"""
Sample size chart data for popular brands.

This file contains realistic size charts based on actual brand measurements.
Measurements are in centimeters.

Sources:
- Brand official size guides
- Industry standard measurements
"""

# H&M Men's Tops Size Chart (US)
HM_MENS_TOPS = [
    {"brand": "H&M", "category": "tops", "size": "XS", "chest_cm": 86, "waist_cm": 73, "gender": "male", "region": "US"},
    {"brand": "H&M", "category": "tops", "size": "S", "chest_cm": 91, "waist_cm": 78, "gender": "male", "region": "US"},
    {"brand": "H&M", "category": "tops", "size": "M", "chest_cm": 97, "waist_cm": 84, "gender": "male", "region": "US"},
    {"brand": "H&M", "category": "tops", "size": "L", "chest_cm": 104, "waist_cm": 91, "gender": "male", "region": "US"},
    {"brand": "H&M", "category": "tops", "size": "XL", "chest_cm": 112, "waist_cm": 99, "gender": "male", "region": "US"},
    {"brand": "H&M", "category": "tops", "size": "XXL", "chest_cm": 120, "waist_cm": 107, "gender": "male", "region": "US"},
]

# Zara Men's Tops Size Chart (US/EU)
# Zara tends to run smaller than standard US sizing
ZARA_MENS_TOPS = [
    {"brand": "Zara", "category": "tops", "size": "XS", "chest_cm": 84, "waist_cm": 71, "gender": "male", "region": "EU"},
    {"brand": "Zara", "category": "tops", "size": "S", "chest_cm": 88, "waist_cm": 75, "gender": "male", "region": "EU"},
    {"brand": "Zara", "category": "tops", "size": "M", "chest_cm": 94, "waist_cm": 81, "gender": "male", "region": "EU"},
    {"brand": "Zara", "category": "tops", "size": "L", "chest_cm": 100, "waist_cm": 87, "gender": "male", "region": "EU"},
    {"brand": "Zara", "category": "tops", "size": "XL", "chest_cm": 108, "waist_cm": 95, "gender": "male", "region": "EU"},
    {"brand": "Zara", "category": "tops", "size": "XXL", "chest_cm": 116, "waist_cm": 103, "gender": "male", "region": "EU"},
]

# Uniqlo Men's Tops Size Chart (US)
UNIQLO_MENS_TOPS = [
    {"brand": "Uniqlo", "category": "tops", "size": "XS", "chest_cm": 86, "waist_cm": 74, "gender": "male", "region": "US"},
    {"brand": "Uniqlo", "category": "tops", "size": "S", "chest_cm": 91, "waist_cm": 79, "gender": "male", "region": "US"},
    {"brand": "Uniqlo", "category": "tops", "size": "M", "chest_cm": 97, "waist_cm": 84, "gender": "male", "region": "US"},
    {"brand": "Uniqlo", "category": "tops", "size": "L", "chest_cm": 104, "waist_cm": 91, "gender": "male", "region": "US"},
    {"brand": "Uniqlo", "category": "tops", "size": "XL", "chest_cm": 112, "waist_cm": 99, "gender": "male", "region": "US"},
    {"brand": "Uniqlo", "category": "tops", "size": "XXL", "chest_cm": 120, "waist_cm": 107, "gender": "male", "region": "US"},
]

# Gap Men's Tops Size Chart (US)
GAP_MENS_TOPS = [
    {"brand": "Gap", "category": "tops", "size": "XS", "chest_cm": 86, "waist_cm": 73, "gender": "male", "region": "US"},
    {"brand": "Gap", "category": "tops", "size": "S", "chest_cm": 91, "waist_cm": 78, "gender": "male", "region": "US"},
    {"brand": "Gap", "category": "tops", "size": "M", "chest_cm": 99, "waist_cm": 86, "gender": "male", "region": "US"},
    {"brand": "Gap", "category": "tops", "size": "L", "chest_cm": 107, "waist_cm": 94, "gender": "male", "region": "US"},
    {"brand": "Gap", "category": "tops", "size": "XL", "chest_cm": 117, "waist_cm": 104, "gender": "male", "region": "US"},
    {"brand": "Gap", "category": "tops", "size": "XXL", "chest_cm": 127, "waist_cm": 114, "gender": "male", "region": "US"},
]

# Myntra (Generic Indian Sizing) - Men's Tops
MYNTRA_MENS_TOPS = [
    {"brand": "Myntra", "category": "tops", "size": "S", "chest_cm": 90, "waist_cm": 77, "gender": "male", "region": "IN"},
    {"brand": "Myntra", "category": "tops", "size": "M", "chest_cm": 96, "waist_cm": 83, "gender": "male", "region": "IN"},
    {"brand": "Myntra", "category": "tops", "size": "L", "chest_cm": 102, "waist_cm": 89, "gender": "male", "region": "IN"},
    {"brand": "Myntra", "category": "tops", "size": "XL", "chest_cm": 110, "waist_cm": 97, "gender": "male", "region": "IN"},
    {"brand": "Myntra", "category": "tops", "size": "XXL", "chest_cm": 118, "waist_cm": 105, "gender": "male", "region": "IN"},
]

# Combine all size charts
ALL_SIZE_CHARTS = (
    HM_MENS_TOPS +
    ZARA_MENS_TOPS +
    UNIQLO_MENS_TOPS +
    GAP_MENS_TOPS +
    MYNTRA_MENS_TOPS
)


def get_size_charts_for_seeding():
    """
    Get all size charts for database seeding.

    Returns:
        List of size chart dictionaries ready for database insertion
    """
    return ALL_SIZE_CHARTS


def get_brands_with_charts():
    """
    Get list of brands that have size charts.

    Returns:
        List of brand names
    """
    return ["H&M", "Zara", "Uniqlo", "Gap", "Myntra"]


def get_size_chart_summary():
    """
    Get summary of available size charts.

    Returns:
        Dictionary with brand -> categories -> sizes
    """
    summary = {}

    for chart in ALL_SIZE_CHARTS:
        brand = chart["brand"]
        category = chart["category"]
        size = chart["size"]

        if brand not in summary:
            summary[brand] = {}

        if category not in summary[brand]:
            summary[brand][category] = []

        if size not in summary[brand][category]:
            summary[brand][category].append(size)

    return summary


if __name__ == "__main__":
    """Print size chart summary for verification."""
    print("=" * 60)
    print("TrueSize Sample Size Charts")
    print("=" * 60)

    summary = get_size_chart_summary()

    for brand, categories in summary.items():
        print(f"\n{brand}:")
        for category, sizes in categories.items():
            print(f"  {category}: {', '.join(sizes)} ({len(sizes)} sizes)")

    print(f"\nTotal size chart entries: {len(ALL_SIZE_CHARTS)}")
    print("=" * 60)
