from pydantic import BaseModel, Field
from typing import Dict, List, Literal, Optional, Any

class ExtractedFields(BaseModel):
    # Common fields
    vendor_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    total_amount: Optional[float] = None
    tax_amount: Optional[float] = None
    currency: Optional[str] = None
    line_items: Optional[List[str]] = None
    
    # KYC fields
    aadhaar_number: Optional[str] = None
    pan_number: Optional[str] = None
    full_name: Optional[str] = None
    dob: Optional[str] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    father_name: Optional[str] = None
    
    class Config:
        extra = "allow"

class UnderstandingAgentOutput(BaseModel):
    document_type: Literal["kyc", "invoice", "contract", "receipt", "utility", "other"]
    sub_type: str = Field(description="Specific document subtype")
    priority_level: Literal["critical", "high", "standard", "low"]
    extracted_fields: ExtractedFields
    confidence_score: float = Field(ge=0.0, le=1.0)
    uncertainty_areas: List[str] = Field(default_factory=list)
    extraction_notes: str

class ValidationCheck(BaseModel):
    passed: bool
    message: str

class ValidationResults(BaseModel):
    format_checks: Dict[str, ValidationCheck]
    contextual_checks: Dict[str, ValidationCheck]

class ValidationDecisionOutput(BaseModel):
    validation_status: Literal["PASS", "PARTIAL", "FAIL"]
    validation_results: Optional[ValidationResults] = None
    risk_level: Literal["low", "medium", "high", "critical"]
    risk_factors: List[str] = Field(default_factory=list)
    correction_suggestions: List[str] = Field(default_factory=list)
    routing_decision: Literal["AUTO_PROCESS", "ANALYST_REVIEW", "COMPLIANCE_REVIEW", "REJECT"]
    assigned_department: str
    decision_reasoning: str
    requires_human_review: bool = False
    priority_override: Optional[Literal["urgent", "standard", "low"]] = None
    sla_hours: int = Field(default=24, ge=1, le=168)
