from paddleocr import PaddleOCR
import numpy as np
from PIL import Image
import sys
import os
import json

uploads_dir = "uploads"
files = [f for f in os.listdir(uploads_dir) if f.endswith('.png')]
if not files:
    print("No PNG files found in uploads/")
    sys.exit(1)

img_path = os.path.join(uploads_dir, files[0])
print(f"Picked file: {img_path}")

ocr = PaddleOCR(use_textline_orientation=True, lang='en', device='cpu', enable_mkldnn=False)
img = np.array(Image.open(img_path))
results = ocr.predict(img)

if len(results) > 0:
    res = results[0]
    print("--- JSON OUTPUT ---")
    print(json.dumps(res.json, indent=2))
    print("\n--- STR OUTPUT ---")
    print(res.str)
