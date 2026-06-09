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

BACKEND_URL = "http://127.0.0.1:8000"

# ================= SECURITY START =================
if len(sys.argv) < 4:
    print("❌ Missing user_id, token or task_id → exit")
    sys.exit(0)

USER_ID = sys.argv[1]
TOKEN = sys.argv[2]
TASK_ID = sys.argv[3]
TASK_TITLE = sys.argv[4] if len(sys.argv) > 4 else ""
TASK_DESCRIPTION = sys.argv[5] if len(sys.argv) > 5 else ""

if USER_ID == "" or TOKEN == "":
    print("❌ Empty user_id or token → exit")
    sys.exit(0)

print("USER_ID :", USER_ID)
print("TOKEN OK")

STOP_FILE = f"stop_{USER_ID}.flag"
RUN_FILE = f"run_{USER_ID}_{TASK_ID}.flag"

# ================= CONFIG =================
log_file = "activityaa_log.txt"
screenshot_dir = "screenshotsaa"
TASK_SCREENSHOT_DIR = "screenshottaches"

os.makedirs(screenshot_dir, exist_ok=True)
os.makedirs(TASK_SCREENSHOT_DIR, exist_ok=True)

STOP_LOGGER = False

# ================= OS DETECTION =================
OS = platform.system()
if OS == "Darwin":
    OS = "macOS"
print("OS détecté :", OS)

# ================= APP DETECTION =================
def get_app_windows():
    try:
        import win32gui
        hwnd = win32gui.GetForegroundWindow()
        if hwnd == 0:
            return ""
        title = win32gui.GetWindowText(hwnd)
        return title.split(" - ")[-1].strip() if " - " in title else title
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
        script = '''
        tell application "System Events"
            get name of first application process whose frontmost is true
        end tell
        '''
        import subprocess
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
        filename = ""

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

# ================= ACTIVITY LOG =================
def log_short(app, start, end, task_id=None):
    if STOP_LOGGER:
        return

    duration = round((end - start).total_seconds(), 2)

    effective_task_id = task_id if task_id is not None else TASK_ID
    screenshot_path = take_screenshot(app)

    log_data = {
        "start": start.strftime('%Y-%m-%d %H:%M:%S'),
        "end": end.strftime('%Y-%m-%d %H:%M:%S'),
        "app": app,
        "duration": duration,
        "user_id": USER_ID,
        "task_id": effective_task_id,
        "image": screenshot_path,
        "ocr_raw": "",
        "ocr_clean": "",
    }

    try:
        screenshot_id = _send_activity_log(log_data)
        print("✅ LOG ENVOYÉ, screenshot_id:", screenshot_id)

        if screenshot_id and screenshot_path:
            _schedule_summary_update(screenshot_id, screenshot_path)

    except Exception as e:
        print("❌ ERROR SEND LOG:", e)

# ================= OCR =================
import subprocess

def build_console_summary(ocr_clean: str, task_title: str = "", task_description: str = ""):
    import re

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
    else:
        return "Activité détectée : " + " ".join(core)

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
        print("❌ OCR ERROR:", e)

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

# ================= REQUEST =================
def _send_activity_log(log_data):
    response = requests.post(
        f"{BACKEND_URL}/activity_logs",
        json=log_data,
        headers={"Authorization": f"Bearer {TOKEN}"},
        timeout=10,
    )
    response.raise_for_status()

    payload = response.json() or {}
    return payload.get("screenshot_id") or payload.get("inserted_id")

def _update_activity_log_summary(screenshot_id, ocr_text):
    if not screenshot_id:
        return

    response = requests.patch(
        f"{BACKEND_URL}/activity_logs/{screenshot_id}/summary",
        json={"ocr_text": ocr_text},
        timeout=10,
    )
    response.raise_for_status()

def _generate_summary_and_update(screenshot_id, image_path):
    try:
        try:
            from utils.test_model import run_pipeline
        except:
            from test_model import run_pipeline

        _, _, summary = run_pipeline(image_path)
        if summary:
            _update_activity_log_summary(screenshot_id, summary)
    except Exception as e:
        print("❌ SUMMARY UPDATE ERROR:", e)

def _schedule_summary_update(screenshot_id, image_path):
    if not screenshot_id or not image_path:
        return

    threading.Thread(
        target=_generate_summary_and_update,
        args=(screenshot_id, image_path),
        daemon=True,
    ).start()

# ================= WORKER (ONLY SOURCE OF CAPTURE) =================
def _capture_worker(task_id, user_id, stop_event, max_interval_seconds=600):
    while not stop_event.is_set() and not STOP_LOGGER:

        delay = random.randint(60, 300)  # 5–15 min

        if stop_event.wait(delay):
            break

        try:
            app = get_application()
            log_short(app, datetime.now(), datetime.now(), task_id)

        except Exception as e:
            print("WORKER ERROR:", e)

# ================= THREAD STORAGE =================
_capture_threads = {}

def start_capture_for_task(task_id: str, user_id: str, max_interval_seconds: int = 600):
    key = f"{user_id}:{task_id}"
    if key in _capture_threads:
        return

    stop_event = threading.Event()
    thread = threading.Thread(
        target=_capture_worker,
        args=(task_id, user_id, stop_event, max_interval_seconds),
        daemon=True
    )
    _capture_threads[key] = {"thread": thread, "stop": stop_event}
    thread.start()

def stop_all_captures_for_user(user_id: str):
    keys = [k for k in _capture_threads if k.startswith(f"{user_id}:")]

    for k in keys:
        info = _capture_threads.get(k)
        if info:
            try:
                info["stop"].set()
                info["thread"].join(timeout=5)
            except:
                pass
            _capture_threads.pop(k, None)

def stop_logger():
    global STOP_LOGGER
    STOP_LOGGER = True
    stop_all_captures_for_user(USER_ID)

# ================= MAIN =================
if __name__ == "__main__":

    if '--stop' in sys.argv:
        print("[INFO] STOP")
        sys.exit(0)

    start_capture_for_task(TASK_ID, USER_ID)

    while not STOP_LOGGER:

        if not os.path.exists(RUN_FILE):
            break

        if os.path.exists(STOP_FILE):
            os.remove(STOP_FILE)
            break

        time.sleep(1)

    print("STOPPED")