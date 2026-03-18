import sys
import httpx
import time

try:
    print("Sending POST request to http://localhost:8000/api/auth/login")
    start = time.time()
    response = httpx.post(
        "http://localhost:8000/api/auth/login",
        data={"username": "admin@docai.local", "password": "admin123"},
        timeout=10
    )
    print(f"Elapsed: {time.time() - start:.2f}s")
    print(f"Status: {response.status_code}")
    print(f"Body: {response.text}")
except Exception as e:
    print(f"Error: {e}")
