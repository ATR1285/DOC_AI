from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import uuid
import json

from database import get_db_manager
from database.models import Document, AuditLog

class ExecutionLayer:
    """Deterministic execution - NOT an agent"""
    
    def calculate_sla(self, priority: str, priority_override: Optional[str] = None) -> datetime:
        """Calculate SLA deadline"""
        sla_map = {
            "urgent": 4,
            "critical": 24,
            "high": 48,
            "standard": 72,
            "low": 168
        }
        
        effective_priority = priority_override or priority
        if not effective_priority:
            effective_priority = "standard"
            
        hours = sla_map.get(effective_priority.lower(), 72)
        
        return datetime.utcnow() + timedelta(hours=hours)
    
    def save_document(self, doc_data: dict) -> str:
        """Save document to the new database schema"""
        db_manager = get_db_manager()
        session = db_manager.get_session()
        try:
            doc = session.query(Document).filter_by(id=doc_data['id']).first()
            if not doc:
                doc = Document(id=doc_data['id'])
                # Default to admin user if not provided (required by FK)
                doc.uploaded_by = doc_data.get('uploaded_by', 'user-admin-001')
                session.add(doc)
            
            doc.filename = doc_data['filename']
            doc.storage_path = doc_data['file_path']
            doc.file_hash = doc_data.get('file_hash', 'pending_hash')
            doc.file_size = doc_data.get('file_size', 0)
            
            doc.document_type = doc_data.get('document_type')
            doc.sub_type = doc_data.get('sub_type')
            
            # Map validation results
            val_status = doc_data.get('validation_status', 'PASS')
            routing = doc_data.get('routing_decision', 'AUTO_PROCESS')
            
            doc.processing_status = 'COMPLETE'
            doc.validation_status = val_status
            doc.extracted_data = doc_data.get('extracted_data')
            doc.validation_results = {
                "status": val_status,
                "failed_rules": [{"rule": "Risk Factor", "field": "overall", "actual": r} for r in doc_data.get('risk_factors', [])],
                "validations": {}
            }
            doc.confidence_score = doc_data.get('confidence_score')
            doc.routing_decision = routing
            doc.risk_level = doc_data.get('risk_level', 'low')
            doc.priority = doc_data.get('priority', 'standard')
            doc.assigned_department = doc_data.get('assigned_department')
            doc.sla_deadline = doc_data.get('sla_deadline')
            doc.error_message = None  # Clear any previous error
            doc.completed_at = datetime.utcnow()
            
            session.commit()
            return doc.id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def save_failed_document(self, doc_id: str, filename: str, file_path: str, error_msg: str, uploaded_by: str = 'user-admin-001'):
        db_manager = get_db_manager()
        session = db_manager.get_session()
        try:
            doc = session.query(Document).filter_by(id=doc_id).first()
            if not doc:
                doc = Document(id=doc_id)
                doc.uploaded_by = uploaded_by
                session.add(doc)
            doc.filename = filename
            doc.storage_path = file_path
            doc.file_hash = 'failed'
            doc.processing_status = 'FAILED'
            doc.error_message = error_msg
            session.commit()
        except:
            session.rollback()
        finally:
            session.close()

    def log_audit_trail(self, doc_id: str, action: str, details: dict, user_id: str = 'user-admin-001'):
        """Audit logging to the new schema"""
        db_manager = get_db_manager()
        session = db_manager.get_session()
        try:
            log = AuditLog(
                id=str(uuid.uuid4()),
                document_id=doc_id,
                user_id=user_id,
                action=action,
                details=details,
                timestamp=datetime.utcnow()
            )
            session.add(log)
            session.commit()
        except Exception as e:
            session.rollback()
            print(f"[Audit Error] {e}")
        finally:
            session.close()

