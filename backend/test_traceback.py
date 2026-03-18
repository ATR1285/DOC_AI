import traceback
import sys
import os

# Ensure backend imports work
sys.path.append(os.getcwd())

from agents.ocr_engine import OCREngine
from components.ingestion import IngestionPipeline

def test_ingest():
    print("--- Traceback Test: PDF Ingestion ---")
    file_path = "uploads/0c99a106-0f01-4d27-9116-62d878e703b0.pdf"
    
    if not os.path.exists(file_path):
        print(f"[!] File not found: {file_path}")
        return

    pipeline = IngestionPipeline()
    print("[1] IngestionPipeline initialized.")
    
    try:
        print(f"[2] Attempting extract_text on {file_path}")
        result = pipeline.extract_text(file_path, "pdf")
        
        if not result["success"]:
            print(f"[!] Extraction FAILED: {result['error']}")
        else:
            print("[OK] Extraction SUCCESS!")
            print(f"Text Snippet: {result['text'][:100]}...")
            
    except Exception:
        print("[!!!] CRASH in IngestionPipeline:")
        traceback.print_exc()

if __name__ == "__main__":
    test_ingest()
