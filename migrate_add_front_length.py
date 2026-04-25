#!/usr/bin/env python3
"""
Add front_length_cm column to size_charts table.
"""
import sqlite3

def migrate():
    conn = sqlite3.connect('truesize.db')
    cursor = conn.cursor()

    # Check if column already exists
    cursor.execute("PRAGMA table_info(size_charts)")
    columns = [col[1] for col in cursor.fetchall()]

    if 'front_length_cm' not in columns:
        print("Adding front_length_cm column to size_charts table...")
        cursor.execute("ALTER TABLE size_charts ADD COLUMN front_length_cm INTEGER")
        conn.commit()
        print("✓ Column added successfully!")
    else:
        print("✓ Column front_length_cm already exists")

    conn.close()

if __name__ == "__main__":
    migrate()
