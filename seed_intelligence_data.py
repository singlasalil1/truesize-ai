#!/usr/bin/env python3
"""
Seed sample data for testing the intelligence system.

Creates:
- Sample user measurements
- Sample product interactions
- Sample feedback
"""
import sys
import os
from datetime import datetime, timedelta
import random

# Add app directory to path
sys.path.append(os.path.dirname(__file__))

from app.database import SessionLocal
from app.models import UserMeasurements, ProductInteraction, Feedback


def seed_user_measurements():
    """Create sample user measurements."""
    print("\n👤 Seeding user measurements...")
    
    db = SessionLocal()
    
    users = [
        {
            'user_id': 'user_001',
            'height_cm': 175,
            'weight_kg': 70,
            'chest_cm': 95,
            'waist_cm': 80,
            'hip_cm': 95,
            'shoulder_cm': 45,
            'sleeve_cm': 60,
            'inseam_cm': 80,
            'gender': 'male',
            'age': 28,
            'fit_preference': 'regular',
            'measurement_method': 'manual'
        },
        {
            'user_id': 'user_002',
            'height_cm': 165,
            'weight_kg': 55,
            'chest_cm': 85,
            'waist_cm': 68,
            'hip_cm': 92,
            'shoulder_cm': 38,
            'sleeve_cm': 55,
            'inseam_cm': 75,
            'gender': 'female',
            'age': 25,
            'fit_preference': 'slim',
            'measurement_method': 'manual'
        },
        {
            'user_id': 'user_003',
            'height_cm': 180,
            'weight_kg': 85,
            'chest_cm': 105,
            'waist_cm': 90,
            'hip_cm': 100,
            'shoulder_cm': 48,
            'sleeve_cm': 63,
            'inseam_cm': 82,
            'gender': 'male',
            'age': 32,
            'fit_preference': 'loose',
            'measurement_method': 'photo'
        },
        {
            'user_id': 'user_004',
            'height_cm': 160,
            'weight_kg': 50,
            'chest_cm': 80,
            'waist_cm': 65,
            'hip_cm': 88,
            'shoulder_cm': 36,
            'sleeve_cm': 53,
            'inseam_cm': 72,
            'gender': 'female',
            'age': 22,
            'fit_preference': 'regular',
            'measurement_method': 'manual'
        },
        {
            'user_id': 'user_005',
            'height_cm': 178,
            'weight_kg': 75,
            'chest_cm': 98,
            'waist_cm': 82,
            'hip_cm': 97,
            'shoulder_cm': 46,
            'sleeve_cm': 61,
            'inseam_cm': 81,
            'gender': 'male',
            'age': 30,
            'fit_preference': 'regular',
            'measurement_method': 'ar_scan'
        }
    ]
    
    created_count = 0
    
    for user_data in users:
        # Check if user already exists
        existing = db.query(UserMeasurements).filter(
            UserMeasurements.user_id == user_data['user_id']
        ).first()
        
        if existing:
            print(f"   ⚠️  User {user_data['user_id']} already exists, skipping")
            continue
        
        user = UserMeasurements(**user_data)
        db.add(user)
        created_count += 1
        print(f"   ✅ Created user: {user_data['user_id']}")
    
    db.commit()
    db.close()
    
    print(f"\n✅ Created {created_count} user measurements")


def seed_product_interactions():
    """Create sample product interactions."""
    print("\n🛍️  Seeding product interactions...")
    
    db = SessionLocal()
    
    brands = ['Flying Machine', 'H&M', 'Zara', 'Nike', 'Adidas']
    products = ['T-Shirt', 'Jeans', 'Dress', 'Jacket', 'Shirt']
    sizes = ['XS', 'S', 'M', 'L', 'XL']
    interaction_types = ['viewed', 'size_selected', 'cart_added']
    user_ids = ['user_001', 'user_002', 'user_003', 'user_004', 'user_005']
    
    interactions = []
    
    for i in range(30):
        interaction = ProductInteraction(
            user_id=random.choice(user_ids),
            brand=random.choice(brands),
            product_url=f'https://example.com/product_{i}',
            product_title=f'{random.choice(brands)} {random.choice(products)}',
            interaction_type=random.choice(interaction_types),
            recommended_size=random.choice(sizes),
            selected_size=random.choice(sizes),
            created_at=datetime.now() - timedelta(days=random.randint(0, 30))
        )
        interactions.append(interaction)
    
    db.bulk_save_objects(interactions)
    db.commit()
    db.close()
    
    print(f"✅ Created {len(interactions)} product interactions")


def seed_feedback():
    """Create sample feedback."""
    print("\n💬 Seeding feedback...")
    
    db = SessionLocal()
    
    brands = ['Flying Machine', 'H&M', 'Zara', 'Nike', 'Adidas']
    categories = ['tops', 'bottoms', 'dresses']
    sizes = ['XS', 'S', 'M', 'L', 'XL']
    fit_results = ['tight', 'perfect', 'loose']
    user_ids = ['user_001', 'user_002', 'user_003', 'user_004', 'user_005']
    
    feedbacks = []
    
    for i in range(50):
        # Weight towards 'perfect' to simulate good recommendations
        weights = [0.2, 0.6, 0.2]  # tight, perfect, loose
        fit_result = random.choices(fit_results, weights=weights)[0]
        
        feedback = Feedback(
            user_id=random.choice(user_ids),
            brand=random.choice(brands),
            category=random.choice(categories),
            recommended_size=random.choice(sizes),
            fit_result=fit_result,
            created_at=datetime.now() - timedelta(days=random.randint(0, 30))
        )
        feedbacks.append(feedback)
    
    db.bulk_save_objects(feedbacks)
    db.commit()
    db.close()
    
    print(f"✅ Created {len(feedbacks)} feedback entries")


def main():
    """Run all seed functions."""
    print("🌱 Seeding Intelligence System Data")
    print("=" * 60)
    
    try:
        seed_user_measurements()
        seed_product_interactions()
        seed_feedback()
        
        print("\n" + "=" * 60)
        print("✅ All data seeded successfully!")
        print("\n💡 Next steps:")
        print("   1. Start the server: uvicorn app.main:app --reload")
        print("   2. Visit: http://localhost:8000/intelligence")
        print("   3. Test recommendations: POST /api/v1/recommend-intelligent")
        print("\n📊 Sample API calls:")
        print("""
   # Get user measurements
   curl http://localhost:8000/api/v1/user-measurements/user_001
   
   # Get intelligent recommendation
   curl -X POST http://localhost:8000/api/v1/recommend-intelligent \\
     -H "Content-Type: application/json" \\
     -d '{
       "user_id": "user_001",
       "brand": "Flying Machine",
       "category": "tops",
       "gender": "male"
     }'
   
   # Get engine performance
   curl http://localhost:8000/api/v1/engine/performance
        """)
        
    except Exception as e:
        print(f"\n❌ Error seeding data: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
