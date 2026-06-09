# import platform
# import time
# from datetime import datetime
# import os
# import sys
# import requests
# import mss
# import mss.tools
# import json
# import shutil
# import threading
# import random

# # ================= SECURITY START =================
# # ❌ STOP si pas de user_id (IMPORTANT)
# if len(sys.argv) < 2:
#     print("❌ No user_id provided → stopping logger")
#     sys.exit(0)

# # ================= CONFIG =================
# USER_ID = sys.argv[1].strip()

# log_file = "activityaa_log.txt"
# screenshot_dir = "screenshotsaa"
# TASK_SCREENSHOT_DIR = "screenshottaches"

# os.makedirs(screenshot_dir, exist_ok=True)
# os.makedirs(TASK_SCREENSHOT_DIR, exist_ok=True)

# STOP_LOGGER = False

# print("OS détecté :", platform.system())
# print("USER_ID :", USER_ID)

# # ================= OS DETECTION =================
# OS = platform.system()
# if OS == "Darwin":
#     OS = "macOS"

# # ================= APP DETECTION =================
# def get_app_windows():
#     try:
#         import win32gui
#         hwnd = win32gui.GetForegroundWindow()
#         if hwnd == 0:
#             return ""
#         title = win32gui.GetWindowText(hwnd)
#         return title.split(" - ")[-1].strip() if " - " in title else title
#     except:
#         return ""

# def get_app_linux():
#     try:
#         import subprocess
#         win_id = subprocess.check_output(["xdotool", "getactivewindow"]).strip()
#         pid = subprocess.check_output(["xdotool", "getwindowpid", win_id]).strip()
#         return subprocess.check_output(["ps", "-p", pid.decode(), "-o", "comm="]).decode().strip()
#     except:
#         return ""

# def get_app_macos():
#     try:
#         script = '''
#         tell application "System Events"
#             get name of first application process whose frontmost is true
#         end tell
#         '''
#         import subprocess
#         return subprocess.check_output(["osascript", "-e", script]).decode().strip()
#     except:
#         return ""

# def get_application():
#     if OS == "Windows":
#         return get_app_windows()
#     elif OS == "Linux":
#         return get_app_linux()
#     elif OS == "macOS":
#         return get_app_macos()
#     return ""

# # ================= SCREENSHOT =================
# def take_screenshot(app):
#     if STOP_LOGGER:
#         return ""

#     try:
#         filename = ""

#         if OS == "Windows":
#             import win32gui
#             hwnd = win32gui.GetForegroundWindow()
#             if hwnd == 0:
#                 return ""

#             title = win32gui.GetWindowText(hwnd)
#             safe_name = "".join(c for c in title if c.isalnum() or c in (" ", "_"))

#             filename = f"{screenshot_dir}/{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

#             x1, y1, x2, y2 = win32gui.GetWindowRect(hwnd)

#             with mss.mss() as sct:
#                 monitor = {"top": y1, "left": x1, "width": x2 - x1, "height": y2 - y1}
#                 img = sct.grab(monitor)
#                 mss.tools.to_png(img.rgb, img.size, output=filename)

#         elif OS == "Linux":
#             import pyscreenshot as ImageGrab
#             filename = f"{screenshot_dir}/{app}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
#             ImageGrab.grab().save(filename)

#         elif OS == "macOS":
#             filename = f"{screenshot_dir}/{app}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
#             os.system(f"screencapture -x {filename}")

#         return filename

#     except:
#         return ""

# # ================= ACTIVITY LOG =================
# def log_short(app, start, end):
#     if STOP_LOGGER:
#         return

#     duration = round((end - start).total_seconds(), 2)

#     log_data = {
#         "start": start.strftime('%Y-%m-%d %H:%M:%S'),
#         "end": end.strftime('%Y-%m-%d %H:%M:%S'),
#         "app": app,
#         "duration": duration,
#         "user_id": USER_ID
#     }

#     # ❌ sécurité backend
#     if not USER_ID:
#         return

#     try:
#         requests.post(
#             "http://localhost:8000/activity_logs/",
#             json=log_data,
#             timeout=5
#         )
#     except:
#         pass

# # ================= TASK CAPTURE =================
# def capture_for_task(task_id: str, user_id: str):
#     if STOP_LOGGER:
#         return {}

#     app = get_application()
#     filename = take_screenshot(app)

#     ts = datetime.now().isoformat()

#     record = {
#         "task_id": task_id,
#         "user_id": user_id,
#         "app": app,
#         "image": filename,
#         "captured_at": ts,
#     }

#     return record

# # ================= THREAD WORKER =================
# def _capture_worker(task_id, user_id, stop_event, max_interval_seconds=600):
#     while not stop_event.is_set() and not STOP_LOGGER:
#         delay = random.randint(30, max(30, max_interval_seconds))

#         if stop_event.wait(delay):
#             break

#         try:
#             capture_for_task(task_id, user_id)
#         except:
#             pass

# # ================= THREAD STORAGE =================
# _capture_threads = {}

# def stop_all_captures_for_user(user_id: str):
#     keys = [k for k in _capture_threads if k.startswith(f"{user_id}:")]

#     for k in keys:
#         info = _capture_threads.get(k)
#         if info:
#             try:
#                 info["stop"].set()
#                 info["thread"].join(timeout=5)
#             except:
#                 pass
#             _capture_threads.pop(k, None)

# # ================= STOP LOGGER =================
# def stop_logger():
#     global STOP_LOGGER
#     STOP_LOGGER = True
#     stop_all_captures_for_user(USER_ID)

# # ================= MAIN LOOP =================
# last_app = ""
# start_time = datetime.now()

# while not STOP_LOGGER:
#     app = get_application()

#     if last_app == "":
#         last_app = app
#         start_time = datetime.now()

#     elif app != last_app:
#         end_time = datetime.now()
#         log_short(last_app, start_time, end_time)

#         last_app = app
#         start_time = datetime.now()

#     time.sleep(1)