import asyncio
import json

import websockets

from services.notification_service import show_notification


async def listen(user_id: str):
    url = f"ws://127.0.0.1:8000/ws/notifications/{user_id}"

    async with websockets.connect(url) as ws:
        print("CONNECTED:", user_id)

        while True:
            msg = await ws.recv()
            data = json.loads(msg)

            print("RECEIVED:", data)

            show_notification(data["message"])