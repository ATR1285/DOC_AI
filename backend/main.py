"""
FastAPI application — uses lifespan for startup/shutdown.
Supports SQLite (local dev) and PostgreSQL (Docker/production).
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from config import settings
from database import get_db_manager, seed_database



@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic."""
    # ── Startup ──────────────────────────────────────────────────────────────
    print("[Startup] Initialising database...")
    # DatabaseManager.__init__ automatically creates all tables
    get_db_manager()
    # Seeding (checks for existing users internally)
    seed_database()

    print("[Startup] Initializing OCR Engine...")
    from agents.ocr_engine import OCREngine
    OCREngine()

    print("[Startup] Ready")
    yield

    # ── Shutdown ─────────────────────────────────────────────────────────────
    print("[Shutdown] Bye.")



# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Agentic Document Intelligence API",
    description="Multi-Agent AI system for autonomous document processing",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Security Headers Middleware ─────────────────────────────────────────────
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob:; "
        "frame-ancestors 'none';"
    )
    # Hide server identity
    if "server" in response.headers:
        del response.headers["server"]
    return response


# ── Static Files ──────────────────────────────────────────────────────────────
os.makedirs("./uploads", exist_ok=True)
app.mount("/api/uploads", StaticFiles(directory="./uploads"), name="uploads")

# ── Routers ───────────────────────────────────────────────────────────────────
from api.routes.auth import router as auth_router
from api.routes.documents import router as doc_router
from api.routes.dashboard import audit_router, dashboard_router

app.include_router(auth_router)
app.include_router(doc_router)
app.include_router(audit_router)
app.include_router(dashboard_router)


# ── Health ────────────────────────────────────────────────────────────────────
@app.get("/api/health", tags=["system"])
@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "docai-backend", "db": settings.database_url.split("://")[0]}

@app.get("/async_health", tags=["system"])
async def async_health():
    return {"status": "ok_async"}

@app.get("/", tags=["system"])
def root():
    return {"message": "Agentic Document Intelligence System", "docs": "/docs", "version": "1.0.0"}
