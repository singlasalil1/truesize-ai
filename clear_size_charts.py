#!/usr/bin/env python3
"""
Clear all size chart entries from database.

Usage:
    With venv: python clear_size_charts.py
    Without venv: Use SQL directly: sqlite3 truesize.db "DELETE FROM size_charts;"
"""
import sys
import os

# Try importing with proper error handling
try:
    from app.database import SessionLocal
    from app.models import SizeChart
    
    def clear_size_charts():
        """Delete all size chart entries."""
        db = SessionLocal()
        
        try:
            # Count before deletion
            count_before = db.query(SizeChart).count()
            print(f"Found {count_before} size chart entries in database")
            
            if count_before == 0:
                print("✅ Database is already empty")
                return
            
            # Confirm deletion
            if sys.stdin.isatty():
                response = input(f"Are you sure you want to delete all {count_before} entries? (yes/no): ")
            else:
                response = sys.stdin.read().strip()
            
            if response.lower() != 'yes':
                print("❌ Cancelled - no data was deleted")
                return
            
            # Delete all entries
            deleted = db.query(SizeChart).delete()
            db.commit()
            
            print(f"✅ Deleted {deleted} size chart entries")
            
            # Verify deletion
            count_after = db.query(SizeChart).count()
            print(f"Database now has {count_after} entries")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            db.rollback()
        finally:
            db.close()
    
    if __name__ == "__main__":
        clear_size_charts()
        
except ImportError as e:
    print(f"❌ Import error: {e}")
    print()
    print("Virtual environment not activated. Use SQL directly:")
    print()
    print("  sqlite3 truesize.db \"DELETE FROM size_charts;\"")
    print()
    sys.exit(1)
