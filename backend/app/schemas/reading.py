from datetime import datetime
from pydantic import BaseModel
from typing import Optional

class ReadingBase(BaseModel):
    sensor_id: str
    name: Optional[str]  # Hacemos el campo opcional
    timestamp: datetime
    value: float
    digital_signature: str

class ReadingCreate(ReadingBase):
    pass

class Reading(ReadingBase):
    id: str

    class Config:
        orm_mode = True