"""
Audit log and Dashboard API routes.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from database.models import AuditLog, Document, User
from api.routes.auth import get_current_user, require_role

audit_router = APIRouter(prefix="/api/audit", tags=["audit"])
dashboard_router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


# ── Audit ─────────────────────────────────────────────────────────────────────
@audit_router.get("/{doc_id}")
def get_audit_trail(
    doc_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return the full chronological audit trail for a document."""
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.document_id == doc_id)
        .order_by(AuditLog.timestamp.asc())
        .all()
    )
    return {
        "doc_id": doc_id, 
        "events": [{
            "id": l.id,
            "timestamp": l.timestamp.isoformat(),
            "action": l.action,
            "user_id": l.user_id,
            "details": l.details
        } for l in logs]
    }


# ── Dashboard ─────────────────────────────────────────────────────────────────
@dashboard_router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return processing statistics for the dashboard."""
    total = db.query(Document).count()
    if total == 0:
        return {
            "total_documents": 0,
            "by_status": {
                "pending": 0, "processing": 0, "pending_review": 0,
                "complete": 0, "failed": 0, "reviewed": 0
            },
            "by_doc_type": {},
            "by_risk_level": {},
            "avg_confidence_score": 0.0,
            "auto_processed_rate": 0.0
        }

    pending = db.query(Document).filter(Document.processing_status == "PENDING").count()
    processing = db.query(Document).filter(Document.processing_status == "PROCESSING").count()
    
    # Review statuses from routing_decision
    pending_review = db.query(Document).filter(
        Document.routing_decision.in_(["ANALYST_REVIEW", "COMPLIANCE_REVIEW"])
    ).count()
    
    complete = db.query(Document).filter(Document.routing_decision == "AUTO_PROCESS").count()
    failed = db.query(Document).filter(Document.processing_status == "FAILED").count()
    reviewed = db.query(Document).filter(Document.routing_decision.like("REVIEWED_%")).count()

    # Doc type breakdown
    type_counts = {}
    for row in db.query(Document.document_type).filter(Document.document_type.isnot(None)).all():
        dtype = row[0]
        type_counts[dtype] = type_counts.get(dtype, 0) + 1

    # Risk level breakdown (replaces priority)
    risk_counts = {}
    for row in db.query(Document.risk_level).filter(Document.risk_level.isnot(None)).all():
        risk = row[0]
        risk_counts[risk] = risk_counts.get(risk, 0) + 1

    # Average confidence
    conf_scores = [d[0] for d in db.query(Document.confidence_score).filter(Document.confidence_score.isnot(None)).all()]
    avg_conf = sum(conf_scores) / len(conf_scores) if conf_scores else 0.0

    return {
        "total_documents": total,
        "by_status": {
            "pending": pending,
            "processing": processing,
            "pending_review": pending_review,
            "complete": complete,
            "failed": failed,
            "reviewed": reviewed,
        },
        "by_doc_type": type_counts,
        "by_risk_level": risk_counts,
        "avg_confidence_score": round(avg_conf, 3) if avg_conf is not None else 0.0,
        "auto_processed_rate": round(complete / total, 3) if total else 0.0,
    }

