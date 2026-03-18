import os
from database import get_db_manager, Document

def debug_db():
    db_manager = get_db_manager()
    session = db_manager.get_session()
    
    docs = session.query(Document).order_by(Document.upload_timestamp.desc()).limit(10).all()
    
    print(f"{'ID':<40} | {'Status':<15} | {'Error Message'}")
    print("-" * 100)
    for doc in docs:
        print(f"{doc.id:<40} | {doc.processing_status:<15} | {doc.error_message}")
        
    session.close()

if __name__ == "__main__":
    debug_db()
