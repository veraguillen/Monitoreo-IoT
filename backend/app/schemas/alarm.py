from typing import Optional, List
from pydantic import BaseModel

class AlarmCreate(BaseModel):
    sensor_id: str
    min_threshold: Optional[float] = None
    max_threshold: Optional[float] = None
    severity: str  # Ej: "ALTA", "MEDIA", "BAJA"
    is_active: bool = True
    alarm_class: Optional[str] = None
    system_id: str
    notification_emails: Optional[List[str]] = None
<<<<<<< HEAD
    notification_phones: Optional[List[str]] = None
=======
    notification_phones: Optional[List[str]] = None


>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
