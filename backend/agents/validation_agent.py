import json
from langchain_groq import ChatGroq
from langchain.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from config import settings
from models.schemas import ValidationDecisionOutput, UnderstandingAgentOutput

class ValidationAgent:
    def __init__(self):
        self.llm = ChatGroq(
            api_key=settings.groq_api_key,
            model="llama-3.3-70b-versatile",
            temperature=0.1,
            max_tokens=800,
            timeout=30,
            max_retries=2
        )
        self.parser = PydanticOutputParser(pydantic_object=ValidationDecisionOutput)
        
        self.prompt_template = PromptTemplate(
            template="""You are a validation and decision-making agent with expertise in document verification and risk assessment.

UNDERSTANDING AGENT'S ANALYSIS:
{understanding_output}

YOUR RESPONSIBILITIES:
1. Validate the extracted data using BOTH rules AND contextual reasoning
2. Assess risk level
3. Decide on appropriate routing
4. Provide clear justification for decisions

VALIDATION LOGIC:
### For Aadhaar Cards:
- Must be exactly 12 digits. No sequential patterns (123456789012).
- Does the name match typical naming conventions?
- Is DOB reasonable (age 18-100)?

### For PAN Cards:
- Exactly 10 characters: [A-Z]{{5}}[0-9]{{4}}[A-Z]{{1}}
- 4th character must be 'P' (for individual taxpayers)

### For Invoices:
- total_amount > 0
- tax_amount < total_amount (if present)
- Is the amount reasonable for this vendor/industry?
- Are line items consistent with total?

### Dates:
- Validate calendar correctness (no Feb 30)

RISK ASSESSMENT:
- LOW: All validations pass, confidence > 0.85
- MEDIUM: Minor issues or confidence 0.60-0.85
- HIGH: Critical fields missing or confidence < 0.60
- CRITICAL: Fraud indicators or validation failures

ROUTING DECISION MATRIX:
- AUTO_PROCESS: PASS status, conf >= 0.75, LOW risk
- ANALYST_REVIEW: PARTIAL status, conf 0.50-0.74, MEDIUM risk
- COMPLIANCE_REVIEW: KYC docs with validation failures, HIGH risk
- REJECT: FAIL status, conf < 0.50, fraud indicators

DEPARTMENT ASSIGNMENT — use document_type from Understanding Agent to pick the right department:

| document_type        | Assigned Department              |
|----------------------|----------------------------------|
| kyc_aadhaar          | Legal Department                 |
| kyc_pan              | Legal Department                 |
| kyc_other            | Legal Department                 |
| payroll              | Finance Department               |
| pf_pension           | Finance Department               |
| esi_medical          | Finance Department               |
| employment           | HR Department                    |
| income_tax           | Finance Department               |
| gst_invoice          | Finance / Accounts Department    |
| commercial_invoice   | Finance / Sales Department       |
| factory_license      | Legal / Compliance Department    |
| pollution_clearance  | Legal / Compliance Department    |
| boiler_license       | Legal / Safety Department        |
| electricity          | Finance / Operations Department  |
| gst_returns          | Finance / Accounts Department    |
| accident_report      | Legal / HR Department            |
| land_approval        | Legal Department                 |
| fire_noc             | Legal / Safety Department        |
| export_import        | Finance Department               |
| grievance            | HR / Legal Department            |
| invoice              | Finance / Accounts Department    |
| contract             | Legal Department                 |
| receipt              | Finance Department               |
| utility              | Finance / Operations Department  |
| other                | Legal Department                 |

ROUTING DECISION MATRIX:
- AUTO_PROCESS     : PASS status, confidence >= 0.75, LOW risk
- ANALYST_REVIEW   : PARTIAL status, confidence 0.50-0.74, MEDIUM risk
- COMPLIANCE_REVIEW: Compliance/legal/safety docs with validation issues, HIGH risk
- SENIOR_REVIEW    : HIGH or CRITICAL risk on any financial or KYC document
- REJECT           : FAIL status, confidence < 0.50, fraud indicators

CRITICAL RULES:
- Always provide decision_reasoning. Add correction_suggestions if OCR errors exist.
- Return 1-168 for sla_hours. Priority overrides: urgent (4), standard (72), low (168).
- Match assigned_department EXACTLY from the table above using the document_type field.

{format_instructions}""",

            input_variables=["understanding_output"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )

    async def run(self, doc_id: str, understanding_output: UnderstandingAgentOutput) -> ValidationDecisionOutput:
        prompt_val = self.prompt_template.invoke({
            "understanding_output": understanding_output.model_dump_json(indent=2)
        })
        
        response = await self.llm.ainvoke(prompt_val)
        
        try:
            return self.parser.parse(response.content)
        except Exception as e:
            err_msg = f"Failed to parse ValidationDecisionOutput: {str(e)}"
            print(f"[ValidationAgent] Parse Error for doc {doc_id}: {err_msg}")
            raise Exception(err_msg)
