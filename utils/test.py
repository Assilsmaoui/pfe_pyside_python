# =========================
# IMPORTS
# =========================
import os
import torch
import pytesseract
import cv2
import numpy as np
from PIL import Image
from transformers import T5Tokenizer, T5ForConditionalGeneration

# =========================
# GPU INFO
# =========================
print(torch.__version__)
print(torch.cuda.is_available())
print(torch.cuda.get_device_name(0))

# =========================
# DEVICE
# =========================
device = "cuda" if torch.cuda.is_available() else "cpu"

# =========================
# LOAD T5 (ONCE)
# =========================
model = T5ForConditionalGeneration.from_pretrained("t5-small").to(device)
tokenizer = T5Tokenizer.from_pretrained("t5-small")

# =========================
# IMAGE PATH
# =========================
PROJECT_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))

def resolve_image_path(path):
    path = os.path.normpath(path)

    if os.path.isabs(path):
        return path

    candidates = [
        os.path.normpath(os.path.join(PROJECT_ROOT, path)),
        os.path.normpath(os.path.join(os.path.dirname(__file__), path)),
    ]

    for c in candidates:
        if os.path.isfile(c):
            return c

    return path

image_path = resolve_image_path(
    r"screenshotsaa\activity_loggerpy  Controle Systéme Frontend  Visual Studio Code_20260311_124045.png"
)

print("📌 Image:", image_path)

# =========================
# PREPROCESS IMAGE
# =========================
def preprocess_image(path):
    if not os.path.isfile(path):
        raise FileNotFoundError(f"❌ Image introuvable: {path}")

    pil_img = Image.open(path).convert("RGB")
    img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    img = cv2.resize(img, None, fx=1.2, fy=1.2)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)[1]

    return gray

# =========================
# OCR
# =========================
def extract_text(path):
    img = preprocess_image(path)
    pil_img = Image.fromarray(img)

    text = pytesseract.image_to_string(pil_img)

    lines = text.split("\n")
    cleaned = [l.strip() for l in lines if len(l.strip()) > 2]

    return " ".join(cleaned)

# =========================
# CLEAN OCR (FULL FIX)
# =========================
def clean_ocr(text):
    if not text:
        return ""

    # 🔥 supprimer symboles dangereux
    remove_chars = ["#", "(", ")", "=", "{", "}", "[", "]"]

    for ch in remove_chars:
        text = text.replace(ch, " ")

    # normalisation espaces
    text = " ".join(text.split())

    # blacklist bruit système
    blacklist = [
        "venv", "__pycache__", ".dll", ".pyc",
        "gitignore", "screenshotsaa", "config", "models"
    ]

    words = text.split()
    filtered = []

    for w in words:
        if not any(b in w.lower() for b in blacklist):
            filtered.append(w)

    result = " ".join(filtered)

    # fallback sécurité
    if len(result.strip()) < 10:
        return text

    return result

# =========================
# T5 SUMMARY (CUDA + STABLE)
# =========================
def summarize(text):
    if not text or len(text.strip()) < 5:
        return "❌ Aucun texte détecté"

    input_text = (
        "Résume ce contenu en une seule phrase claire et professionnelle en français :\n"
        + text[:800]
    )

    inputs = tokenizer(
        input_text,
        return_tensors="pt",
        truncation=True,
        max_length=512
    ).to(device)

    output = model.generate(
        inputs["input_ids"],
        max_length=70,
        min_length=15,
        num_beams=6,
        length_penalty=1.8,
        do_sample=False
    )

    return tokenizer.decode(output[0], skip_special_tokens=True).strip()

# =========================
# PIPELINE
# =========================
text = extract_text(image_path)

clean_text = clean_ocr(text)

summary = summarize(clean_text)

# =========================
# OUTPUT
# =========================
print("\n================ OCR RAW TEXT ================\n")
print(text)

print("\n================ CLEAN TEXT ================\n")
print(clean_text)

print("\n================ SUMMARY ================\n")
print(summary)