import os
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
from agents.ocr_engine import extract_text

def test_ocr():
    # Test with a regular image from uploads
    test_image = "d:/project one/agentic-doc-intelligence/backend/uploads/7fad19dd-35cb-4e30-84d3-102543549332.png"
    if os.path.exists(test_image):
        print(f"Testing OCR on: {test_image}")
        result = extract_text(test_image)
        text_content = result.get('text') or ""
        print(f"Source: {result.get('source')}")
        print(f"Fallback Used: {result.get('fallback_used')}")
        print(f"Text Preview: {text_content[:100]}...")
    else:
        print(f"Test image not found at {test_image}")

    # Test with invoice
    test_invoice = "d:/project one/invoice_demo.png"
    if os.path.exists(test_invoice):
        print(f"\nTesting OCR on: {test_invoice}")
        result = extract_text(test_invoice)
        text_content = result.get('text') or ""
        print(f"Source: {result.get('source')}")
        print(f"Fallback Used: {result.get('fallback_used')}")
        print(f"Text Preview: {text_content[:100]}...")

from agents.ocr_engine import is_low_quality

def test_quality_logic():
    print("\n--- Testing Quality Logic ---")
    samples = [
        "",                             # Empty
        "Short text",                    # Too short
        "!!! @@@ ### $$$ %%% ^^^ &*",    # All symbols
        "This is a perfectly fine invoice text with enough words and characters to pass the check."
    ]
    for s in samples:
        safe_s = str(s)
        # Use simple indexing to avoid pedantic slice errors in some linters
        preview = safe_s[:20] if len(safe_s) > 20 else safe_s
        print(f"Text: '{preview}...' -> Low Quality: {is_low_quality(s)}")

if __name__ == "__main__":
    test_quality_logic()
    test_ocr()
