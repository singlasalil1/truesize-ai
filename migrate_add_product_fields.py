#!/usr/bin/env python3
"""
Add product_name and product_url columns to size_charts table.
"""
import sqlite3

def migrate():
    conn = sqlite3.connect('truesize.db')
    cursor = conn.cursor()

    # Check if columns already exist
    cursor.execute("PRAGMA table_info(size_charts)")
    columns = [col[1] for col in cursor.fetchall()]

    # Add product_name column
    if 'product_name' not in columns:
        print("Adding product_name column to size_charts table...")
        cursor.execute("ALTER TABLE size_charts ADD COLUMN product_name TEXT")
        conn.commit()
        print("✓ product_name column added successfully!")
    else:
        print("✓ Column product_name already exists")

    # Add product_url column
    if 'product_url' not in columns:
        print("Adding product_url column to size_charts table...")
        cursor.execute("ALTER TABLE size_charts ADD COLUMN product_url TEXT")
        conn.commit()
        print("✓ product_url column added successfully!")
    else:
        print("✓ Column product_url already exists")

    conn.close()

if __name__ == "__main__":
    migrate()
