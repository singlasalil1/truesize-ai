#!/usr/bin/env python3
"""
Database initialization script for TrueSize.

This script creates the database schema and optionally adds sample data.
Run this before starting the application for the first time.
"""
from app.database import init_db, SessionLocal
from app.models import Feedback, SizeChart
from app.size_chart_data import get_size_charts_for_seeding, get_brands_with_charts
from datetime import datetime, timedelta
import random


def create_size_chart_data():
    """Create sample size chart data for popular brands."""
    db = SessionLocal()

    try:
        # Check if we already have size chart data
        existing_count = db.query(SizeChart).count()
        if existing_count > 0:
            print(f"✓ Database already has {existing_count} size chart entries")
            response = input("Replace with fresh size chart data? (y/n): ")
            if response.lower() == 'y':
                # Delete existing size charts
                db.query(SizeChart).delete()
                db.commit()
                print("🗑️  Deleted existing size charts")
            else:
                return

        print("\n📏 Creating size chart data...")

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

    except Exception as e:
        print(f"❌ Error creating size chart data: {e}")
        db.rollback()
    finally:
        db.close()


def create_sample_data():
    """Create sample feedback data for testing."""
    db = SessionLocal()

    try:
        # Check if we already have data
        existing_count = db.query(Feedback).count()
        if existing_count > 0:
            print(f"✓ Database already has {existing_count} feedback records")
            response = input("Add more sample data? (y/n): ")
            if response.lower() != 'y':
                return

        print("\n📝 Creating sample feedback data...")

        # Sample users
        users = [f"user_{i}" for i in range(1, 6)]

        # Sample brands
        brands = ["H&M", "Zara", "Myntra", "Uniqlo", "Gap"]

        # Sample sizes
        sizes = ["S", "M", "L", "XL"]

        # Sample fit results
        fit_results = ["tight", "perfect", "loose"]

        # Create 50 sample feedback records
        feedbacks = []
        for i in range(50):
            feedback = Feedback(
                user_id=random.choice(users),
                brand=random.choice(brands),
                category="clothing",
                recommended_size=random.choice(sizes),
                fit_result=random.choice(fit_results),
                created_at=datetime.utcnow() - timedelta(days=random.randint(0, 30))
            )
            feedbacks.append(feedback)

        db.bulk_save_objects(feedbacks)
        db.commit()

        print(f"✅ Created {len(feedbacks)} sample feedback records")

        # Show some statistics
        print("\n📊 Sample Data Statistics:")
        for brand in brands:
            count = db.query(Feedback).filter(Feedback.brand == brand).count()
            print(f"  - {brand}: {count} feedback records")

    except Exception as e:
        print(f"❌ Error creating sample data: {e}")
        db.rollback()
    finally:
        db.close()


def main():
    """Main initialization function."""
    print("=" * 60)
    print("TrueSize Database Initialization")
    print("=" * 60)

    print("\n1️⃣  Creating database schema...")
    try:
        init_db()
        print("✅ Database schema created successfully")
    except Exception as e:
        print(f"❌ Error creating schema: {e}")
        return

    print("\n2️⃣  Size chart data:")
    print("   - Skip (s): Continue without size charts")
    print("   - Create (c): Add brand size charts (H&M, Zara, Uniqlo, Gap, Myntra)")

    choice = input("\nYour choice (s/c): ").lower()

    if choice == 'c':
        create_size_chart_data()
    else:
        print("⏭️  Skipping size chart creation")

    print("\n3️⃣  Feedback sample data:")
    print("   - Skip (s): Continue without feedback samples")
    print("   - Create (c): Add 50 sample feedback records")

    choice = input("\nYour choice (s/c): ").lower()

    if choice == 'c':
        create_sample_data()
    else:
        print("⏭️  Skipping feedback sample data creation")

    print("\n" + "=" * 60)
    print("✅ Database initialization complete!")
    print("=" * 60)
    print("\n📌 Next steps:")
    print("   1. Install dependencies: pip install -r requirements.txt")
    print("   2. Start the server: uvicorn app.main:app --reload")
    print("   3. Visit http://localhost:8000/docs for API documentation")
    print()


if __name__ == "__main__":
    main()
