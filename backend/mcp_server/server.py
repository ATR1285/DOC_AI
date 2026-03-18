"""
FastMCP Server — updated for fastmcp 1.0 API.
Registers 9 tools and serves via stdio or HTTP.
Run: py -3 mcp_server/server.py
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load .env
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', '..', '.env'))
except ImportError:
    pass

from fastmcp import FastMCP
from services.ocr_service import run_ocr_on_image, extract_pdf_text
from services.storage_service import upload_file
from rules.engine import validate

mcp = FastMCP("DocumentIntelligence")


@mcp.tool()
def run_ocr(image_path: str, dpi: int = 300) -> dict:
    """Run Tesseract OCR on an image file. Returns text and confidence score."""
    return run_ocr_on_image(image_path, dpi=dpi)


@mcp.tool()
def extract_pdf(pdf_path: str) -> dict:
    """Extract text from a PDF. Falls back to OCR for scanned PDFs."""
    return extract_pdf_text(pdf_path)


@mcp.tool()
def classify_document(text: str) -> dict:
    """Classify document type using LLM. Returns doc_type, priority, flags."""
    from pipeline.llm_factory import get_llm
    from langchain_core.messages import HumanMessage, SystemMessage
    import json, re
    llm = get_llm(temperature=0.0)
    response = llm.invoke([
        SystemMessage(content="Classify the document. Return JSON with doc_type, priority, flags."),
        HumanMessage(content=f"Document text:\n{(text or '')[:3000]}"),
    ])
    response_content = str(response.content) if response.content else ""
    content = re.sub(r"```(?:json)?", "", response_content).strip("`").strip()
    try:
        return json.loads(content)
    except Exception:
        return {"doc_type": "Other", "priority": "Standard", "flags": []}


@mcp.tool()
def extract_fields(text: str, doc_type: str) -> dict:
    """Extract structured fields from document text using LLM."""
    from pipeline.llm_factory import get_llm
    from langchain_core.messages import HumanMessage, SystemMessage
    import json, re
    llm = get_llm(temperature=0.0)
    response = llm.invoke([
        SystemMessage(content="Extract fields. Return JSON {field: {value, confidence 0-1}}."),
        HumanMessage(content=f"doc_type={doc_type}\ntext:\n{(text or '')[:4000]}"),
    ])
    response_content = str(response.content) if response.content else ""
    content = re.sub(r"```(?:json)?", "", response_content).strip("`").strip()
    try:
        return json.loads(content)
    except Exception:
        return {}


@mcp.tool()
def validate_fields(fields: dict, doc_type: str) -> dict:
    """Run business rules validation. Returns status, failed_rules, passed_rules."""
    return validate(doc_type, fields)


@mcp.tool()
def save_document(doc_id: str, data: dict) -> bool:
    """Save processed document data to the database."""
    try:
        from database import SessionLocal
        from models.document import Document
        db = SessionLocal()
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            for key, val in data.items():
                if hasattr(doc, key):
                    setattr(doc, key, val)
            db.commit()
        db.close()
        return True
    except Exception as exc:
        print(f"[MCP:save_document] {exc}")
        return False


@mcp.tool()
def assign_reviewer(doc_id: str, role: str) -> dict:
    """Assign document to reviewer role queue."""
    from services.notification_service import send_notification
    ok = send_notification(role, f"New document: {doc_id}", f"Please review {doc_id}.")
    return {"doc_id": doc_id, "assigned_role": role, "notification_sent": ok}


@mcp.tool()
def log_audit_event(doc_id: str, event: dict) -> bool:
    """Write an event to the audit_logs table."""
    try:
        from database import SessionLocal
        from models.audit_log import AuditLog
        db = SessionLocal()
        db.add(AuditLog(
            document_id=doc_id,
            event_type=event.get("event_type", "UNKNOWN"),
            agent=event.get("agent"),
            payload=event,
        ))
        db.commit()
        db.close()
        return True
    except Exception as exc:
        print(f"[MCP:log_audit_event] {exc}")
        return False


@mcp.tool()
def upload_to_storage(file_path: str) -> str:
    """Upload file to MinIO (or local fallback). Returns URL/path."""
    return upload_file(file_path)


if __name__ == "__main__":
    print("[MCP Server] Starting on port 8001...")
    # fastmcp 1.0 uses run() with transport kwarg
    try:
        mcp.run(transport="http", port=8001)
    except TypeError:
        # Older fastmcp API fallback
        mcp.run()
