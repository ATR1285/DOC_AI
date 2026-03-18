# DocAI - Agentic Document Intelligence

DocAI is a modern, production-ready AI-powered document processing platform. It leverages PaddleOCR, Google Cloud Vision, and LLMs (via Groq) to automate the extraction and classification of documents like invoices, technical specs, and KYC documents.

## 🚀 Recent Stability Updates
The project has been fully stabilized with the following improvements:
- **Poppler-Free PDF Processing**: PDF ingestion now uses `pdfplumber` and `pypdfium2`, removing the dependency on external Poppler binaries for Windows.
- **Unified Data Schema**: All extraction fields (`doc_type`, `file_name`, `extracted_fields`) are unified across the backend and frontend for 100% data visibility.
- **Optimized Pipeline**: The document processing pipeline is optimized for speed, completing end-to-end extraction in ~6 seconds.
- **Health Monitoring**: Built-in `/api/health` monitoring for real-time status tracking.

## 🛠️ Tech Stack
- **Backend**: Python 3.12, FastAPI, SQLAlchemy (SQLite), PaddleOCR, Groq (Llama 3.3).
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
- **Admin**: `admin@agentic.ai` / `admin123`
- **Analyst**: `analyst@agentic.ai` / `analyst123`

## 📊 Access URLs
- **Frontend**: [http://localhost:5173](http://localhost:5173)
- **API Docs (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check**: [http://localhost:8000/api/health](http://localhost:8000/api/health)

## 📁 Project Structure
- `backend/`: FastAPI application, OCR agents, and pipeline logic.
- `frontend/`: React-based dashboard and document review UI.
- `uploads/`: Temporary storage for uploaded documents.
