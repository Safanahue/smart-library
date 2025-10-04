import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, db, User
from werkzeug.security import check_password_hash
from sqlalchemy import func

def test_complete_login_flow():
    """Simulate the complete login flow"""
    with app.app_context():
        print("=" * 70)
        print("COMPLETE LOGIN FLOW TEST")
        print("=" * 70)
        
        # Step 1: User submits login form
        print("\n📝 Step 1: User submits login form")
        email_input = "admin@example.com"
        password_input = "AdminPass123"
        print(f"   Email entered: {email_input}")
        print(f"   Password entered: {password_input}")
        
        # Step 2: Backend receives and processes
        print("\n🔍 Step 2: Backend processes login")
        
        # This is exactly what happens in the login route
        user = User.query.filter(func.lower(User.email) == func.lower(email_input)).first()
        
        if not user:
            print("   ❌ FAIL: User not found in database")
            return False
        
        print(f"   ✓ User found: {user.email}")
        
        # Step 3: Check password
        print("\n🔐 Step 3: Verify password")
        password_match = check_password_hash(user.password_hash, password_input)
        
        if not password_match:
            print("   ❌ FAIL: Password does not match")
            print(f"   Hash: {user.password_hash[:30]}...")
            return False
        
        print("   ✓ Password matches!")
        
        # Step 4: Check admin status
        print("\n👑 Step 4: Check admin status")
        print(f"   User role: {user.role}")
        print(f"   Is admin: {user.is_admin}")
        
        if not user.is_admin:
            print("   ⚠️ User is not admin - would redirect to user dashboard")
            return False
        
        print("   ✓ User is admin!")
        
        # Step 5: Determine redirect
        print("\n🔀 Step 5: Determine redirect destination")
        if user.is_admin:
            redirect_url = "/admin"
            print(f"   ✓ Would redirect to: {redirect_url}")
        else:
            redirect_url = "/dashboard"
            print(f"   Would redirect to: {redirect_url}")
        
        # Summary
        print("\n" + "=" * 70)
        print("✅ LOGIN FLOW TEST PASSED!")
        print("=" * 70)
        print("\n🎉 Login should work with these credentials:")
        print(f"   Email: {email_input}")
        print(f"   Password: {password_input}")
        print(f"\n📍 After login, you'll be redirected to: {redirect_url}")
        print("\n💡 If you're still seeing 'Invalid credentials':")
        print("   1. Make sure you're typing the password exactly: AdminPass123")
        print("   2. Try using incognito/private mode")
        print("   3. Clear browser cookies and cache")
        print("   4. Make sure Flask app is running")
        print("   5. Check for any errors in Flask terminal")
        print()
        
        return True

def test_common_mistakes():
    """Test common password mistakes"""
    with app.app_context():
        print("\n" + "=" * 70)
        print("TESTING COMMON PASSWORD MISTAKES")
        print("=" * 70)
        
        admin = User.query.filter_by(email="admin@example.com").first()
        
        if not admin:
            print("❌ Admin user not found!")
            return
        
        test_cases = [
            ("AdminPass123", True, "Correct password"),
            ("adminpass123", False, "All lowercase"),
            ("ADMINPASS123", False, "All uppercase"),
            ("Admin@123", False, "Wrong format"),
            ("AdminPass", False, "Missing 123"),
            ("AdminPass1234", False, "Extra digit"),
            (" AdminPass123", False, "Space before"),
            ("AdminPass123 ", False, "Space after"),
        ]
        
        print("\n🧪 Testing different password variations:\n")
        
        for password, should_work, description in test_cases:
            result = check_password_hash(admin.password_hash, password)
            status = "✅" if result == should_work else "❌"
            match_text = "WORKS" if result else "FAILS"
            print(f"   {status} '{password}' - {match_text} - ({description})")
        
        print("\n" + "=" * 70)

if __name__ == "__main__":
    success = test_complete_login_flow()
    test_common_mistakes()
    
    if success:
        print("\n🎯 READY TO LOGIN!")
        print("=" * 70)
        print("\n1. Open browser: http://localhost:5000/login")
        print("2. Enter email: admin@example.com")
        print("3. Enter password: AdminPass123")
        print("4. Click Login")
        print("\n" + "=" * 70)