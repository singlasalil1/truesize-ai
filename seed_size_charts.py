#!/usr/bin/env python3
"""
Quick script to seed size chart data without prompts.
"""
from app.database import init_db, SessionLocal
from app.models import SizeChart
from app.size_chart_data import get_size_charts_for_seeding, get_brands_with_charts

def seed_size_charts():
    """Seed size chart data."""
    print("📏 Seeding size chart data...")

    # Initialize database
    init_db()

    db = SessionLocal()

    try:
        # Delete existing size charts
        count = db.query(SizeChart).delete()
        if count > 0:
            print(f"🗑️  Deleted {count} existing size charts")
        db.commit()

        # Get all size charts
        size_charts = get_size_charts_for_seeding()

        # Create SizeChart objects
        chart_objects = [SizeChart(**chart_data) for chart_data in size_charts]

        # Bulk insert
        db.bulk_save_objects(chart_objects)
        db.commit()

        print(f"✅ Created {len(chart_objects)} size chart entries")

        # Show statistics
        print("\n📊 Size Chart Statistics:")
        brands = get_brands_with_charts()
        for brand in brands:
            count = db.query(SizeChart).filter(SizeChart.brand == brand).count()
            print(f"  - {brand}: {count} size entries")

        print("\n✅ Size chart seeding complete!")

    except Exception as e:
        print(f"❌ Error seeding size charts: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_size_charts()
