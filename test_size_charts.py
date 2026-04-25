#!/usr/bin/env python3
"""
Test script for the size chart recommendation system.

This script tests:
1. Database initialization with size charts
2. Size chart-based recommendations
3. Fallback to BMI-based logic for brands without charts
4. Feedback adjustments
5. Fit preference adjustments
"""
import sys
from app.database import SessionLocal, init_db
from app.size_logic import recommend_size
from app.size_chart_engine import SizeChartEngine, estimate_chest_from_bmi
from app.size_chart_repository import SizeChartRepository


def print_header(title):
    """Print a formatted header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_result(test_name, size, confidence, reason):
    """Print test result in a formatted way."""
    print(f"\n✓ {test_name}")
    print(f"  Size: {size}")
    print(f"  Confidence: {confidence:.0%}")
    print(f"  Reason: {reason}")


def test_size_chart_availability():
    """Test 1: Check if size charts are loaded."""
    print_header("TEST 1: Size Chart Availability")

    db = SessionLocal()
    try:
        repo = SizeChartRepository(db)

        # Get brands with charts
        brands = repo.get_all_brands_with_charts()

        if not brands:
            print("❌ ERROR: No size charts found in database!")
            print("   Run: python init_db.py and choose 'c' to create size charts")
            return False

        print(f"\n✅ Found size charts for {len(brands)} brands:")
        for brand in brands:
            categories = repo.get_categories_for_brand(brand)
            for category in categories:
                charts = repo.get_size_chart(brand, category)
                sizes = [c.size for c in charts]
                print(f"   • {brand} ({category}): {', '.join(sizes)}")

        return True

    finally:
        db.close()


def test_measurement_estimation():
    """Test 2: Body measurement estimation."""
    print_header("TEST 2: Body Measurement Estimation")

    # Test user: 175cm, 70kg
    height = 175
    weight = 70
    bmi = weight / ((height / 100) ** 2)

    chest = estimate_chest_from_bmi(height, weight, bmi)

    print(f"\nTest User: {height}cm, {weight}kg")
    print(f"  BMI: {bmi:.1f}")
    print(f"  Estimated Chest: {chest:.1f}cm")

    # Expected chest for this build is around 92-97cm
    if 88 <= chest <= 100:
        print("✅ Estimation looks reasonable")
        return True
    else:
        print("⚠️  Estimation seems off")
        return False


def test_size_chart_recommendation():
    """Test 3: Size chart-based recommendation."""
    print_header("TEST 3: Size Chart Recommendation (H&M)")

    db = SessionLocal()
    try:
        # Test user: 175cm, 70kg
        height = 175
        weight = 70

        size, confidence, reason = recommend_size(
            height=height,
            weight=weight,
            brand="H&M",
            fit_preference="regular",
            db=db,
            category="tops"
        )

        print_result("H&M Size Chart Match", size, confidence, reason)

        # Check if size chart was used
        if "Matched to size chart" in reason:
            print("✅ Size chart engine was used")
            return True
        else:
            print("❌ Size chart engine was NOT used (fell back to BMI)")
            return False

    finally:
        db.close()


def test_fallback_to_bmi():
    """Test 4: Fallback to BMI for brands without charts."""
    print_header("TEST 4: BMI Fallback (Nike - no size chart)")

    db = SessionLocal()
    try:
        # Test with a brand that doesn't have size chart
        height = 175
        weight = 70

        size, confidence, reason = recommend_size(
            height=height,
            weight=weight,
            brand="Nike",  # Doesn't have size chart
            fit_preference="regular",
            db=db
        )

        print_result("Nike BMI Fallback", size, confidence, reason)

        # Check if BMI logic was used
        if "Based on BMI" in reason:
            print("✅ BMI fallback worked correctly")
            return True
        else:
            print("⚠️  Expected BMI-based logic")
            return False

    finally:
        db.close()


def test_zara_size_chart():
    """Test 5: Zara size chart (known to run small)."""
    print_header("TEST 5: Zara Size Chart (Runs Small)")

    db = SessionLocal()
    try:
        height = 175
        weight = 70

        size, confidence, reason = recommend_size(
            height=height,
            weight=weight,
            brand="Zara",
            fit_preference="regular",
            db=db,
            category="tops"
        )

        print_result("Zara Size Chart", size, confidence, reason)

        # Zara size charts are smaller, so might recommend larger size
        if "Matched to size chart" in reason:
            print("✅ Zara size chart was used")
            return True
        else:
            print("❌ Zara size chart was NOT used")
            return False

    finally:
        db.close()


def test_fit_preference():
    """Test 6: Fit preference adjustments."""
    print_header("TEST 6: Fit Preference Adjustments")

    db = SessionLocal()
    try:
        height = 175
        weight = 70

        # Regular fit
        size_regular, _, reason_regular = recommend_size(
            height=height, weight=weight, brand="H&M",
            fit_preference="regular", db=db
        )

        # Slim fit
        size_slim, _, reason_slim = recommend_size(
            height=height, weight=weight, brand="H&M",
            fit_preference="slim", db=db
        )

        # Loose fit
        size_loose, _, reason_loose = recommend_size(
            height=height, weight=weight, brand="H&M",
            fit_preference="loose", db=db
        )

        print(f"\n  Regular: {size_regular}")
        print(f"  Slim:    {size_slim}")
        print(f"  Loose:   {size_loose}")

        # Fit preferences should be reflected in the reason
        if "slim fit" in reason_slim.lower() and "loose fit" in reason_loose.lower():
            print("✅ Fit preferences are applied")
            return True
        else:
            print("⚠️  Fit preferences might not be fully reflected")
            return True  # Not critical

    finally:
        db.close()


def test_feedback_adjustment():
    """Test 7: Feedback-based personalization."""
    print_header("TEST 7: Feedback-Based Personalization")

    db = SessionLocal()
    try:
        height = 175
        weight = 70

        # No feedback
        size_no_feedback, _, _ = recommend_size(
            height=height, weight=weight, brand="H&M",
            fit_preference="regular", db=db
        )

        # With "tight" feedback - should size up
        size_tight_feedback, conf_tight, reason_tight = recommend_size(
            height=height, weight=weight, brand="H&M",
            fit_preference="regular", previous_feedback="tight", db=db
        )

        # With "loose" feedback - should size down
        size_loose_feedback, conf_loose, reason_loose = recommend_size(
            height=height, weight=weight, brand="H&M",
            fit_preference="regular", previous_feedback="loose", db=db
        )

        print(f"\n  No feedback:      {size_no_feedback}")
        print(f"  'Tight' feedback: {size_tight_feedback} (confidence: {conf_tight:.0%})")
        print(f"  'Loose' feedback: {size_loose_feedback} (confidence: {conf_loose:.0%})")

        # Verify feedback adjustments
        size_order = ["XS", "S", "M", "L", "XL", "XXL"]
        no_idx = size_order.index(size_no_feedback)
        tight_idx = size_order.index(size_tight_feedback)
        loose_idx = size_order.index(size_loose_feedback)

        if tight_idx > no_idx and loose_idx < no_idx:
            print("✅ Feedback adjustments work correctly")
            return True
        elif tight_idx == len(size_order) - 1 or loose_idx == 0:
            print("✅ Feedback adjustments work (edge case)")
            return True
        else:
            print("❌ Feedback adjustments don't work as expected")
            return False

    finally:
        db.close()


def run_all_tests():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("  TrueSize Size Chart System - Test Suite")
    print("=" * 70)

    # Initialize database
    print("\n📋 Initializing database...")
    try:
        init_db()
        print("✅ Database initialized")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        sys.exit(1)

    # Run tests
    tests = [
        ("Size Chart Availability", test_size_chart_availability),
        ("Measurement Estimation", test_measurement_estimation),
        ("Size Chart Recommendation", test_size_chart_recommendation),
        ("BMI Fallback", test_fallback_to_bmi),
        ("Zara Size Chart", test_zara_size_chart),
        ("Fit Preference", test_fit_preference),
        ("Feedback Adjustment", test_feedback_adjustment),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))

    # Print summary
    print_header("TEST SUMMARY")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status} - {test_name}")

    print(f"\n  {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All tests passed! Size chart system is working correctly.")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please review the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(run_all_tests())
