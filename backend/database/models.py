"""
SQLAlchemy models for Agentic AI Document Intelligence System.
Supports both SQLite (dev) and PostgreSQL (production).
"""

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, 
    Text, BigInteger, ForeignKey, Index
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.dialects.postgresql import JSON as PostgresJSON
from sqlalchemy.types import TypeDecorator, VARCHAR
from datetime import datetime
import json

Base = declarative_base()


# Custom JSON type that works with both SQLite and PostgreSQL
class JSONEncodedDict(TypeDecorator):
    """
    JSON column that works on both SQLite and PostgreSQL.
    SQLite stores as TEXT, PostgreSQL uses native JSON.
    """
    impl = VARCHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(PostgresJSON())
        else:
            return dialect.type_descriptor(VARCHAR())

    def process_bind_param(self, value, dialect):
        if dialect.name == 'postgresql':
            return value
        if value is not None:
            return json.dumps(value)
        return value

    def process_result_value(self, value, dialect):
        if dialect.name == 'postgresql':
            return value
        if value is not None:
            return json.loads(value)
        return value


class Document(Base):
    """Main document table - stores all document metadata and AI outputs"""
    __tablename__ = 'documents'

    # Primary identification
    id = Column(String(36), primary_key=True)
    filename = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)
    file_hash = Column(String(64), nullable=False)
    file_size = Column(BigInteger)

    # User and department
    uploaded_by = Column(String(36), ForeignKey('users.user_id'), nullable=False)
    department = Column(String(100))

    # Timestamps
    upload_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime)

    # Processing status
    processing_status = Column(String(20), default='PENDING', nullable=False)
    # Values: PENDING, PROCESSING, COMPLETE, FAILED
    
    pipeline_stage = Column(String(30))
    # Values: ingest, classify, extract, validate, route, collaborate

    # Document classification (from Understanding Agent)
    document_type = Column(String(50))
    # Values: invoice, kyc, contract, receipt, other
    
    sub_type = Column(String(50))
    # Values: purchase_invoice, sales_invoice, aadhaar, pan, etc.

    priority = Column(String(20))
    # Values: critical, high, standard, low 

    # AI outputs (JSON fields)
    extracted_data = Column(JSONEncodedDict)
    # Structure: {field_name: value, ...}
    # Example: {"vendor_name": "ABC Corp", "total_amount": 5000, ...}

    confidence_score = Column(Float)
    # Range: 0.0 to 1.0

    # Validation results (from Validation Agent)
    validation_status = Column(String(20))
    # Values: PASS, PARTIAL, FAIL

    validation_results = Column(JSONEncodedDict)
    # Structure: {
    #   "format_checks": {...},
    #   "contextual_checks": {...},
    #   "failed_rules": [...]
    # }

    risk_level = Column(String(20))
    # Values: low, medium, high, critical

    # Routing decisions
    routing_decision = Column(String(50))
    # Values: AUTO_PROCESS, ANALYST_REVIEW, COMPLIANCE_REVIEW, REJECT

    assigned_department = Column(String(100))
    # Values: Accounts_Payable, Legal_Compliance, etc.

    sla_deadline = Column(DateTime)

    # Security and lifecycle
    encrypted = Column(Boolean, default=True, nullable=False)
    archived = Column(Boolean, default=False, nullable=False)
    deleted = Column(Boolean, default=False, nullable=False)

    # Error handling
    error_message = Column(Text)

    # Indexes for performance
    __table_args__ = (
        Index('idx_uploaded_by', 'uploaded_by'),
        Index('idx_department', 'department'),
        Index('idx_processing_status', 'processing_status'),
        Index('idx_upload_timestamp', 'upload_timestamp'),
        Index('idx_document_type', 'document_type'),
        Index('idx_deleted', 'deleted'),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "file_name": self.filename,        # Alias for frontend
            "storage_path": self.storage_path,
            "file_path": self.storage_path,    # Alias for frontend images
            "file_size": self.file_size,
            "uploaded_by": self.uploaded_by,
            "department": self.department,
            "upload_timestamp": self.upload_timestamp.isoformat() if self.upload_timestamp else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "processing_status": self.processing_status,
            "status": self.processing_status,         # Alias for frontend
            "pipeline_stage": self.pipeline_stage,
            "document_type": self.document_type,
            "doc_type": self.document_type,            # Alias for frontend
            "sub_type": self.sub_type,
            "extracted_data": self.extracted_data,
            "extracted_fields": self.extracted_data,   # Alias for frontend
            "confidence_score": self.confidence_score,
            "validation_status": self.validation_status,
            "validation_results": self.validation_results,
            "validation_result": self.validation_results, # Alias for frontend (singular)
            "risk_level": self.risk_level,
            "priority": self.priority,
            "routing_decision": self.routing_decision,
            "assigned_department": self.assigned_department,
            "assigned_to_role": self.assigned_department, # Alias for frontend
            "sla_deadline": self.sla_deadline.isoformat() if self.sla_deadline else None,
            "error_message": self.error_message
        }

    def __repr__(self):
        return f"<Document(id={self.id}, type={self.document_type}, status={self.processing_status})>"


class User(Base):
    """User accounts with role-based access control"""
    __tablename__ = 'users'

    user_id = Column(String(36), primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255))
    
    role = Column(String(20), nullable=False)
    # Values: admin, analyst, viewer
    
    departments = Column(JSONEncodedDict)
    # Array of department names user can access
    # Example: ["Accounts_Payable", "Legal_Compliance"]
    # Admin has ["all"]

    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_login = Column(DateTime)

    __table_args__ = (
        Index('idx_email', 'email'),
        Index('idx_role', 'role'),
        Index('idx_user_is_active', 'is_active'),
    )

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "departments": self.departments,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<User(email={self.email}, role={self.role})>"


class AuditLog(Base):
    """Complete audit trail for security and compliance"""
    __tablename__ = 'audit_logs'

    id = Column(String(36), primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    user_id = Column(String(36), ForeignKey('users.user_id'), nullable=False)
    action = Column(String(50), nullable=False)
    # Values: UPLOAD, VIEW, EDIT, DELETE, DOWNLOAD, LOGIN, LOGOUT, etc.
    
    document_id = Column(String(36), ForeignKey('documents.id'))
    # Nullable for non-document actions (login, etc.)
    
    ip_address = Column(String(45))
    # Support both IPv4 and IPv6
    
    user_agent = Column(Text)
    # Browser/client information
    
    success = Column(Boolean, default=True, nullable=False)
    error_message = Column(Text)
    
    details = Column(JSONEncodedDict)
    # Additional context specific to the action
    # Example: {"filename": "invoice.pdf", "file_size": 1024000}

    __table_args__ = (
        Index('idx_timestamp', 'timestamp'),
        Index('idx_user_id', 'user_id'),
        Index('idx_document_id', 'document_id'),
        Index('idx_action', 'action'),
        Index('idx_success', 'success'),
    )

    def __repr__(self):
        return f"<AuditLog(action={self.action}, user={self.user_id}, time={self.timestamp})>"


class Session(Base):
    """User session management"""
    __tablename__ = 'sessions'

    session_token = Column(String(64), primary_key=True)
    user_id = Column(String(36), ForeignKey('users.user_id'), nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    
    ip_address = Column(String(45))
    user_agent = Column(Text)
    
    is_active = Column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index('idx_user_id_session', 'user_id'),
        Index('idx_expires_at', 'expires_at'),
        Index('idx_session_is_active', 'is_active'),
    )

    def __repr__(self):
        return f"<Session(token={self.session_token[:8]}..., user={self.user_id})>"


class UserConsent(Base):
    """GDPR/DPDP compliance - track user consent"""
    __tablename__ = 'user_consents'

    user_id = Column(String(36), ForeignKey('users.user_id'), primary_key=True)
    
    consent_given = Column(Boolean, default=False, nullable=False)
    consent_timestamp = Column(DateTime)
    
    consent_withdrawn = Column(Boolean, default=False, nullable=False)
    withdrawal_timestamp = Column(DateTime)
    
    purpose = Column(String(255), nullable=False)
    # Example: "document_processing", "data_storage"
    
    ip_address = Column(String(45))
    consent_text = Column(Text)
    # Full text of consent shown to user

    def __repr__(self):
        return f"<UserConsent(user={self.user_id}, given={self.consent_given})>"
