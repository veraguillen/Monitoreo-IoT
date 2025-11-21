from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog

class AuditTrailManager:
    def __init__(self, db: Session):
        self.db = db
    
    async def log_event(
        self,
        event_type: str,
        user_id: str,
        details: Dict[str, Any],
        ip_address: Optional[str] = None
    ) -> AuditLog:
        audit_entry = AuditLog(
            timestamp=datetime.utcnow(),
            user_id=user_id,
            event_type=event_type,
            details=details,
            ip_address=ip_address
        )
        self.db.add(audit_entry)
        self.db.commit()
        return audit_entry
    
    async def get_audit_trail(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        event_type: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> List[AuditLog]:
        query = self.db.query(AuditLog)
        
        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)
        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)
        if event_type:
            query = query.filter(AuditLog.event_type == event_type)
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        
        return query.order_by(AuditLog.timestamp.desc()).all()