import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, db, Feedback

def migrate_feedback():
    """Create the feedback table in the database"""
    with app.app_context():
        # Create the feedback table
        db.create_all()
        print("Feedback table created successfully.")
        
        # Check if table exists
        feedback_count = Feedback.query.count()
        print(f"Current feedback entries: {feedback_count}")

if __name__ == "__main__":
    migrate_feedback()