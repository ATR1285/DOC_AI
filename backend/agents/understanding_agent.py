import json
from langchain_groq import ChatGroq
from langchain.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from config import settings
from models.schemas import UnderstandingAgentOutput

class UnderstandingAgent:
    def __init__(self):
        self.llm = ChatGroq(
            api_key=settings.groq_api_key,
            model="llama-3.3-70b-versatile",
            temperature=0,
            max_tokens=1000,
            timeout=30,  # 30 second timeout
            max_retries=2
        )
        self.parser = PydanticOutputParser(pydantic_object=UnderstandingAgentOutput)
        
        self.prompt_template = PromptTemplate(
            template="""You are an expert document understanding agent with deep knowledge of business, legal, HR, and compliance documents.

CONTEXT:
Filename: {filename}
OCR Quality: {ocr_confidence:.2f}
Extracted Text (truncated):
---
{ocr_text}
---

YOUR TASK:
Analyze this document and extract structured intelligence.

DOCUMENT TYPES (pick the most specific match):
- kyc_aadhaar         : Aadhaar Card, Biometric Update, UID Issues
- kyc_pan             : PAN Card, Company Registration
- kyc_other           : Passport, Voter ID, Driving License
- payroll             : Salary Slip, Pay Slip, Bank Transfer (SIP)
- pf_pension          : Provident Fund (PF), Gratuity, Pension
- esi_medical         : Employee State Insurance (ESI), Medical Claim
- employment          : Offer Letter, Appointment Order, Joining Documents
- income_tax          : Income Tax, TDS, Form-16
- gst_invoice         : Tax Invoice, GST Invoice, e-Invoice
- commercial_invoice  : Commercial Invoice (Sales or Export)
- factory_license     : Factory License, Registration, Renewal
- pollution_clearance : Pollution Clearance, Consent to Operate
- boiler_license      : Boiler License, Pressure Vessel Approval
- electricity         : Electricity Connection Application, Power Supply
- gst_returns         : Monthly GST Returns, Factory Returns
- accident_report     : Factory Accident Report, Safety Report
- land_approval       : Land, Patta, Factory Site Approval
- fire_noc            : Fire Safety NOC
- export_import       : Export Documents, Import Documents
- grievance           : Grievance, Complaint about Employment or Factory
- invoice             : General Invoice (when type unclear)
- contract            : Contracts, Agreements
- receipt             : Receipts, Bills
- utility             : Utility bills, general utility
- other               : Anything that doesn't fit above

RULES:
- Use the filename AND text content together to classify.
- KYC: Extract exact ID strings (Aadhaar 12-digit, PAN 10-char).
- Invoices: Detect Purchase vs Sales/Export.
- Confidence: 0.9-1.0 (clear), 0.7-0.89 (mostly found), <0.7 (partial/poor).
- Dates: Standardize to YYYY-MM-DD. IDs: remove spaces. Missing fields: return null.

{format_instructions}""",
            input_variables=["filename", "ocr_confidence", "ocr_text"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )

    async def run(self, filename: str, ocr_text: str, ocr_confidence: float) -> UnderstandingAgentOutput:
        prompt_val = self.prompt_template.invoke({
            "filename": filename,
            "ocr_confidence": ocr_confidence,
            "ocr_text": (ocr_text or "")[:3500]
        })
        
        response = await self.llm.ainvoke(prompt_val)
        
        # Pydantic parsing
        try:
            return self.parser.parse(response.content)
        except Exception as e:
            # Fallback simple parsing if strict parser fails on LLM formatting
            err_msg = f"Failed to parse UnderstandingAgentOutput: {str(e)}"
            print(f"[UnderstandingAgent] Parse Error: {err_msg}")
            raise Exception(err_msg)
