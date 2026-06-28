import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .services import docker_service


class ConsoleConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_group_name = 'console'
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()
        self.running = True
        self.poll_task = asyncio.create_task(self._poll_logs())

    async def disconnect(self, close_code):
        self.running = False
        if hasattr(self, 'poll_task'):
            self.poll_task.cancel()
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def _poll_logs(self):
        last_timestamp = None
        while self.running:
            try:
                logs = await database_sync_to_async(docker_service.get_logs)(tail=30)
                new_logs = []
                for log in logs:
                    ts = log.get('timestamp')
                    if not last_timestamp or (ts and ts > last_timestamp):
                        new_logs.append(log)
                
                if new_logs:
                    timestamps = [l.get('timestamp') for l in new_logs if l.get('timestamp')]
                    if timestamps:
                        last_timestamp = max(timestamps)
                    for log in new_logs:
                        await self.send(text_data=json.dumps(log))
            except Exception:
                pass
            await asyncio.sleep(2)
