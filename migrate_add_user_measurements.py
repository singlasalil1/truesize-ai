#!/usr/bin/env python3
"""
Migration script to add user_measurements table.

This table stores user body measurements for intelligent size recommendations.
"""
import sqlite3
import sys
from datetime import datetime

DB_PATH = "truesize.db"

def migrate():
    """Add user_measurements table to the database."""
    print("🔄 Starting migration: Add user_measurements table")
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check if table already exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='user_measurements'
        """)
        
        if cursor.fetchone():
            print("⚠️  Table 'user_measurements' already exists. Skipping migration.")
            conn.close()
            return
        
        # Create user_measurements table
        cursor.execute("""
            CREATE TABLE user_measurements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL UNIQUE,
                
                -- Body measurements in cm
                height_cm INTEGER,
                weight_kg INTEGER,
                chest_cm INTEGER,
                waist_cm INTEGER,
                hip_cm INTEGER,
                shoulder_cm INTEGER,
                sleeve_cm INTEGER,
                inseam_cm INTEGER,
                
                -- User profile
                gender TEXT NOT NULL DEFAULT 'unisex',
                age INTEGER,
                
                -- Preferences
                fit_preference TEXT DEFAULT 'regular',
                
                -- Metadata
                measurement_method TEXT,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create index on user_id for fast lookups
        cursor.execute("""
            CREATE INDEX idx_user_measurements_user_id 
            ON user_measurements(user_id)
        """)
        
        conn.commit()
        
        print("✅ Successfully created user_measurements table")
        print(f"   - Table: user_measurements")
        print(f"   - Columns: 17")
        print(f"   - Indexes: idx_user_measurements_user_id")
        
        # Show table schema
        cursor.execute("PRAGMA table_info(user_measurements)")
        columns = cursor.fetchall()
        
        print("\n📋 Table Schema:")
        for col in columns:
            print(f"   {col[1]:20} {col[2]:10} {'NOT NULL' if col[3] else 'NULL':10} {('DEFAULT ' + str(col[4])) if col[4] else ''}")
        
        conn.close()
        
        print("\n✅ Migration completed successfully!")
        print("\n💡 Next steps:")
        print("   1. Restart your FastAPI server")
        print("   2. Visit http://localhost:8000/intelligence for the dashboard")
        print("   3. Use POST /api/v1/user-measurements to save user measurements")
        print("   4. Use POST /api/v1/recommend-intelligent for AI-powered recommendations")
        
    except sqlite3.Error as e:
        print(f"❌ Migration failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    migrate()
