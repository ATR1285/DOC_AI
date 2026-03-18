import requests
import time
import os

BASE_URL = "http://127.0.0.1:8000/api"
DOC_PATH = "uploads/0c99a106-0f01-4d27-9116-62d878e703b0.pdf"

def verify():
    print("--- Starting End-to-End Verification ---")
    
    # 1. Health Check
    try:
        health = requests.get(f"{BASE_URL}/health").json()
        print(f"[1] Health Check: {health['status']} (Backend is UP)")
    except Exception as e:
        print(f"[!] Health Check Failed: {e}")
        return

    # 2. Login
    try:
        login_data = {"username": "admin@agentic.ai", "password": "admin123"}
        resp = requests.post(f"{BASE_URL}/auth/login", data=login_data)
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"[2] Login: SUCCESS (Token acquired)")
    except Exception as e:
        print(f"[!] Login Failed: {e}")
        return

    # 3. Upload
    try:
        with open(DOC_PATH, "rb") as f:
            files = {"file": ("test_verify.pdf", f, "application/pdf")}
            resp = requests.post(f"{BASE_URL}/documents/upload", headers=headers, files=files)
            doc_id = resp.json()["doc_id"]
            print(f"[3] Upload: SUCCESS (Doc ID: {doc_id})")
    except Exception as e:
        print(f"[!] Upload Failed: {e}")
        return

    # 4. Poll Status
    print("[4] Processing Stage Tracking:")
    start_time = time.time()
    last_stage = None
    while True:
        try:
            resp = requests.get(f"{BASE_URL}/documents/{doc_id}/status", headers=headers).json()
            status = resp["status"]
            stage = resp.get("pipeline_stage", "unknown")
            
            if stage != last_stage:
                print(f"    - Current Stage: {stage} (Status: {status})")
                last_stage = stage
            
            if status in ["COMPLETE", "FAILED", "PENDING_REVIEW"]:
                print(f"[5] Pipeline Finished: {status} in {time.time() - start_time:.2f}s")
                break
        except Exception as e:
            print(f"    [!] Polling Error: {e}")
        
        time.sleep(1)
        if time.time() - start_time > 120:
            print("[!] Timeout reached (120s)")
            break

    # 6. Verify Result Data
    try:
        result = requests.get(f"{BASE_URL}/documents/{doc_id}/result", headers=headers).json()
        print("\n--- Final Extraction Result ---")
        print(f"Document Type: {result.get('doc_type')} / {result.get('document_type')}")
        print(f"Priority: {result.get('priority')}")
        print("Extracted Data Snippet:", str(result.get('extracted_data', {}))[:100] + "...")
        
        if result.get('extracted_data'):
            print("[OK] Data successfully extracted and visible in API result.")
        else:
            print("[!] DATA MISSING in final result.")
    except Exception as e:
        print(f"[!] Result Verification Failed: {e}")

if __name__ == "__main__":
    verify()
