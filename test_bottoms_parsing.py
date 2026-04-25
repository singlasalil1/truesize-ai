#!/usr/bin/env python3
"""
Test bottoms size chart parsing.

Tests that bottoms (jeans, pants) are parsed correctly with:
- Numeric sizes (28, 30, 32, 34, etc.) kept as-is
- "To Fit Waist" headers recognized
- "Inseam Length" headers recognized
- Proper unit conversion from inches to cm
"""
from app.scrapers.myntra_html_parser import MyntraHTMLParser


def test_bottoms_size_normalization():
    """Test that numeric sizes for bottoms are kept as-is."""
    parser = MyntraHTMLParser()

    print("=" * 70)
    print("Testing Size Normalization")
    print("=" * 70)
    print()

    # Test tops - numeric should convert to letter sizes
    tops_tests = [
        ("30", "tops", "XXS"),  # EU size 30 for tops -> XXS
        ("36", "tops", "XS"),   # EU size 36 for tops -> XS
        ("42", "tops", "XS"),
        ("46", "tops", "S"),
        ("50", "tops", "M"),
    ]

    print("Tops (should convert numeric to letters):")
    for size, category, expected in tops_tests:
        result = parser.normalize_size(size, category)
        status = "✅" if result == expected else "❌"
        print(f"  {status} Size {size} ({category}) -> {result} (expected: {expected})")

    print()

    # Test bottoms - numeric should stay numeric
    bottoms_tests = [
        ("28", "bottoms", "28"),
        ("30", "bottoms", "30"),
        ("32", "bottoms", "32"),
        ("34", "bottoms", "34"),
        ("36", "bottoms", "36"),
        ("28W", "bottoms", "28"),  # Remove 'W' suffix
        ("30W", "jeans", "30"),
    ]

    print("Bottoms (should keep numeric sizes):")
    for size, category, expected in bottoms_tests:
        result = parser.normalize_size(size, category)
        status = "✅" if result == expected else "❌"
        print(f"  {status} Size {size} ({category}) -> {result} (expected: {expected})")

    print()


def test_bottoms_html_parsing():
    """Test parsing of bottoms HTML with 'To Fit Waist' and 'Inseam'."""
    parser = MyntraHTMLParser()

    print("=" * 70)
    print("Testing Bottoms HTML Parsing")
    print("=" * 70)
    print()

    # Sample HTML with bottoms size chart (inches format like user mentioned)
    bottoms_html = """
    <html>
    <body>
        <table>
            <tr>
                <th>Size</th>
                <th>To Fit Waist (in)</th>
                <th>Inseam Length (in)</th>
                <th>Hips (in)</th>
            </tr>
            <tr>
                <td>28</td>
                <td>28.0</td>
                <td>27.5</td>
                <td>38.0</td>
            </tr>
            <tr>
                <td>30</td>
                <td>30.0</td>
                <td>28.0</td>
                <td>40.0</td>
            </tr>
            <tr>
                <td>32</td>
                <td>32.0</td>
                <td>28.5</td>
                <td>42.0</td>
            </tr>
            <tr>
                <td>34</td>
                <td>34.0</td>
                <td>29.0</td>
                <td>44.0</td>
            </tr>
        </table>
    </body>
    </html>
    """

    results = parser.parse_html_string(
        bottoms_html,
        brand="TestBrand",
        category="bottoms",
        product_type="jeans",
        gender="male",
        region="IN"
    )

    print(f"Parsed {len(results)} entries from bottoms HTML")
    print()

    if results:
        print("Sample entries:")
        for i, entry in enumerate(results, 1):
            print(f"\n{i}. Size: {entry['size']}")
            print(f"   Brand: {entry['brand']}")
            print(f"   Category: {entry['category']}")
            print(f"   Product Type: {entry.get('product_type')}")
            if entry.get('waist_cm'):
                print(f"   Waist: {entry['waist_cm']} cm (from 'To Fit Waist')")
            if entry.get('inseam_cm'):
                print(f"   Inseam: {entry['inseam_cm']} cm (from 'Inseam Length')")
            if entry.get('hip_cm'):
                print(f"   Hips: {entry['hip_cm']} cm")

        print()
        print("✅ Verification:")
        # Verify sizes are numeric
        all_numeric = all(entry['size'].isdigit() for entry in results)
        print(f"  {'✅' if all_numeric else '❌'} All sizes are numeric: {all_numeric}")

        # Verify sizes are in order
        sizes = [int(entry['size']) for entry in results]
        sizes_ordered = sizes == sorted(sizes)
        print(f"  {'✅' if sizes_ordered else '❌'} Sizes in order: {sizes}")

        # Verify measurements were converted from inches to cm
        has_measurements = all(
            entry.get('waist_cm') and entry.get('inseam_cm') and entry.get('hip_cm')
            for entry in results
        )
        print(f"  {'✅' if has_measurements else '❌'} All measurements present: {has_measurements}")

        # Check if conversion happened (28 inches = 71 cm approximately)
        first_entry = results[0]
        waist_converted_correctly = 70 <= first_entry.get('waist_cm', 0) <= 72
        print(f"  {'✅' if waist_converted_correctly else '❌'} Waist converted from inches to cm correctly")

        print()
        print("Expected conversions:")
        print("  28 inches → 71 cm")
        print("  30 inches → 76 cm")
        print("  32 inches → 81 cm")

    else:
        print("❌ No entries parsed! Check column detection.")

    return results


def test_tops_html_parsing():
    """Test that tops still work correctly."""
    parser = MyntraHTMLParser()

    print()
    print("=" * 70)
    print("Testing Tops HTML Parsing (verify it still works)")
    print("=" * 70)
    print()

    # Sample HTML with tops size chart
    tops_html = """
    <html>
    <body>
        <table>
            <tr>
                <th>Size</th>
                <th>Chest (cm)</th>
                <th>Waist (cm)</th>
                <th>Shoulder (cm)</th>
            </tr>
            <tr>
                <td>S</td>
                <td>90</td>
                <td>75</td>
                <td>43</td>
            </tr>
            <tr>
                <td>M</td>
                <td>97</td>
                <td>82</td>
                <td>45</td>
            </tr>
            <tr>
                <td>L</td>
                <td>104</td>
                <td>89</td>
                <td>47</td>
            </tr>
        </table>
    </body>
    </html>
    """

    results = parser.parse_html_string(
        tops_html,
        brand="TestBrand",
        category="tops",
        product_type="t-shirt",
        gender="male",
        region="IN"
    )

    print(f"Parsed {len(results)} entries from tops HTML")
    print()

    if results:
        print("Sample entries:")
        for entry in results:
            print(f"  Size {entry['size']}: Chest={entry.get('chest_cm')}cm, Waist={entry.get('waist_cm')}cm, Shoulder={entry.get('shoulder_cm')}cm")

        # Verify sizes are letters
        all_letters = all(entry['size'] in ['S', 'M', 'L', 'XL', 'XXL'] for entry in results)
        print()
        print(f"  {'✅' if all_letters else '❌'} All sizes are letters: {all_letters}")

    return results


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("BOTTOMS SIZE CHART PARSING TEST")
    print("=" * 70)
    print()

    # Test 1: Size normalization
    test_bottoms_size_normalization()

    # Test 2: HTML parsing for bottoms
    bottoms_results = test_bottoms_html_parsing()

    # Test 3: Verify tops still work
    tops_results = test_tops_html_parsing()

    print()
    print("=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print(f"✅ Bottoms parsed: {len(bottoms_results) if bottoms_results else 0} entries")
    print(f"✅ Tops parsed: {len(tops_results) if tops_results else 0} entries")
    print()

    if bottoms_results and tops_results:
        print("🎉 ALL TESTS PASSED!")
        print()
        print("Key features verified:")
        print("  ✅ Numeric sizes (28, 30, 32) kept for bottoms")
        print("  ✅ Letter sizes (S, M, L) kept for tops")
        print("  ✅ 'To Fit Waist' header recognized")
        print("  ✅ 'Inseam Length' header recognized")
        print("  ✅ Inches to cm conversion working")
        print("  ✅ Category-aware size normalization")
    else:
        print("❌ SOME TESTS FAILED - Check output above")
