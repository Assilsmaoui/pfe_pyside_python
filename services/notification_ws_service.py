from PySide6.QtCore import QThread, Signal
from websocket import WebSocket
import json


class NotificationWSWorker(QThread):
    new_notification = Signal(dict)

    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.running = True
        self.ws = None

    def run(self):
        print("USER ID WS =", self.user_id)
        ws_url = f"ws://localhost:8000/ws/notifications/{self.user_id}"

        try:
            self.ws = WebSocket()
            self.ws.connect(ws_url)

            print("✅ WebSocket connecté")

            while self.running:
                msg = self.ws.recv()

                print("📩 message reçu :", msg)

                data = json.loads(msg)
                self.new_notification.emit(data)

        except Exception as e:
            print("❌ WebSocket error:", e)

        finally:
            if self.ws:
                self.ws.close()
                print("🔌 WebSocket fermé")

    def stop(self):
        self.running = False
        if self.ws:
            self.ws.close()