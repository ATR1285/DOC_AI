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
            template="""You are an expert document understanding agent with deep knowledge of business documents.

CONTEXT:
Filename: {filename}
OCR Quality: {ocr_confidence:.2f}
Extracted Text (truncated string):
---
{ocr_text}
---

YOUR TASK:
Analyze this document and extract structured intelligence.

DOCUMENT TYPES: kyc, invoice, contract, receipt, utility, other.
RULES:
- Invoices: Detect Purchase vs Sales.
- KYC: Extract exact ID strings (Aadhaar, PAN). 
- Confidence: 0.9-1.0 (clear), 0.7-0.89 (mostly found), < 0.7 (partial/poor).
- Formatting: Standardize dates to YYYY-MM-DD, remove spaces from IDs, return null for missing fields.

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
