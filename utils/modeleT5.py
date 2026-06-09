# =========================
# MODELE T5 SINGLETON SERVICE
# =========================

import torch
from transformers import T5Tokenizer, T5ForConditionalGeneration

# =========================
# DEVICE
# =========================
#device = "cuda" if torch.cuda.is_available() else "cpu"
import torch

print("🚀 CUDA disponible :", torch.cuda.is_available())
if torch.cuda.is_available():
    print("🔥 GPU :", torch.cuda.get_device_name(0))
else:
    print("💻 Mode CPU activé")

# =========================
# LOAD ONCE (SINGLETON)
# =========================
tokenizer = T5Tokenizer.from_pretrained("t5-small")

model = T5ForConditionalGeneration.from_pretrained("t5-small").to(device)
model.eval()  # inference mode (IMPORTANT)

# =========================
# SUMMARY FUNCTION (OCR ONLY)
# =========================
def generate_summary(ocr_text: str, app: str = "") -> str:
    """
    Résumé en 1 phrase claire basé uniquement sur OCR
    """

    if not ocr_text or len(ocr_text.strip()) < 5:
        return "Aucun contenu détecté"

    # ================= PROMPT =================
    input_text = (
        "Tu es un assistant intelligent. "
        "Résume le texte suivant en une seule phrase claire et professionnelle en français : "
        f"{ocr_text[:800]}. "
        "Résumé:"
    )

    # ================= TOKENIZE =================
    inputs = tokenizer(
        input_text,
        return_tensors="pt",
        truncation=True,
        max_length=512
    ).to(device)

    # ================= GENERATE =================
    with torch.no_grad():
        output = model.generate(
            inputs["input_ids"],
            max_length=60,
            min_length=10,
            num_beams=5,
            length_penalty=1.5,
            do_sample=False
        )

    summary = tokenizer.decode(output[0], skip_special_tokens=True)

    return summary.strip()