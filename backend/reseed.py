"""
Script to manually reset and re-seed all default users with bcrypt hashed passwords.
"""
import os
import sys

# Force local dev settings so we use SQLite
os.environ.setdefault("DATABASE_URL", "sqlite:///./docai_local.db")

from database import get_db_manager
from database import User
from api.routes.auth import get_password_hash
import uuid

def seed_users():
    db = get_db_manager().get_session()
    try:
        defaults = [
            ("admin123@gmail.com",     "Admin User",         "123456",        "admin"),
            ("admin@docai.local",      "System Admin",       "admin123",      "admin"),
            ("senior@docai.local",     "Senior Reviewer",    "senior123",     "senior_reviewer"),
            ("analyst@docai.local",    "Analyst User",       "analyst123",    "analyst"),
            ("compliance@docai.local", "Compliance Officer", "compliance123", "compliance"),
            ("viewer@docai.local",     "Read-Only Viewer",   "viewer123",     "viewer"),
        ]
        
        updated = 0
        added = 0
        
        for email, name, pw, role in defaults:
            user = db.query(User).filter(User.email == email).first()
            if user:
                user.password_hash = get_password_hash(pw)
                updated = updated + 1
            else:
                db.add(User(
                    user_id=str(uuid.uuid4()),
                    email=email,
                    full_name=name,
                    password_hash=get_password_hash(pw),
                    role=role,
                ))
                added = added + 1
                
        db.commit()
        print(f"Successfully seeded users. Added: {added}, Updated: {updated}")
    except Exception as e:
        print(f"Error seeding users: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_users()
