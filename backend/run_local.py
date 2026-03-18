"""
Local development runner — starts the system with SQLite (no PostgreSQL/Redis/Docker needed).
Run: py -3 run_local.py
"""
import os
import sys

# ── Force local dev settings ──────────────────────────────────────────────────
os.environ.setdefault("DATABASE_URL", "sqlite:///./docai_local.db")
os.environ.setdefault("REDIS_URL", "memory://")
os.environ.setdefault("LLM_PROVIDER", "groq")
os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("SECRET_KEY", "local-dev-secret-key-change-in-production")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
os.environ.setdefault("MINIO_ENDPOINT", "")
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
os.environ.setdefault("FLAGS_allocator_strategy", "auto_growth")

# Load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
except ImportError:
    pass

# Force UTF-8 output on Windows terminals
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    
    # Fix Python 3.14 asyncio deadlock on Windows
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("  DocAI -- Local Dev Mode (SQLite, no Docker needed)")
    print("=" * 60)
    print()

    groq_key = os.environ.get("GROQ_API_KEY", "")
    if not groq_key or groq_key == "your_groq_key_here":
        print("[!] WARNING: GROQ_API_KEY not set.")
        print("    LLM features (classifier, extractor) will fail.")
        print("    Set it in the .env file in the project root.")
        print()
    else:
        display_key = groq_key[:10] if groq_key else "MISSING"
        print(f"[OK] GROQ_API_KEY detected ({display_key}...)")

    print(f"[OK] Python {sys.version.split()[0]} ({sys.executable})")
    print("[OK] Database: SQLite (docai_local.db)")
    print("[OK] Pipeline: synchronous background tasks")
    
    # Check for PaddleOCR
    try:
        from paddleocr import PaddleOCR
        print("[OK] OCR Engine: PaddleOCR (Ready)")
    except ImportError:
        print("[!] WARNING: PaddleOCR not found in this environment.")
        print("    Ingestion (OCR) will fail. Use the virtual environment.")

    print()
    print("  API Swagger : http://localhost:8000/docs")
    print("  Frontend    : run  npm.cmd run dev  in frontend/")
    print()

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
    )

