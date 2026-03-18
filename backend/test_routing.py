import asyncio
import os
from dotenv import load_dotenv

os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
load_dotenv()

from pipeline.orchestrator import orchestrator
from database import get_db_manager, Document

async def test_mock_routing():
    print("\n[Test 2] Mock Routing: KYC -> Finance Department")
    kyc_text = "Name: John Doe, Aadhaar: 1234 5678 9012, DOB: 1990-01-01"
    
    # Run Understanding Agent
    u_output = await orchestrator.understanding_agent.run(
        filename="identity.jpg",
        ocr_text=kyc_text,
        ocr_confidence=0.95
    )
    print(f"Detected Type: {u_output.document_type}")
    
    # Run Validation Agent
    v_output = await orchestrator.validation_agent.run(
        doc_id="mock_kyc",
        understanding_output=u_output
    )
    print(f"Routed To: {v_output.assigned_department}")
    assert "Finance" in v_output.assigned_department

    print("\n[Test 3] Mock Routing: Legal Doc -> Legal Doc Department")
    legal_text = "Service Agreement between Party A and Party B. Terms and Conditions apply."
    
    u_output_legal = await orchestrator.understanding_agent.run(
        filename="contract.pdf",
        ocr_text=legal_text,
        ocr_confidence=0.9
    )
    print(f"Detected Type: {u_output_legal.document_type}")
    
    v_output_legal = await orchestrator.validation_agent.run(
        doc_id="mock_legal",
        understanding_output=u_output_legal
    )
    print(f"Routed To: {v_output_legal.assigned_department}")
    assert "Legal" in v_output_legal.assigned_department

if __name__ == "__main__":
    async def main():
        # await test_routing() # Skip slow OCR test for now
        await test_mock_routing()
    
    asyncio.run(main())
