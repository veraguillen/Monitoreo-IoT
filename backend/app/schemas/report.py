from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class ReportConfig(BaseModel):
    type: str  # 'DAILY', 'WEEKLY', 'MONTHLY'
    start_date: datetime
    end_date: datetime
    sensors: List[str]
    include_alarms: bool
    include_audit_trail: bool

