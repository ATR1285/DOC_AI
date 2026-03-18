import os
import uuid
import time
import logging
from typing import Dict, Any, Optional

from database import get_db_manager, Document, User

from components.ingestion import IngestionPipeline
from components.execution import ExecutionLayer
from components.notifications import notification_service
from agents.understanding_agent import UnderstandingAgent
from agents.validation_agent import ValidationAgent
from models.schemas import UnderstandingAgentOutput, ValidationDecisionOutput

logger = logging.getLogger(__name__)

class AgenticDocumentSystem:
    """Main orchestrator for the 2-agent system"""
    
    def __init__(self):
        # Initialize deterministic components
        self.ingestion = IngestionPipeline()
        self.execution = ExecutionLayer()
        
        # Initialize AI Agents
        self.understanding_agent = UnderstandingAgent()
        self.validation_agent = ValidationAgent()
    
    async def process_document(self, file_path: str, filename: str, doc_id: Optional[str] = None) -> Dict[str, Any]:
        """Main processing pipeline matching the 4-layer architecture"""
        if not doc_id:
            doc_id = str(uuid.uuid4())
        
        try:
            # Helper to update status
            def update_stage(stage: str, status: str = "PROCESSING"):
                db_manager = get_db_manager()
                with db_manager.get_session() as session:
                    doc = session.query(Document).filter(Document.id == doc_id).first()
                    if doc:
                        doc.pipeline_stage = stage
                        doc.processing_status = status
                        session.commit()

            # STEP 1: Ingestion (Deterministic)
            print(f"[{doc_id}] Step 1: Ingestion Pipeline")
            update_stage("ingest")
            
            file_size = os.path.getsize(file_path)
            validation = self.ingestion.validate_file(file_path, file_size)
            
            if not validation['valid']:
                self.execution.save_failed_document(doc_id, filename, file_path, validation['error'])
                return {"error": validation['error'], "doc_id": doc_id}
            
            ocr_result = self.ingestion.extract_text(file_path, filename.split('.')[-1])
            
            if not ocr_result['success']:
                self.execution.save_failed_document(doc_id, filename, file_path, ocr_result['error'])
                return {"error": ocr_result['error'], "doc_id": doc_id}
            
            # STEP 2: Understanding Agent (AI Agent #1)
            print(f"[{doc_id}] Step 2: Understanding Agent (LLM Call #1)")
            update_stage("classify")
            
            start_time = time.time()
            understanding_output: UnderstandingAgentOutput = await self.understanding_agent.run(
                filename=filename,
                ocr_text=ocr_result['text'],
                ocr_confidence=ocr_result['ocr_confidence']
            )
            understanding_time = time.time() - start_time
            print(f"[{doc_id}] Understanding Agent took {understanding_time:.2f}s")
            
            # Update stage for extraction (happens within the same agent run usually, but we split for UI)
            update_stage("extract")

            # STEP 3: Validation & Decision Agent (AI Agent #2)
            print(f"[{doc_id}] Step 3: Validation & Decision Agent (LLM Call #2)")
            update_stage("validate")
            
            start_time = time.time()
            decision_output: ValidationDecisionOutput = await self.validation_agent.run(
                doc_id=doc_id,
                understanding_output=understanding_output
            )
            validation_time = time.time() - start_time
            print(f"[{doc_id}] Validation Agent took {validation_time:.2f}s")
            
            # STEP 4: Execution Layer (Deterministic)
            print(f"[{doc_id}] Step 4: Execution Layer")
            update_stage("route")
            
            sla_deadline = self.execution.calculate_sla(
                priority=understanding_output.priority_level,
                priority_override=decision_output.priority_override
            )
            
            # Save to database
            update_stage("collaborate")
            doc_data = {
                "id": doc_id,
                "filename": filename,
                "file_path": file_path,
                "document_type": understanding_output.document_type,
                "sub_type": understanding_output.sub_type,
                "extracted_data": understanding_output.extracted_fields.model_dump(),
                "confidence_score": understanding_output.confidence_score,
                "validation_status": decision_output.validation_status,
                "risk_level": decision_output.risk_level,
                "routing_decision": decision_output.routing_decision,
                "assigned_department": decision_output.assigned_department,
                "priority": understanding_output.priority_level,
                "sla_deadline": sla_deadline
            }
            
            self.execution.save_document(doc_data)
            
            # Audit log
            self.execution.log_audit_trail(
                doc_id=doc_id,
                action="document_processed",
                details={
                    "agents_involved": ["understanding_agent", "validation_agent"],
                    "routing_decision": decision_output.routing_decision,
                    "reasoning": decision_output.decision_reasoning
                }
            )
            
            # Rejection Email Notification
            if decision_output.routing_decision == "REJECT":
                print(f"[{doc_id}] Document REJECTED. Sending notification...")
                db_manager = get_db_manager()
                session = db_manager.get_session()
                # Get the document to find uploaded_by
                doc = session.query(Document).filter(Document.id == doc_id).first()
                if doc:
                    user = session.query(User).filter(User.user_id == doc.uploaded_by).first()
                    if user and user.email:
                        notification_service.send_rejection_email(
                            to_email=user.email,
                            filename=filename,
                            reason=decision_output.decision_reasoning
                        )
                session.close()

            return {
                "success": True,
                "doc_id": doc_id,
                "understanding_agent": understanding_output.model_dump(),
                "decision_agent": decision_output.model_dump(),
                "sla_deadline": sla_deadline.isoformat()
            }
            
        except Exception as e:
            self.execution.save_failed_document(doc_id, filename, file_path, str(e))
            self.execution.log_audit_trail(
                doc_id=doc_id,
                action="processing_failed",
                details={"error": str(e)}
            )
            return {"error": str(e), "doc_id": doc_id}

# Global singleton
orchestrator = AgenticDocumentSystem()
