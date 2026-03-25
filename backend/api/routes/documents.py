"""
Document API routes — works with and without Celery/Redis.
In local dev mode (REDIS_URL=memory://), the pipeline runs synchronously in a thread.
"""
from __future__ import annotations

import os
import hashlib
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from database.models import Document, User, AuditLog
from api.routes.auth import get_current_user, require_role
from components.notifications import notification_service

router = APIRouter(prefix="/api/documents", tags=["documents"])

UPLOAD_DIR = Path("./uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".tiff", ".bmp", ".docx", ".txt"}
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB

# Magic bytes for MIME type verification
MIME_SIGNATURES = {
    b"%PDF":         ".pdf",
    b"\xff\xd8\xff": ".jpg",
    b"\x89PNG":      ".png",
    b"PK\x03\x04":   ".docx",   # ZIP-based (docx)
    b"II*\x00":      ".tiff",
    b"MM\x00*":      ".tiff",
    b"BM":           ".bmp",
}


def _validate_mime(data: bytes, declared_ext: str) -> bool:
    """Return True if the file's magic bytes are consistent with its extension."""
    # Plain text has no magic bytes — allow it through
    if declared_ext == ".txt":
        return True
    for magic, ext in MIME_SIGNATURES.items():
        if data.startswith(magic):
            # JPEG extensions overlap (.jpg / .jpeg)
            if ext == ".jpg" and declared_ext in (".jpg", ".jpeg"):
                return True
            if ext == declared_ext:
                return True
            return False  # magic matches a *different* type
    return False  # unknown magic — reject


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class ReviewRequest(BaseModel):
    decision: str
    notes: Optional[str] = None


def _run_pipeline_bg(doc_id: str, file_path: str, filename: str) -> None:
    """
    Run the new 2-Agent pipeline asynchronously in a background thread.
    """
    import asyncio
    from pipeline.orchestrator import orchestrator
    
    # Try Celery first if configured
    use_celery = (
        not settings.redis_url.startswith("memory://")
        and "redis" in settings.redis_url
    )

    if use_celery:
        try:
            from tasks.pipeline_task import process_document_task
            process_document_task.delay(doc_id, file_path, filename)
            return
        except Exception:
            pass  # Fall through to sync execution
            
    # Run new 2-agent system
    try:
        from database import get_db_manager
        db_manager = get_db_manager()
        session = db_manager.get_session()
        doc = session.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.processing_status = "processing"
            session.commit()
        session.close()
        
        # Async execution block for the pipeline
        asyncio.run(orchestrator.process_document(file_path, filename, doc_id))
        
    except Exception as exc:
        print(f"[Pipeline BG] ERROR for doc {doc_id}: {exc}")
        try:
            session = db_manager.get_session()
            doc = session.query(Document).filter(Document.id == doc_id).first()
            if doc:
                doc.processing_status = "FAILED"
                doc.error_message = str(exc)
                session.commit()
            session.close()
        except Exception:
            pass


# ── Upload ────────────────────────────────────────────────────────────────────
@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"File type '{ext}' not supported. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    # Read file content — enforce size limit
    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum allowed size is {MAX_FILE_SIZE_BYTES // (1024*1024)} MB.",
        )

    # Validate actual MIME type via magic bytes
    if not _validate_mime(content[:16], ext):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Invalid file content. The file does not match its extension '{ext}'.",
        )

    doc_id = str(uuid.uuid4())
    safe_name = f"{doc_id}{ext}"
    local_path = UPLOAD_DIR / safe_name

    with open(local_path, "wb") as f:
        f.write(content)

    file_hash = _sha256(local_path)

    doc = Document(
        id=doc_id,
        filename=file.filename,
        storage_path=str(local_path),
        file_hash=file_hash,
        file_size=len(content),
        uploaded_by=current_user.user_id,
        processing_status="PENDING",
    )
    db.add(doc)
    db.commit()

    # Run pipeline in background (sync fallback)
    background_tasks.add_task(_run_pipeline_bg, doc_id, str(local_path), file.filename)

    return {
        "doc_id": doc_id,
        "filename": file.filename,
        "status": "PENDING",
        "message": "Document queued for processing",
    }


# ── Status ────────────────────────────────────────────────────────────────────
@router.get("/{doc_id}/status")
def get_status(
    doc_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "doc_id": doc_id,
        "status": doc.processing_status,
        "pipeline_stage": doc.pipeline_stage,
        "document_type": doc.document_type,
        "doc_type": doc.document_type,
        "routing_decision": doc.routing_decision,
        "confidence_score": doc.confidence_score,
        "priority": doc.priority,
        "updated_at": (doc.completed_at or doc.upload_timestamp).isoformat(),
    }


# ── Full result ───────────────────────────────────────────────────────────────
@router.get("/{doc_id}/result")
def get_result(
    doc_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Build a file_path the frontend can use to preview the file.
    # Look for the file directly in uploads/ using the doc_id as the filename prefix.
    # This is robust regardless of how storage_path was stored or the CWD.
    file_path: str | None = None
    uploads_dir = Path(__file__).parent.parent.parent / "uploads"
    if uploads_dir.exists():
        for f in uploads_dir.iterdir():
            if f.name.startswith(doc_id):
                file_path = f"uploads/{f.name}"
                break
    # fallback: try storage_path directly
    if not file_path and doc.storage_path:
        sp = Path(doc.storage_path)
        if sp.exists():
            file_path = f"uploads/{sp.name}"

    return {
        "id": doc.id,
        "filename": doc.filename,
        "file_name": doc.filename,
        "file_path": file_path,
        "status": doc.processing_status,
        "document_type": doc.document_type,
        "doc_type": doc.document_type,
        "sub_type": doc.sub_type,
        "extracted_data": doc.extracted_data,
        "extracted_fields": doc.extracted_data,
        "validation_results": doc.validation_results,
        "confidence_score": doc.confidence_score,
        "priority": doc.priority,
        "risk_level": doc.risk_level,
        "routing_decision": doc.routing_decision,
        "assigned_department": doc.assigned_department,
        "sla_deadline": doc.sla_deadline.isoformat() if doc.sla_deadline else None,
        "upload_timestamp": doc.upload_timestamp.isoformat(),
        "completed_at": doc.completed_at.isoformat() if doc.completed_at else None,
        "error_message": doc.error_message
    }


# ── Review queue (role-filtered) ──────────────────────────────────────────────
@router.get("/queue")
def get_queue(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role = current_user.role
    # In the new schema, we use routing_decision to filter
    query = db.query(Document).filter(Document.processing_status == "COMPLETE")
    
    if role == "analyst":
        query = query.filter(Document.routing_decision == "ANALYST_REVIEW")
    elif role == "compliance":
        query = query.filter(Document.routing_decision == "COMPLIANCE_REVIEW")
    elif role == "admin":
        pass
    else:
        return []
        
    results = query.order_by(Document.upload_timestamp.desc()).limit(100).all()
    return [{
        "id": d.id,
        "filename": d.filename,
        "file_name": d.filename,
        "status": d.processing_status,
        "document_type": d.document_type,
        "doc_type": d.document_type,
        "routing_decision": d.routing_decision,
        "upload_timestamp": d.upload_timestamp.isoformat()
    } for d in results]


# ── Submit review ─────────────────────────────────────────────────────────────
@router.patch("/{doc_id}/review")
def submit_review(
    doc_id: str,
    body: ReviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin", "analyst")),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc.routing_decision = f"REVIEWED_{body.decision}"
    doc.completed_at = datetime.utcnow()
    
    # Audit log
    audit = AuditLog(
        id=str(uuid.uuid4()),
        user_id=user.user_id,
        action="EDIT",
        document_id=doc.id,
        details={"decision": body.decision, "notes": body.notes}
    )
    db.add(audit)
    
    # Rejection Email for Human Review
    if body.decision.upper() == "REJECT":
        user_uploaded = db.query(User).filter(User.user_id == doc.uploaded_by).first()
        if user_uploaded and user_uploaded.email:
            notification_service.send_rejection_email(
                to_email=user_uploaded.email,
                filename=doc.filename,
                reason=body.notes or "Reviewer found discrepancies in document."
            )

    db.commit()
    
    return {"doc_id": doc_id, "decision": body.decision, "status": "reviewed"}


# ── List all ──────────────────────────────────────────────────────────────────
@router.get("/")
def list_documents(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    total = db.query(Document).count()
    docs = db.query(Document).order_by(Document.upload_timestamp.desc()).offset(offset).limit(limit).all()
    return {"total": total, "documents": [d.to_dict() for d in docs]}
