import os
from database.db_manager import get_db_manager
from database.models import AuditLog

def debug_audit(doc_id):
    db_manager = get_db_manager()
    session = db_manager.get_session()
    
    logs = session.query(AuditLog).filter(AuditLog.document_id == doc_id).order_by(AuditLog.timestamp.asc()).all()
    
    print(f"Audit Logs for {doc_id}:")
    for log in logs:
        print(f"[{log.timestamp}] {log.action}")
        print(f"Details: {log.details}")
        print("-" * 30)
        
    session.close()

if __name__ == "__main__":
    import sys
    doc_id = sys.argv[1] if len(sys.argv) > 1 else "55c8e5fc-02f3-41bb-959b-bfc94366883a"
    debug_audit(doc_id)
