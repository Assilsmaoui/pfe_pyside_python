import os
import re
import pytesseract
import cv2
import numpy as np
from PIL import Image


# =========================
# RESOLVE IMAGE PATH
# =========================
def resolve_image_path(path):
    path = os.path.normpath(path)

    if os.path.isfile(path):
        return path

    candidates = [
        path,
        os.path.join(os.getcwd(), path),
        os.path.join(os.path.dirname(__file__), "..", path),
        os.path.join(os.path.dirname(__file__), path),
    ]

    for c in candidates:
        if os.path.isfile(c):
            return os.path.abspath(c)

    return None


# =========================
# PREPROCESS IMAGE
# =========================
def preprocess_image(image_path):
    if not image_path or not os.path.isfile(image_path):
        print("❌ IMAGE NOT FOUND:", image_path)
        return None

    img = Image.open(image_path).convert("RGB")
    img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

    img = cv2.resize(img, None, fx=1.3, fy=1.3)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    gray = cv2.threshold(gray, 140, 255, cv2.THRESH_BINARY)[1]

    return gray


# =========================
# OCR
# =========================
def extract_text(image_path):
    img = preprocess_image(image_path)

    if img is None:
        return ""

    config = "--psm 6"
    text = pytesseract.image_to_string(img, config=config)

    lines = text.split("\n")
    lines = [l.strip() for l in lines if len(l.strip()) > 1]

    return " ".join(lines)


# =========================
# CLEAN OCR (2 LIGNES MAX)
# =========================
def clean_ocr(text):
    if not text:
        return ""

    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    noise = {
        "app","argv","self","import","class","def","py","dll","venv",
        "file","edit","view","run","terminal","debug","search",
        "open","editor","console","window","qt","qpa","utf",
        "ps","powershell","true","false","none","set","get"
    }

    words = []
    for w in text.split():
        if len(w) > 2 and w not in noise and not w.isdigit():
            words.append(w)

    text = " ".join(words)

    sentences = re.split(r"[.!?]", text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

    if not sentences:
        return text[:200]

    return " | ".join(sentences[:2])


# =========================
# PIPELINE
# =========================
def process_image(image_path):
    image_path = resolve_image_path(image_path)

    raw = extract_text(image_path)
    clean = clean_ocr(raw)

    # print("\n================ OCR RAW ================\n")
    # print(raw)

    # print("\n================ OCR CLEAN (SMART) ================\n")
    # print(clean)

    return {
        "raw": raw,
        "clean": clean
    }


# =========================
# TEST MANUEL
# =========================
if __name__ == "__main__":
    import sys
    import json

    image_path = sys.argv[1] if len(sys.argv) > 1 else None

    result = process_image(image_path)

    # 🔥 IMPORTANT: JSON PRINT
    print(json.dumps(result, ensure_ascii=False))