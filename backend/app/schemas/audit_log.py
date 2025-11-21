from pydantic import BaseModel
from datetime import datetime
from typing import Dict, Any, Optional

class AuditLogSchema(BaseModel):
    id: str
    user_id: Optional[int]
    event_type: str
    details: Dict[str,Any]
    timestamp: datetime

    class Config:
        orm_mode = True  
        from_attributes = True