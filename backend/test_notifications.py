import asyncio
import os
from dotenv import load_dotenv

# Set dummy env for local dev if not exists
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
load_dotenv()

from components.notifications import notification_service
from database import get_db_manager, User, Document

async def test_notification_direct():
    print("--- Testing Notification Service Direct ---")
    # Test simulated email
    success = notification_service.send_rejection_email(
        to_email="test-user@example.com",
        filename="bad_document.pdf",
        reason="The document is blurry and contains no recognizable text."
    )
    print(f"Notification success: {success}")

async def test_integration_logic():
    print("\n--- Testing Integration Logic (Mock) ---")
    # We'll simulate what happens in the orchestrator
    doc_id = "test-doc-123"
    filename = "fake_invoice.png"
    reason = "AI detected high risk level."
    
    db_manager = get_db_manager()
    session = db_manager.get_session()
    
    # 1. Ensure a test user exists
    test_user = session.query(User).filter(User.user_id == "user-admin-001").first()
    if not test_user:
        print("Creating test user...")
        test_user = User(
            user_id="user-admin-001",
            username="admin",
            email="admin@docai.local",
            role="admin",
            password_hash="dummy"
        )
        session.add(test_user)
        session.commit()
    
    print(f"Sender Email: {test_user.email}")
    
    # 2. Simulate Orchestrator Rejection
    print(f"Triggering rejection for doc {doc_id}...")
    notification_service.send_rejection_email(test_user.email, filename, reason)
    
    session.close()

if __name__ == "__main__":
    asyncio.run(test_notification_direct())
    asyncio.run(test_integration_logic())
