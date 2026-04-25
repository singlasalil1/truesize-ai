#!/usr/bin/env python3
"""
Migration: Make 'size' column nullable since we're storing full size chart as JSON.

This migration changes the schema to support 1 row per product (not per size).
"""
import sqlite3

db_path = "truesize.db"

print("Running migration: Make 'size' column nullable")
print("=" * 70)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # Step 1: Create new table with correct schema
    print("Step 1: Creating new table with nullable size column...")
    cursor.execute("""
        CREATE TABLE size_charts_new (
            id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
            brand VARCHAR NOT NULL,
            product_name TEXT,
            product_url TEXT,
            category VARCHAR NOT NULL DEFAULT 'tops',
            product_type TEXT,
            size_chart_json TEXT,
            size VARCHAR,
            chest_cm INTEGER,
            waist_cm INTEGER,
            hip_cm INTEGER,
            shoulder_cm INTEGER,
            sleeve_cm INTEGER,
            inseam_cm INTEGER,
            front_length_cm INTEGER,
            region VARCHAR DEFAULT 'IN',
            gender VARCHAR DEFAULT 'unisex',
            created_at DATETIME NOT NULL
        )
    """)
    print("✅ New table created")
    
    # Step 2: Copy data from old table
    print("\nStep 2: Copying data from old table...")
    cursor.execute("""
        INSERT INTO size_charts_new 
        SELECT * FROM size_charts
    """)
    rows_copied = cursor.rowcount
    print(f"✅ Copied {rows_copied} rows")
    
    # Step 3: Drop old table
    print("\nStep 3: Dropping old table...")
    cursor.execute("DROP TABLE size_charts")
    print("✅ Old table dropped")
    
    # Step 4: Rename new table
    print("\nStep 4: Renaming new table...")
    cursor.execute("ALTER TABLE size_charts_new RENAME TO size_charts")
    print("✅ Table renamed")
    
    # Step 5: Recreate indexes
    print("\nStep 5: Recreating indexes...")
    cursor.execute("CREATE INDEX idx_brand_category ON size_charts (brand, category)")
    cursor.execute("CREATE INDEX idx_brand_product_url ON size_charts (brand, product_url)")
    print("✅ Indexes created")
    
    # Commit changes
    conn.commit()
    
    print("\n" + "=" * 70)
    print("✅ Migration completed successfully!")
    print()
    print("The 'size' column is now nullable.")
    print("You can now store 1 row per product with full size chart as JSON.")
    
except Exception as e:
    print(f"\n❌ Migration failed: {e}")
    conn.rollback()
    import traceback
    traceback.print_exc()
finally:
    conn.close()
