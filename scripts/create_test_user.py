import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, db, User
from werkzeug.security import generate_password_hash

def create_test_user():
    with app.app_context():
        user = User.query.filter_by(email="testuser2@example.com").first()
        if user:
            print("Test user already exists.")
            return
        user = User(
            name="Test User 2",
            email="testuser2@example.com",
            password_hash=generate_password_hash("Test@1234", method="pbkdf2:sha256"),
            role="user"
        )
        db.session.add(user)
        db.session.commit()
        print("Test user created successfully.")

if __name__ == "__main__":
    create_test_user()
