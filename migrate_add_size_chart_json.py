#!/usr/bin/env python3
"""
Add size_chart_json column to size_charts table and remove old measurement columns.
"""
import sqlite3

def migrate():
    conn = sqlite3.connect('truesize.db')
    cursor = conn.cursor()

    # Check if column already exists
    cursor.execute("PRAGMA table_info(size_charts)")
    columns = [col[1] for col in cursor.fetchall()]

    # Add size_chart_json column if it doesn't exist
    if 'size_chart_json' not in columns:
        print("Adding size_chart_json column to size_charts table...")
        cursor.execute("ALTER TABLE size_charts ADD COLUMN size_chart_json TEXT")
        conn.commit()
        print("✓ size_chart_json column added successfully!")
    else:
        print("✓ Column size_chart_json already exists")

    # Note: We're keeping old columns for now for backward compatibility
    # They can be removed later if needed

    conn.close()

if __name__ == "__main__":
    migrate()
