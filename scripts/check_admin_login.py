import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, db, User
from werkzeug.security import check_password_hash

def check_admin_credentials():
    """Check admin user credentials and login capability"""
    with app.app_context():
        print("=" * 70)
        print("ADMIN LOGIN VERIFICATION")
        print("=" * 70)
        
        # Check if admin exists
        admin = User.query.filter_by(email="admin@example.com").first()
        
        if not admin:
            print("\n❌ PROBLEM: Admin user not found!")
            print("\nCreating admin user...")
            from werkzeug.security import generate_password_hash
            admin = User(
                name="Admin User",
                email="admin@example.com",
                password_hash=generate_password_hash("AdminPass123", method="pbkdf2:sha256"),
                role="admin"
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Admin user created successfully!")
            admin = User.query.filter_by(email="admin@example.com").first()
        
        print("\n📋 Admin User Details:")
        print(f"   Name: {admin.name}")
        print(f"   Email: {admin.email}")
        print(f"   Role: {admin.role}")
        print(f"   Is Admin: {admin.is_admin}")
        
        # Test password
        print("\n🔐 Password Verification:")
        test_passwords = [
            "AdminPass123",
            "adminpass123",
            "Admin@123",
            "admin123"
        ]
        
        for pwd in test_passwords:
            result = check_password_hash(admin.password_hash, pwd)
            status = "✅ CORRECT" if result else "❌ Wrong"
            print(f"   {status} - Password: '{pwd}'")
        
        # Check password hash format
        print(f"\n🔍 Password Hash Info:")
        print(f"   Hash starts with: {admin.password_hash[:20]}...")
        print(f"   Hash length: {len(admin.password_hash)}")
        print(f"   Hash method: {'pbkdf2:sha256' if 'pbkdf2:sha256' in admin.password_hash else 'unknown'}")
        
        # Test login logic
        print("\n🧪 Testing Login Logic:")
        from sqlalchemy import func
        
        test_email = "admin@example.com"
        test_password = "AdminPass123"
        
        user = User.query.filter(func.lower(User.email) == func.lower(test_email)).first()
        
        if user:
            print(f"   ✓ User found by email")
            if check_password_hash(user.password_hash, test_password):
                print(f"   ✓ Password matches")
                if user.is_admin:
                    print(f"   ✓ User is admin")
                    print(f"\n✅ LOGIN SHOULD WORK!")
                    print(f"\n📝 Use these credentials:")
                    print(f"   Email: admin@example.com")
                    print(f"   Password: AdminPass123")
                else:
                    print(f"   ✗ User is not admin (role: {user.role})")
            else:
                print(f"   ✗ Password does not match")
        else:
            print(f"   ✗ User not found by email")
        
        print("\n" + "=" * 70)

if __name__ == "__main__":
    check_admin_credentials()