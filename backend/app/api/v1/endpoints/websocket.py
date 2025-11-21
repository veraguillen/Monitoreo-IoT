import asyncio
from fastapi import Depends, WebSocket, WebSocketDisconnect
from fastapi import FastAPI

app = FastAPI()

from backend.app.core.security import get_current_user
from backend.app.models.user import User


@app.websocket("/ws/sensor/{sensor_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    sensor_id: str,
    current_user: User = Depends(get_current_user)
):
    await websocket.accept()
    try:
        while True:
            reading = await get_latest_reading(sensor_id)
            await websocket.send_json(reading.dict())
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        await websocket.close()