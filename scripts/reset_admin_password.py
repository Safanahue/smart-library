import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, db, User
from werkzeug.security import generate_password_hash, check_password_hash

def reset_admin_password():
    """Reset admin password to a known value"""
    with app.app_context():
        print("=" * 70)
        print("ADMIN PASSWORD RESET")
        print("=" * 70)
        
        # Find admin user
        admin = User.query.filter_by(email="admin@example.com").first()
        
        if not admin:
            print("\n❌ Admin user not found!")
            print("Creating new admin user...")
            admin = User(
                name="Admin User",
                email="admin@example.com",
                role="admin"
            )
            db.session.add(admin)
        
        # Set new password
        new_password = "AdminPass123"
        admin.password_hash = generate_password_hash(new_password, method="pbkdf2:sha256")
        
        # Ensure role is set correctly
        admin.role = "admin"
        
        db.session.commit()
        
        print("\n✅ Admin password has been reset!")
        print("\n📝 Admin Credentials:")
        print(f"   Email: admin@example.com")
        print(f"   Password: AdminPass123")
        print(f"   Role: {admin.role}")
        print(f"   Is Admin: {admin.is_admin}")
        
        # Verify the password works
        print("\n🔐 Verifying password...")
        if check_password_hash(admin.password_hash, new_password):
            print("   ✅ Password verification successful!")
        else:
            print("   ❌ Password verification failed!")
        
        print("\n" + "=" * 70)
        print("You can now log in with these credentials")
        print("=" * 70)

if __name__ == "__main__":
    reset_admin_password()