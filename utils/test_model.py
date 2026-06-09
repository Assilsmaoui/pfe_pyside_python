# ==========================================
# IMPORTS
# ==========================================
from PIL import Image
import pytesseract
import re
import torch
import os
from transformers import T5ForConditionalGeneration, T5Tokenizer

# ==========================================
# DEVICE
# ==========================================
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

print("Device :", device)

if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))


# ==========================================
# MODEL PATH
# ==========================================
model_path = r"E:\t5_large_ocr_summary"

_tokenizer = None
_model = None
_model_ready = False
_lock = torch.multiprocessing.Lock() if hasattr(torch.multiprocessing, "Lock") else None


# ==========================================
# LOAD MODEL (SAFE SINGLETON)
# ==========================================
def _load_model():
    global _tokenizer, _model, _model_ready

    if _model_ready:
        return _tokenizer, _model

    with _lock if _lock else dummy_context():

        if _model_ready:
            return _tokenizer, _model

        print("⏳ Loading model...")

        tokenizer = T5Tokenizer.from_pretrained(model_path)

        model = T5ForConditionalGeneration.from_pretrained(model_path)

        model = model.to(device)
        model.eval()

        _tokenizer = tokenizer
        _model = model
        _model_ready = True

        print("✅ Model loaded successfully")

        return _tokenizer, _model


# dummy context si pas lock
class dummy_context:
    def __enter__(self): return None
    def __exit__(self, a, b, c): pass


# ==========================================
# OCR
# ==========================================
def extract_text(image_path):
    image = Image.open(image_path)
    config = r'--oem 3 --psm 6'
    return pytesseract.image_to_string(image, config=config)


# ==========================================
# NOISE REMOVAL
# ==========================================
def remove_noise(text):

    noise_words = [
        "file", "edit", "view", "run", "terminal",
        "help", "search", "explorer", "debug",
        "output", "ports", "vs code", "venv",
        "pyvenv", "cfg", "dll", "swagger",
        "localhost", "curl",
        "setprocessdpiawareness",
        "qpa.window",
        "menu", "toolbar"
    ]

    lines = text.split("\n")
    cleaned = []

    for l in lines:
        l_low = l.lower()

        if sum(word in l_low for word in noise_words) >= 2:
            continue

        if len(l.strip()) < 8:
            continue

        cleaned.append(l)

    return " ".join(cleaned)


# ==========================================
# STRUCTURE EXTRACTION
# ==========================================
def extract_structure(text):

    functions = re.findall(r"def\s+[a-zA-Z_]+\s*\([^)]*\)", text)
    classes = re.findall(r"class\s+[a-zA-Z_]+", text)
    calls = re.findall(r"[a-zA-Z_]+\.[a-zA-Z_]+\(", text)

    keywords = [
        "user", "task", "auth", "login", "logout",
        "view", "service", "callback",
        "window", "logger", "notification", "layout"
    ]

    lines = text.split("\n")

    important_lines = [
        l for l in lines if any(k in l.lower() for k in keywords)
    ]

    return " ".join(functions + classes + calls + important_lines)


# ==========================================
# PREPROCESS
# ==========================================
def preprocess(text):
    text = remove_noise(text)
    text = extract_structure(text)
    return text


# ==========================================
# SUMMARIZE (IF / ELSE ONLY)
# ==========================================
def summarize(text, raw_text=""):

    tokenizer, model = _load_model()

    # ================= SIMPLE CONTEXT DETECTION =================
    is_code = any(k in raw_text.lower() for k in [
        "visual studio", "vscode", "py", ".py", "def ", "class ",
        "import", "git", "terminal", "code", "function"
    ])

    # ================= EXTRA INFO (KEEPED BUT EMPTY) =================
    extra_info = ""

    # ================= PROMPT LOGIC =================
    if is_code:
        prompt = "technical system summary : " + extra_info + " " + text
    else:
        prompt = "activity summary (clean user action, no speculation) : " + text

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=512
    )

    inputs = {k: v.to(device) for k, v in inputs.items()}

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=140,
            min_length=30,
            num_beams=4,
            repetition_penalty=1.2,
            no_repeat_ngram_size=3
        )

    return tokenizer.decode(outputs[0], skip_special_tokens=True)


# ==========================================
# PIPELINE
# ==========================================
def run_pipeline(image_path):

    print("\n===== OCR RAW =====\n")
    ocr_text = extract_text(image_path)
    print(ocr_text)

    print("\n===== CLEAN + STRUCTURE =====\n")
    processed = preprocess(ocr_text)
    print(processed)

    print("\n===== SUMMARY =====\n")
    summary = summarize(processed, raw_text=ocr_text)
    print(summary)

    return ocr_text, processed, summary


# ==========================================
# TEST MAIN
# ==========================================
if __name__ == "__main__":

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

    image_path = os.path.join(
        BASE_DIR,
        "..",
        "screenshotsaa",
        "Problème affichage tâches et 1 page supplémentaire  Profil1  Microsoft Edge_20260422_170458.png"
    )

    image_path = os.path.normpath(image_path)

    print("📌 Image path:", image_path)

    run_pipeline(image_path)