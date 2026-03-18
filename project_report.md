# Agentic Document Intelligence System
**Project Report**
**Date**: March 2026

## 1. Executive Summary
The Agentic Document Intelligence System is a full-stack, AI-powered platform designed to automate the ingestion, classification, extraction, validation, and routing of unstructured documents. Using a multi-agent backend architecture powered by Large Language Models (LLMs) and Optical Character Recognition (OCR), the system processes incoming files with zero human intervention for standard cases, routing exceptions to specific departments based on semantic understanding.

## 2. System Architecture
The application is built on a modern, decoupled client-server architecture:

### Frontend (User Interface)
- **Framework**: React 18 with TypeScript and Vite.
- **Styling**: Tailwind CSS with custom glassmorphism components.
- **Routing**: React Router for single-page application navigation.
- **State Management**: Zustand for global state.
- **Key Views**:
  - **Dashboard**: High-level metrics, active system status, and a real-time table of recent documents displaying sub-type and assigned departments.
  - **Document Detail**: Split-view interface displaying the physical document image alongside real-time pipeline status, extracted structured fields, pass/fail validation rules, and the final routing decision.

### Backend (Multi-Agent Pipeline)
- **API Framework**: FastAPI (Python 3.10+).
- **AI Core**: LangChain for LLM orchestration and prompt management.
- **Database**: SQLite with SQLAlchemy ORM for metadata storage.
- **OCR Engine**: Tesseract (`pytesseract`), `pdfplumber`, and `pdf2image` for robust text extraction across image and PDF formats.

## 3. The 7-Agent AI Pipeline
The core value of the system lies in its sequential, multi-agent state machine. When a document is uploaded, it passes through 7 distinct deterministic and AI agents:

1. **Gatekeeper Agent**: Performs basic validation on the file type, size, and virus scan status.
2. **Ingestion Agent**: Extracts raw text using format-specific OCR (Tesseract for images, pdf2image for scanned PDFs). Normalizes text and detects the language.
3. **Classifier Agent**: Categorizes the document (e.g., KYC, Invoice, Contract, Receipt) using a fast keyword pre-classifier and an LLM few-shot fallback. Assigns a priority level (Critical, High, Standard, Low).
4. **Data Extractor Agent**: Uses complex regex patterns combined with LLM slot-filling to extract structured fields specific to the document schema (e.g., Aadhaar number, Vendor Name, Total Amount). Features smart detection of Invoice sub-types (Purchase vs. Sales).
5. **Validator Agent**: Runs rigid business rules against the extracted fields. Checks date validities, currency ranges, and mandatory field presence. Returns `PASS`, `FAIL`, or `PARTIAL`.
6. **Router Agent**: Evaluates the document classification, validation status, and confidence score to make a final routing decision (e.g., `AUTO_PROCESS`, `ANALYST_REVIEW`, `LEGAL_COMPLIANCE`).
7. **Collaboration Agent**: Assigns the document to one of **12 specific department sectors** (e.g., Accounts Payable, Legal & Compliance). Calculates Service Level Agreement (SLA) deadlines based on priority and logs the final audit trail.

## 4. Key Features & Deliverables

### A. Intelligent Sub-Routing
The system does not just route by broad document types. It inspects the actual context:
- **KYC Documents** (Aadhaar, PAN) are automatically detected and hard-routed to the **Legal & Compliance** department.
- **Invoices** are further sub-classified by reading keywords (e.g., "Purchase Order" vs "Bill To") to route Purchase Invoices to **Accounts Payable** and Sales Invoices to **Accounts Receivable**.

### B. High-Accuracy Extraction
- Hybrid extraction merges fast, high-confidence Regex (for precise financial values and dates) with LLM semantic understanding.
- Extracted dates are automatically labeled by context (e.g., distinguishing an Aadhaar card's "Date of Birth" from its "Issue Date").
- Fields falling below a 60% confidence threshold trigger a `needs_review` flag for human analysts.

### C. Real-Time Tracking UI
- The Dashboard provides total visibility into the pipeline.
- The Document Detail view displays the raw PDF/image side-by-side with the AI's thought process, including which validation rules failed and where the document is physically stored within the department folders.

## 5. Technology Stack Summary
| Layer | Technologies Used |
|---|---|
| **Frontend UI** | React, TypeScript, Tailwind CSS, Lucide Icons, Vite |
| **Backend API** | Python, FastAPI, Pydantic, Uvicorn, SQLAlchemy |
| **AI / NLP** | LangChain, Llama3-70b (via LLM API integration) |
| **OCR Stack** | Pytesseract (Tesseract OCR), PDFPlumber, Python-Docx |
| **Data Storage** | SQLite (Metatdata), Local File System (Blobs) |
