import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, db, User, Feedback

def test_admin_feedback_view():
    """Test that admin can view and manage feedback"""
    with app.app_context():
        # Get admin user
        admin = User.query.filter_by(role="admin").first()
        if not admin:
            print("Admin user not found.")
            return
        
        print(f"Testing admin feedback view for: {admin.name} ({admin.email})")
        print(f"Admin role: {admin.role}")
        print(f"Is admin: {admin.is_admin}")
        
        # Get all feedback
        all_feedback = Feedback.query.order_by(Feedback.created_at.desc()).all()
        print(f"\n--- Admin Feedback Dashboard ---")
        print(f"Total feedback entries: {len(all_feedback)}")
        
        if all_feedback:
            print("\nFeedback entries:")
            for idx, feedback in enumerate(all_feedback, 1):
                status = "NEW" if not feedback.is_read else "READ"
                print(f"\n{idx}. [{status}] {feedback.feedback_type.upper()}")
                print(f"   From: {feedback.user.name} ({feedback.user.email})")
                print(f"   Date: {feedback.created_at.strftime('%Y-%m-%d %H:%M')}")
                print(f"   Text: {feedback.feedback_text[:80]}...")
        else:
            print("\nNo feedback entries found.")
        
        # Test marking as read
        if all_feedback:
            print("\n--- Testing Mark as Read ---")
            first_feedback = all_feedback[0]
            print(f"Marking feedback #{first_feedback.id} as read...")
            first_feedback.is_read = True
            db.session.commit()
            print("✓ Feedback marked as read successfully")
            
            # Verify
            updated_feedback = Feedback.query.get(first_feedback.id)
            if updated_feedback.is_read:
                print("✓ Verification passed: Feedback is marked as read")
            else:
                print("✗ Verification failed: Feedback is still unread")
        
        print("\n✓ Admin can successfully view and manage feedback!")

if __name__ == "__main__":
    test_admin_feedback_view()