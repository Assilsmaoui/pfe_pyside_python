# ==========================================
# IMPORTS
# ==========================================
import os
import sys
import threading
from datetime import datetime
import requests

from views.app_entry import run_app

# ==========================================
# ENV QT FIX
# ==========================================
os.environ.setdefault('QT_ENABLE_HIGHDPI_SCALING', '1')
os.environ.setdefault('QT_AUTO_SCREEN_SCALE_FACTOR', '1')

# ==========================================
# GLOBAL LOCKS (IMPORTANT FIX)
# ==========================================
model_lock = threading.Lock()
_model_loaded = False


# ==========================================
# MODEL INITIALIZATION SAFETY
# ==========================================
def ensure_model_loaded():
    """
    Charge le modèle UNE SEULE FOIS dans toute l'application
    """
    global _model_loaded

    if _model_loaded:
        return

    with model_lock:
        if _model_loaded:
            return

        # Import du module pipeline (ton fichier OCR/T5)
        from utils import test_model

        # Force le chargement du modèle
        test_model._load_model()

        _model_loaded = True
        print("✅ Model loaded once globally")


# ==========================================
# SCREENSHOT
# ==========================================
def take_screenshot(label):
    try:
        import mss, mss.tools

        screenshot_dir = "screenshotsaa"
        os.makedirs(screenshot_dir, exist_ok=True)

        filename = f"{screenshot_dir}/punch_{label}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

        with mss.mss() as sct:
            monitor = sct.monitors[1]
            img = sct.grab(monitor)
            mss.tools.to_png(img.rgb, img.size, output=filename)

        return filename

    except Exception:
        return ""


# ==========================================
# POINTAGE BACKEND
# ==========================================
def send_pointage(start, end=None):

    app = "Application Système de Contrôle (Qt)"
    user_id = os.environ.get("APP_LOGGED_USER", "")

    data = {
        "user": user_id,
        "user_id": user_id,
        "app": app,
        "start_app": start.strftime('%Y-%m-%d %H:%M:%S'),
        "fin_app": end.strftime('%Y-%m-%d %H:%M:%S') if end else None,
        "duree": round((end - start).total_seconds(), 2) if end else None
    }

    try:
        requests.post(
            "http://localhost:8000/pointage",
            json=data,
            timeout=5
        )
    except Exception:
        pass


# ==========================================
# MAIN
# ==========================================
if __name__ == "__main__":

    START_TIME = datetime.now()

    # 🔥 FIX IMPORTANT : charger modèle UNE SEULE FOIS
    ensure_model_loaded()

    take_screenshot("start")

    try:
        run_app()

    except SystemExit:
        pass

    finally:
        END_TIME = datetime.now()

        take_screenshot("fin")

        try:
            t = threading.Thread(
                target=send_pointage,
                args=(START_TIME, END_TIME),
                daemon=True
            )
            t.start()
            t.join(6)

        except Exception:
            try:
                send_pointage(START_TIME, END_TIME)
            except Exception:
                pass