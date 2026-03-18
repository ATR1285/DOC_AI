from agents.ocr_engine import OCREngine

class IngestionPipeline:
    """Deterministic preprocessing - NOT an agent"""
    
    def __init__(self):
        self.max_file_size = 10 * 1024 * 1024  # 10MB
        self.allowed_types = ['pdf', 'jpg', 'jpeg', 'png']
        self.ocr_engine = OCREngine()

    
    def validate_file(self, file_path: str, file_size: int) -> dict:
        """Basic file validation"""
        if file_size > self.max_file_size:
            return {"valid": False, "error": "File too large"}
        
        ext = file_path.split('.')[-1].lower()
        if ext not in self.allowed_types:
            return {"valid": False, "error": f"Unsupported file type: {ext}"}
        
        return {"valid": True}
    
    def extract_text(self, file_path: str, file_type: str) -> dict:
        """OCR extraction using PaddleOCR engine with fallback"""
        try:
            result = self.ocr_engine.extract_text(file_path)
            
            if "error" in result:
                return {
                    "success": False,
                    "error": result["error"]
                }
            
            return {
                "success": True,
                "text": result.get("text", ""),
                "char_count": result.get("length", 0),
                "ocr_confidence": result.get("average_confidence", 0.0),
                "source": result.get("source", "paddle"),
                "fallback_used": result.get("fallback_used", False),
                "pages": result.get("pages", 1)
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

