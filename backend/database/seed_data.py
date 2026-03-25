"""
Seed initial data into database.
Creates default admin user and sample data for testing.
"""

import uuid
from datetime import datetime, timedelta
from .models import User, Document, AuditLog, UserConsent
from .db_manager import get_db_manager
import bcrypt


def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    salt = bcrypt.gensalt()
    # Ensure password is bytes, then hash, then decode back to string for storage
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def seed_users(db):
    """Create default users"""
    users = [
        {
            "user_id": "user-admin-001",
            "email": "admin@agentic.ai",
            "password_hash": hash_password("admin123"),
            "full_name": "System Administrator",
            "role": "admin",
            "departments": ["all"],
            "is_active": True
        },
        {
            "user_id": "user-analyst-001",
            "email": "analyst@agentic.ai",
            "password_hash": hash_password("analyst123"),
            "full_name": "Finance Analyst",
            "role": "analyst",
            "departments": ["Accounts_Payable", "Accounts_Receivable"],
            "is_active": True
        },
        {
            "user_id": "user-viewer-001",
            "email": "viewer@agentic.ai",
            "password_hash": hash_password("viewer123"),
            "full_name": "Document Viewer",
            "role": "viewer",
            "departments": ["Legal_Compliance"],
            "is_active": True
        }
    ]

    for user_data in users:
        # Check if user exists
        existing = db.query(User).filter_by(email=user_data['email']).first()
        if not existing:
            user = User(**user_data)
            db.add(user)
            print(f"[DB] Created user: {user_data['email']} (password: {user_data['email'].split('@')[0]}123)")

    db.commit()


def seed_sample_documents(db):
    """Create sample documents for testing"""
    sample_docs = [
        {
            "id": str(uuid.uuid4()),
            "filename": "invoice_001.pdf",
            "storage_path": "2026/03/sample_invoice_001.pdf.enc",
            "file_hash": "abc123" + "0" * 58,
            "file_size": 1024000,
            "uploaded_by": "user-admin-001",
            "processing_status": "completed",
            "document_type": "invoice",
            "sub_type": "purchase_invoice",
            "extracted_data": {
                "vendor_name": "ABC Supplies Ltd",
                "invoice_number": "INV-2026-001",
                "invoice_date": "2026-03-15",
                "total_amount": 15000.00,
                "currency": "INR"
            },
            "confidence_score": 0.94,
            "validation_status": "PASS",
            "risk_level": "low",
            "routing_decision": "AUTO_PROCESS",
            "assigned_department": "Finance / Accounts Department",
            "priority": "standard",
            "encrypted": True
        },
        {
            "id": str(uuid.uuid4()),
            "filename": "aadhaar_scan.jpg",
            "storage_path": "2026/03/sample_aadhaar.jpg.enc",
            "file_hash": "def456" + "0" * 58,
            "file_size": 512000,
            "uploaded_by": "user-analyst-001",
            "processing_status": "completed",
            "document_type": "kyc",
            "sub_type": "aadhaar",
            "extracted_data": {
                "aadhaar_number": "123456789012",
                "full_name": "John Doe",
                "dob": "1990-05-15",
                "address": "123 Main St, Mumbai"
            },
            "confidence_score": 0.88,
            "validation_status": "PARTIAL",
            "risk_level": "medium",
            "routing_decision": "COMPLIANCE_REVIEW",
            "assigned_department": "Legal Department",
            "priority": "high",
            "encrypted": True
        }
    ]

    for doc_data in sample_docs:
        doc = Document(**doc_data)
        db.add(doc)
        print(f"[DB] Created sample document: {doc_data['filename']}")

    db.commit()


def seed_database():
    """Main seeding function"""
    print("\n[DB] Seeding database...\n")
    
    db_manager = get_db_manager()
    db = db_manager.get_session()

    try:
        seed_users(db)
        seed_sample_documents(db)
        
        print("\n[DB] Database seeded successfully!")
        print("\n[DB] Default login credentials:")
        print("   Admin:   admin@agentic.ai / admin123")
        print("   Analyst: analyst@agentic.ai / analyst123")
        print("   Viewer:  viewer@agentic.ai / viewer123\n")


    except Exception as e:
        print(f"\n[DB] Seeding failed: {e}")
        db.rollback()

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
