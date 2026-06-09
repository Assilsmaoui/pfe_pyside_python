import platform
import time
from datetime import datetime
import os
import sys
import requests
import mss
import mss.tools
import threading
import random
import re

BACKEND_URL = "http://127.0.0.1:8000"

# ================= SECURITY =================
if len(sys.argv) < 4:
    print("❌ Missing user_id, token or task_id → exit")
    sys.exit(0)

USER_ID = sys.argv[1]
TOKEN = sys.argv[2]
TASK_ID = sys.argv[3]
TASK_TITLE = sys.argv[4] if len(sys.argv) > 4 else ""
TASK_DESCRIPTION = sys.argv[5] if len(sys.argv) > 5 else ""

STOP_FILE = f"stop_{USER_ID}.flag"
RUN_FILE = f"run_{USER_ID}_{TASK_ID}.flag"

# ================= CONFIG =================
screenshot_dir = "screenshotsaa"
os.makedirs(screenshot_dir, exist_ok=True)

STOP_LOGGER = False

# ================= OS =================
OS = platform.system()
if OS == "Darwin":
    OS = "macOS"

# ================= APP DETECTION =================
def get_app_windows():
    try:
        import win32gui
        hwnd = win32gui.GetForegroundWindow()
        if hwnd == 0:
            return ""
        title = win32gui.GetWindowText(hwnd)
        return title.split(" - ")[-1].strip()
    except:
        return ""

def get_app_linux():
    try:
        import subprocess
        win_id = subprocess.check_output(["xdotool", "getactivewindow"]).strip()
        pid = subprocess.check_output(["xdotool", "getwindowpid", win_id]).strip()
        return subprocess.check_output(["ps", "-p", pid.decode(), "-o", "comm="]).decode().strip()
    except:
        return ""

def get_app_macos():
    try:
        import subprocess
        script = '''
        tell application "System Events"
            get name of first application process whose frontmost is true
        end tell
        '''
        return subprocess.check_output(["osascript", "-e", script]).decode().strip()
    except:
        return ""

def get_application():
    if OS == "Windows":
        return get_app_windows()
    elif OS == "Linux":
        return get_app_linux()
    elif OS == "macOS":
        return get_app_macos()
    return ""

# ================= SCREENSHOT =================
def take_screenshot(app):
    if STOP_LOGGER:
        return ""

    try:
        if OS == "Windows":
            import win32gui
            hwnd = win32gui.GetForegroundWindow()
            if hwnd == 0:
                return ""

            title = win32gui.GetWindowText(hwnd)
            safe_name = "".join(c for c in title if c.isalnum() or c in (" ", "_"))

            filename = f"{screenshot_dir}/{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

            x1, y1, x2, y2 = win32gui.GetWindowRect(hwnd)

            with mss.mss() as sct:
                monitor = {"top": y1, "left": x1, "width": x2 - x1, "height": y2 - y1}
                img = sct.grab(monitor)
                mss.tools.to_png(img.rgb, img.size, output=filename)

        elif OS == "Linux":
            import pyscreenshot as ImageGrab
            filename = f"{screenshot_dir}/{app}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            ImageGrab.grab().save(filename)

        elif OS == "macOS":
            filename = f"{screenshot_dir}/{app}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            os.system(f"screencapture -x {filename}")

        return filename

    except:
        return ""

# ================= OCR =================
def build_console_summary(ocr_clean: str, task_title: str = "", task_description: str = ""):
    text = (ocr_clean or "").lower()

    if not text:
        return task_title or task_description or "Aucune activité détectée"

    text = re.sub(r"[^\w\s]", " ", text)
    words = text.split()

    seen = set()
    unique_words = []

    for w in words:
        if w not in seen and len(w) > 3:
            seen.add(w)
            unique_words.append(w)

    core = unique_words[:12]

    if task_title:
        return f"{task_title} en cours : {' '.join(core)}"
    return "Activité détectée : " + " ".join(core)

# ================= SEND =================
def _send_activity_log(log_data):
    response = requests.post(
        f"{BACKEND_URL}/activity_logs",
        json=log_data,
        headers={"Authorization": f"Bearer {TOKEN}"},
        timeout=10,
    )
    response.raise_for_status()

    return response.json().get("screenshot_id") or response.json().get("inserted_id")

# ================= LOG SHORT =================
def log_short(app, start, end, capture_type="periodic", ocr_text=""):
    if STOP_LOGGER:
        return

    duration = round((end - start).total_seconds(), 2)
    screenshot_path = take_screenshot(app)

    log_data = {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "app": app,
        "user_id": USER_ID,
        "task_id": TASK_ID,
        "type": capture_type,
        "image": screenshot_path,
        "duration": duration if capture_type == "switch" else 0,
        "ocr_text": ocr_text if capture_type == "periodic" else ""
    }

    screenshot_id = _send_activity_log(log_data)

    # résumé uniquement periodic
    if capture_type == "periodic" and screenshot_id:
        threading.Thread(
            target=_run_summary,
            args=(screenshot_id, screenshot_path),
            daemon=True
        ).start()

# ================= SUMMARY =================
def _run_summary(screenshot_id, image_path):
    try:
        try:
            from utils.test_model import run_pipeline
        except:
            from test_model import run_pipeline

        _, _, summary = run_pipeline(image_path)

        if summary:
            requests.patch(
                f"{BACKEND_URL}/activity_logs/{screenshot_id}/summary",
                json={"ocr_text": summary},
                timeout=10,
            )
    except Exception as e:
        print("SUMMARY ERROR:", e)

# ================= SWITCH TRACKER =================
last_app = None
last_time = None

def _switch_monitor():
    global last_app, last_time

    last_app = get_application()
    last_time = datetime.now()

    while not STOP_LOGGER:
        time.sleep(1)

        current_app = get_application()

        if current_app != last_app and current_app != "":
            end_time = datetime.now()

            duration = (end_time - last_time).total_seconds()

            # ================= RULE 10s =================
            if duration >= 10:
                log_short(
                    last_app,
                    last_time,
                    end_time,
                    capture_type="switch"
                )
            else:
                print(f"SKIP SWITCH (<10s): {last_app} → {duration:.2f}s")

            # reset tracking
            last_app = current_app
            last_time = datetime.now()

# ================= PERIODIC =================
def _capture_worker():
    while not STOP_LOGGER:

        delay = random.randint(60, 300)
        time.sleep(delay)

        app = get_application()
        ocr_text = "OCR PLACEHOLDER"

        log_short(
            app,
            datetime.now(),
            datetime.now(),
            capture_type="periodic",
            ocr_text=ocr_text
        )

# ================= CAPTURE FOR TASK (RESTORED) =================
def capture_for_task(task_id: str, user_id: str, task_title: str = "", task_description: str = ""):
    if STOP_LOGGER:
        return {}

    app = get_application()
    filename = take_screenshot(app)

    ts = datetime.now().isoformat()

    raw_text = ""
    clean_text = ""

    try:
        if filename:
            try:
                from utils.tesseractOCR import process_image
            except:
                from tesseractOCR import process_image

            ocr_result = process_image(filename) or {}

            raw_text = ocr_result.get("raw", "")
            clean_text = ocr_result.get("clean", "")

    except Exception as e:
        print("OCR ERROR:", e)

    summary = build_console_summary(clean_text, task_title, task_description)

    return {
        "task_id": task_id,
        "user_id": user_id,
        "app": app,
        "image": filename,
        "captured_at": ts,
        "task_title": task_title,
        "task_description": task_description,
        "ocr_raw": raw_text,
        "ocr_clean": clean_text,
        "summary": summary,
    }

# ================= START =================
if __name__ == "__main__":

    if "--stop" in sys.argv:
        sys.exit(0)

    threading.Thread(target=_switch_monitor, daemon=True).start()
    threading.Thread(target=_capture_worker, daemon=True).start()

    while not STOP_LOGGER:

        if not os.path.exists(RUN_FILE):
            break

        if os.path.exists(STOP_FILE):
            os.remove(STOP_FILE)
            break

        time.sleep(1)

    print("STOPPED")