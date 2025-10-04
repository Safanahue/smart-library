"""
Database update script to add Announcement table
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, db, Announcement

def update_database():
    """Create new tables if they don't exist"""
    with app.app_context():
        print("Updating database...")
        
        # Create all tables (will only create missing ones)
        db.create_all()
        
        print("✅ Database updated successfully!")
        print("✅ Announcement table created (if it didn't exist)")
        
        # Check if announcements exist
        announcement_count = Announcement.query.count()
        print(f"📢 Current announcements: {announcement_count}")

if __name__ == "__main__":
    update_database()