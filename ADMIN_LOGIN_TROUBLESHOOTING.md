# 🔐 Admin Login Troubleshooting Guide

## ✅ Admin Credentials (Verified & Reset)

```
Email: admin@example.com
Password: AdminPass123
```

**⚠️ IMPORTANT:** The password is **case-sensitive**!
- ✅ Correct: `AdminPass123`
- ❌ Wrong: `adminpass123`
- ❌ Wrong: `Admin@123`
- ❌ Wrong: `ADMINPASS123`

---

## 🔍 Common Issues & Solutions

### Issue 1: "Invalid Credentials" Error

**Possible Causes:**
1. **Typing error** - Password is case-sensitive
2. **Extra spaces** - Browser might add spaces before/after
3. **Autocomplete** - Browser filling in wrong saved password
4. **Copy-paste issues** - Hidden characters from copy-paste

**Solutions:**
✅ **Type the password manually** (don't copy-paste)
✅ **Clear browser autocomplete** for this site
✅ **Use incognito/private mode** to test
✅ **Double-check capitalization**: `AdminPass123`

---

### Issue 2: Browser Autocomplete Filling Wrong Password

**Solution:**
1. Open browser settings
2. Go to Passwords/Autofill
3. Find `localhost` or your site URL
4. Delete saved credentials
5. Try logging in again manually

---

### Issue 3: Session/Cookie Issues

**Solution:**
1. Clear browser cookies for the site
2. Close all browser tabs
3. Restart browser
4. Try logging in again

**Or use Incognito/Private mode:**
- Chrome: `Ctrl + Shift + N`
- Firefox: `Ctrl + Shift + P`
- Edge: `Ctrl + Shift + N`

---

### Issue 4: Database Issues

**Solution:**
Run the password reset script:
```bash
python c:\smarts\scripts\reset_admin_password.py
```

This will:
- Reset admin password to `AdminPass123`
- Verify the password works
- Confirm admin role is set correctly

---

## 🧪 Testing Steps

### Step 1: Verify Admin User Exists
```bash
python c:\smarts\scripts\check_admin_login.py
```

Expected output:
```
✅ LOGIN SHOULD WORK!
Email: admin@example.com
Password: AdminPass123
```

### Step 2: Reset Password (if needed)
```bash
python c:\smarts\scripts\reset_admin_password.py
```

### Step 3: Test Login

1. **Open browser in incognito/private mode**
2. **Navigate to login page**: `http://localhost:5000/login`
3. **Enter credentials EXACTLY:**
   - Email: `admin@example.com`
   - Password: `AdminPass123` (case-sensitive!)
4. **Click Login**

---

## 📝 Manual Login Test Checklist

- [ ] Using correct email: `admin@example.com`
- [ ] Using correct password: `AdminPass123` (with capital A and P)
- [ ] No extra spaces before or after email/password
- [ ] Browser autocomplete is disabled or cleared
- [ ] Tried in incognito/private mode
- [ ] Cleared browser cookies
- [ ] Ran password reset script
- [ ] Flask app is running

---

## 🔧 Advanced Troubleshooting

### Check Flask App Logs

When you try to log in, check the terminal where Flask is running for any error messages.

### Enable Debug Mode

In `app.py`, ensure debug mode is on:
```python
if __name__ == "__main__":
    app.run(debug=True)
```

### Test with Python Script

Create a test login simulation:
```python
from app import app, db, User
from werkzeug.security import check_password_hash
from sqlalchemy import func

with app.app_context():
    email = "admin@example.com"
    password = "AdminPass123"
    
    user = User.query.filter(func.lower(User.email) == func.lower(email)).first()
    
    if user:
        print(f"User found: {user.email}")
        if check_password_hash(user.password_hash, password):
            print("✅ Password matches!")
            print(f"Is admin: {user.is_admin}")
        else:
            print("❌ Password does not match")
    else:
        print("❌ User not found")
```

---

## 🎯 Quick Fix Commands

### Reset Admin Password
```bash
python c:\smarts\scripts\reset_admin_password.py
```

### Verify Admin Login
```bash
python c:\smarts\scripts\check_admin_login.py
```

### Check All Users
```bash
python -c "import sys; sys.path.insert(0, 'c:\\smarts'); from app import app, db, User; app.app_context().push(); users = User.query.all(); [print(f'{u.email} - Role: {u.role}') for u in users]"
```

---

## 🚨 If Nothing Works

### Nuclear Option: Recreate Admin User

```python
# Run this in Python console
import sys
sys.path.insert(0, 'c:\\smarts')
from app import app, db, User
from werkzeug.security import generate_password_hash

with app.app_context():
    # Delete old admin
    old_admin = User.query.filter_by(email="admin@example.com").first()
    if old_admin:
        db.session.delete(old_admin)
        db.session.commit()
    
    # Create new admin
    new_admin = User(
        name="Admin User",
        email="admin@example.com",
        password_hash=generate_password_hash("AdminPass123", method="pbkdf2:sha256"),
        role="admin"
    )
    db.session.add(new_admin)
    db.session.commit()
    print("✅ Admin user recreated!")
```

---

## 📞 Still Having Issues?

### Provide This Information:

1. **Browser used**: Chrome/Firefox/Edge/Safari
2. **Error message**: Exact text shown
3. **Flask logs**: Any errors in terminal
4. **Script output**: Results from `check_admin_login.py`
5. **Steps taken**: What you've tried so far

---

## ✅ Expected Behavior After Login

When login is successful:
1. You'll see: "Logged in successfully" (green message)
2. You'll be redirected to: `/admin/dashboard`
3. You'll see admin navigation options
4. You can access admin features

---

## 🎉 Success Indicators

After successful login, you should see:
- ✅ Admin Dashboard
- ✅ "Manage Users" link in sidebar
- ✅ "Manage Books" link in sidebar
- ✅ "Manage Feedback" link in sidebar
- ✅ Admin statistics and charts

---

**Last Updated:** After password reset
**Status:** Admin credentials verified and working
**Credentials:** `admin@example.com` / `AdminPass123`