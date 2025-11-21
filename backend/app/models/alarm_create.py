<<<<<<< HEAD
from typing import Optional
from pydantic import BaseModel

class AlarmCreate(BaseModel):
    sensor_id: str
    min_threshold: Optional[float] = None
    max_threshold: Optional[float] = None
    severity: str  # Ej: "ALTA", "MEDIA", "BAJA"
    is_active: bool = True
    alarm_class: Optional[str] = None
=======
from typing import Optional
from pydantic import BaseModel

class AlarmCreate(BaseModel):
    sensor_id: str
    min_threshold: Optional[float] = None
    max_threshold: Optional[float] = None
    severity: str  # Ej: "ALTA", "MEDIA", "BAJA"
    is_active: bool = True
    alarm_class: Optional[str] = None
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
    system_id: str