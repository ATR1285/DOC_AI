import asyncio
import os
from dotenv import load_dotenv
load_dotenv()

from pipeline.orchestrator import orchestrator
from database import get_db_manager, Document

async def reprocess(doc_id):
    db_manager = get_db_manager()
    session = db_manager.get_session()
    doc = session.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        print("Doc not found")
        return
    
    file_path = doc.storage_path
    filename = doc.filename
    print(f"Reprocessing {doc_id} ({filename}) from {file_path}")
    
    # We need to ensure the file exists
    if not os.path.exists(file_path):
        print(f"File not found at {file_path}")
        return
        
    try:
        result = await orchestrator.process_document(file_path, filename, doc_id)
        print("Success!")
        print(result)
    except Exception as e:
        print(f"FAILED: {e}")

if __name__ == "__main__":
    import sys
    doc_id = sys.argv[1] if len(sys.argv) > 1 else "04a3bd03-90c3-46b7-93cb-49a73e5256b5"
    asyncio.run(reprocess(doc_id))
