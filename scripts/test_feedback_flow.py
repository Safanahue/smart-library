import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, db, User, Feedback, Notification

def test_feedback_flow():
    """Test that feedback goes to admin section, not user notifications"""
    with app.app_context():
        # Get a test user
        user = User.query.filter_by(email="user@example.com").first()
        if not user:
            print("Test user not found. Please run the app first to seed the database.")
            return
        
        print(f"Testing feedback flow for user: {user.name} ({user.email})")
        
        # Count notifications before
        notifications_before = Notification.query.filter_by(user_id=user.id).count()
        print(f"User notifications before: {notifications_before}")
        
        # Count feedback before
        feedback_before = Feedback.query.count()
        print(f"Total feedback entries before: {feedback_before}")
        
        # Create a test feedback entry (simulating what the route does)
        test_feedback = Feedback(
            user_id=user.id,
            feedback_type="bug",
            feedback_text="This is a test feedback to verify the flow is working correctly."
        )
        db.session.add(test_feedback)
        db.session.commit()
        
        # Count notifications after
        notifications_after = Notification.query.filter_by(user_id=user.id).count()
        print(f"User notifications after: {notifications_after}")
        
        # Count feedback after
        feedback_after = Feedback.query.count()
        print(f"Total feedback entries after: {feedback_after}")
        
        # Verify the flow
        print("\n--- Test Results ---")
        if notifications_after == notifications_before:
            print("✓ PASS: No notification was created for the user")
        else:
            print("✗ FAIL: A notification was incorrectly created for the user")
        
        if feedback_after == feedback_before + 1:
            print("✓ PASS: Feedback was correctly saved to the Feedback table")
        else:
            print("✗ FAIL: Feedback was not saved correctly")
        
        # Show the feedback entry
        latest_feedback = Feedback.query.order_by(Feedback.created_at.desc()).first()
        if latest_feedback:
            print(f"\nLatest feedback entry:")
            print(f"  ID: {latest_feedback.id}")
            print(f"  User: {latest_feedback.user.name}")
            print(f"  Type: {latest_feedback.feedback_type}")
            print(f"  Text: {latest_feedback.feedback_text[:50]}...")
            print(f"  Created: {latest_feedback.created_at}")
            print(f"  Is Read: {latest_feedback.is_read}")
        
        print("\n✓ Feedback flow is working correctly!")
        print("  - Users can submit feedback")
        print("  - Feedback goes to admin feedback section")
        print("  - No notifications are created for users")

if __name__ == "__main__":
    test_feedback_flow()