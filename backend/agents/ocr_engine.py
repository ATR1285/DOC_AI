"""
PaddleOCR Engine with Google Vision Fallback (Poppler-free).
Handles image and PDF text extraction with structured output and quality-based fallback.
Uses pdfplumber and pypdfium2 for PDFs to avoid poppler dependency on Windows.
"""
import os
import re
import logging
import io
import numpy as np
from typing import Dict, List, Any, Optional
from PIL import Image

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    import pypdfium2
except ImportError:
    pypdfium2 = None

from config import settings

# Import PaddleOCR
try:
    from paddleocr import PaddleOCR
except ImportError:
    PaddleOCR = None

# Import Google Cloud Vision
try:
    from google.cloud import vision
except ImportError:
    vision = None

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("OCR-Engine")

def is_low_quality(text: str) -> bool:
    """
    Evaluates if the extracted text is of low quality.
    """
    if not text or not text.strip():
        return True
    
    text = text.strip()
    if len(text) < 50:
        return True
    
    words = text.split()
    if len(words) < 10:
        return True
    
    # Check for excessive noise (symbols)
    alnum_count = sum(1 for c in text if c.isalnum())
    if len(text) > 0:
        noise_ratio = (len(text) - alnum_count) / len(text)
        if noise_ratio > 0.4:  # More than 40% non-alphanumeric
            return True
            
    return False

class GoogleVisionEngine:
    """Singleton engine for Google Cloud Vision API."""
    _instance = None
    _client = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(GoogleVisionEngine, cls).__new__(cls)
            cls._instance._initialize_client()
        return cls._instance

    def _initialize_client(self):
        if vision is None:
            logger.error("google-cloud-vision not installed.")
            return
        
        try:
            self._client = vision.ImageAnnotatorClient()
            logger.info("Google Vision client initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize Google Vision: {str(e)}")

    def process_image(self, image_content: bytes) -> str:
        """Runs Google Cloud Vision OCR on raw image bytes."""
        if not self._client:
            return ""
        
        try:
            image = vision.Image(content=image_content)
            response = self._client.document_text_detection(image=image)
            
            if response.error.message:
                logger.error(f"Google Vision API Error: {response.error.message}")
                return ""
                
            return response.full_text_annotation.text
        except Exception as e:
            logger.error(f"Google Vision processing failed: {str(e)}")
            return ""

class OCREngine:
    _instance: Optional['OCREngine'] = None
    _ocr_model: Optional[Any] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(OCREngine, cls).__new__(cls)
            cls._instance._initialize_model()
        return cls._instance

    def _initialize_model(self):
        """Loads PaddleOCR model once (Singleton)."""
        if PaddleOCR is None:
            logger.error("PaddleOCR not installed.")
            return

        try:
            logger.info("Initializing PaddleOCR (Primary Engine)...")
            self._ocr_model = PaddleOCR(
                use_textline_orientation=True,
                lang='en',
                device='cpu',
                enable_mkldnn=False
            )
            logger.info("PaddleOCR model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load PaddleOCR model: {str(e)}")

    def clean_text(self, text: str) -> str:
        """Normalizes and cleans extracted text."""
        text = re.sub(r' +', ' ', text)
        text = re.sub(r'\n\s*\n', '\n', text)
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        return "\n".join(lines)

    def process_image(self, image_input: Any) -> Dict[str, Any]:
        """Runs OCR on a single image with optional fallback."""
        if self._ocr_model is None:
            return {"error": "OCR model not initialized", "text": "", "fallback_used": False}

        if isinstance(image_input, str):
            img_path = image_input
            with open(img_path, "rb") as f:
                img_bytes = f.read()
            img_np = np.array(Image.open(img_path).convert('RGB'))
        elif isinstance(image_input, Image.Image):
            img_np = np.array(image_input.convert('RGB'))
            buf = io.BytesIO()
            image_input.save(buf, format='PNG')
            img_bytes = buf.getvalue()
        else: # numpy array
            img_np = image_input
            buf = io.BytesIO()
            Image.fromarray(img_np).save(buf, format='PNG')
            img_bytes = buf.getvalue()

        try:
            # Predict returns a list of results (one per batch, here batch size is 1)
            results = self._ocr_model.ocr(img_np, cls=True)
            raw_text_parts = []
            confidence_scores = []
            
            if results and results[0]:
                for line in results[0]:
                    text = line[1][0]
                    score = line[1][1]
                    raw_text_parts.append(text)
                    confidence_scores.append(float(score))
            
            paddle_text = self.clean_text("\n".join(raw_text_parts))
        except Exception as e:
            logger.error(f"PaddleOCR failed: {e}")
            paddle_text = ""
            confidence_scores = []

        # QUALITY CHECK & FALLBACK
        fallback_used = False
        final_text = paddle_text
        source = "paddle"
        
        if is_low_quality(paddle_text):
            logger.info("Detection: Low quality PaddleOCR output. Triggering Fallback (Google Vision)...")
            g_engine = GoogleVisionEngine()
            google_text = g_engine.process_image(img_bytes)
            
            if google_text and len(google_text.strip()) > len(paddle_text.strip()):
                final_text = self.clean_text(google_text)
                source = "google"
                fallback_used = True
                logger.info("Fallback Success: Google Vision provided better text.")

        avg_conf = 0.0
        if confidence_scores:
            avg_conf = float(round(float(np.mean(confidence_scores)), 3))

        return {
            "text": final_text[:3000],
            "source": source,
            "length": len(final_text),
            "fallback_used": fallback_used,
            "average_confidence": avg_conf
        }

    def extract_text(self, file_path: str) -> Dict[str, Any]:
        """Main entry point for PDF/Image OCR with Fallback."""
        if not os.path.exists(file_path):
            return {"error": f"File not found: {file_path}", "text": "", "fallback_used": False}

        ext = os.path.splitext(file_path)[1].lower()
        try:
            if ext == '.pdf':
                full_text = ""
                n_pages = 0

                # 1. Try pdfplumber first
                if pdfplumber:
                    try:
                        with pdfplumber.open(file_path) as pdf:
                            n_pages = len(pdf.pages)
                            plumber_text = ""
                            for page in pdf.pages:
                                page_text = page.extract_text()
                                if page_text:
                                    plumber_text += page_text + "\n"
                            
                            if not is_low_quality(plumber_text):
                                logger.info("pdfplumber extracted high-quality text.")
                                return {
                                    "text": self.clean_text(plumber_text)[:3000].strip(),
                                    "source": "pdfplumber",
                                    "length": len(plumber_text),
                                    "fallback_used": False,
                                    "pages": n_pages
                                }
                            full_text = plumber_text
                    except Exception as e:
                        logger.warning(f"pdfplumber extraction failed: {e}")

                # 2. Fallback to pypdfium2 rendering
                if pypdfium2:
                    try:
                        pdf = pypdfium2.PdfDocument(file_path)
                        n_pages = len(pdf)
                        texts, sources, fallbacks = [], [], []
                        
                        for i in range(n_pages):
                            page = pdf[i]
                            bitmap = page.render(scale=2)
                            pil_image = bitmap.to_pil()
                            res = self.process_image(pil_image)
                            texts.append(res.get("text", ""))
                            sources.append(res.get("source", "unknown"))
                            fallbacks.append(res.get("fallback_used", False))
                        
                        full_text = "\n".join(texts)
                        unique_sources = list(set(sources))
                        final_source = "mixed" if len(unique_sources) > 1 else (unique_sources[0] if unique_sources else "paddle")

                        return {
                            "text": self.clean_text(full_text)[:3000].strip(),
                            "source": final_source,
                            "length": len(full_text),
                            "fallback_used": any(fallbacks),
                            "pages": n_pages
                        }
                    except Exception as e:
                        logger.error(f"pypdfium2 failed: {e}")
                
                return {"error": "All PDF extraction paths failed", "text": "", "fallback_used": False}
            else:
                return self.process_image(file_path)
        except Exception as e:
            logger.error(f"Extraction error: {e}")
            return {"error": str(e), "text": "", "fallback_used": False}

_engine = None
def extract_text(file_path: str) -> dict:
    global _engine
    if _engine is None:
        _engine = OCREngine()
    return _engine.extract_text(file_path)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(extract_text(sys.argv[1]))
