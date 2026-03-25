# DOC AIS - Agentic Document Intelligence System

[![Repository](https://img.shields.io/badge/GitHub-ATR1285%2FDOC__AI-blue?logo=github)](https://github.com/ATR1285/DOC_AI)

DOC AIS is a modern, production-ready AI-powered document processing platform. It leverages PaddleOCR, and LLMs (via Groq) to automate the extraction, classification, and routing of business documents.

## 🛡️ Enterprise Security Updates (New)
The system now includes 5 key security layers:
- **Security HTTP Headers**: Protection against Clickjacking, MIME-sniffing, and XSS.
- **Login Rate Limiting**: Brute-force protection with 15-minute lockout after 5 failed attempts.
- **Upload Hardening**: Real-time MIME magic-byte validation and 50MB file size limits.
- **SHA-256 Hashing**: Automatic cryptographic hashing for every document for duplicate prevention.
- **Audit Logging**: Comprehensive logging of all authentication successes and failures.

## 🚀 Recent Capabilities
- **Expanded Routing Engine**: Automated routing for 25+ document types (Aadhaar, PAN, GST Invoices, Payroll, Compliance, etc.) to specific departments (Legal, Finance, HR, Compliance).
- **Poppler-Free PDF Processing**: Fully cross-platform PDF ingestion without external dependencies.
- **Unified Data Schema**: 100% data visibility across the front-to-back AI pipeline.
- **High Performance**: End-to-end extraction and classification in ~6 seconds.

## 🛠️ Tech Stack
- **Backend**: Python 3.13, FastAPI, SQLAlchemy (SQLite), PaddleOCR, Groq (Llama 3.3).
- **Frontend**: React, Vite, Tailwind CSS, Lucide Icons.

## 🏁 Getting Started

### 1. Prerequisites
- Python 3.12+
- Node.js & npm
- [Groq API Key](https://console.groq.com/) (Required for AI processing)
- [Google Cloud Vision Credentials](https://cloud.google.com/vision) (Optional, used as high-quality fallback)

### 2. Configuration
Create a `.env` file in the root directory:
```env
GROQ_API_KEY=your_key_here
SECRET_KEY=your_secret_key
DATABASE_URL=sqlite:///./backend/docai_local.db
# Optional
GOOGLE_APPLICATION_CREDENTIALS=path/to/creds.json
```

### 3. Installation & Startup

#### Using the provided batch scripts (Windows):
- Run `START.bat` to initialize the database and start both servers.
- Run `STOP.bat` to safely terminate all processes.

#### Manual Startup:
**Backend:**
```bash
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python run_local.py
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## 🔑 Default Credentials
- **Admin**: `admin123@gmail.com` / `123456`
- **Analyst**: `analyst@agentic.ai` / `analyst123`

## 📊 Access URLs
- **Frontend**: [http://localhost:5173](http://localhost:5173)
- **API Docs (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check**: [http://localhost:8000/api/health](http://localhost:8000/api/health)

## 📁 Project Structure
- `backend/`: FastAPI application, OCR agents, and pipeline logic.
- `frontend/`: React-based dashboard and document review UI.
- `uploads/`: Temporary storage for uploaded documents.
