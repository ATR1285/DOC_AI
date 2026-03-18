import os
from database.db_manager import get_db_manager
from database.models import Document

def debug_doc(doc_id):
    db_manager = get_db_manager()
    session = db_manager.get_session()
    
    doc = session.query(Document).filter(Document.id == doc_id).first()
    
    if doc:
        print("="*50)
        print(f"ID: {doc.id}")
        print(f"Status: {doc.processing_status}")
        print(f"Stage: {doc.pipeline_stage}")
        print(f"Error Message: {doc.error_message}")
        print("-" * 50)
        print(f"Confidence: {doc.confidence_score}")
        print(f"Department: {doc.assigned_department}")
        print("="*50)
    else:
        print("Document not found.")
        
    session.close()

if __name__ == "__main__":
    import sys
    doc_id = sys.argv[1] if len(sys.argv) > 1 else "55c8e5fc-02f3-41bb-959b-bfc94366883a"
    debug_doc(doc_id)
