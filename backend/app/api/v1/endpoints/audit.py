from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_db
from app.core.security import get_current_user, get_current_user_admin, get_user_id, get_user_role
from app.models.audit_log import AuditLog
from app.models.user import User
from app.services.audit_service import AuditService
from app.schemas.audit_log import AuditLogSchema

router = APIRouter()

# @router.get("/audit-trail/", response_model=List[AuditLogSchema])
# def get_audit_trail(
#     start_date: Optional[datetime] = None,
#     end_date: Optional[datetime] = None,
#     event_type: Optional[str] = None,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user_admin)  # Solo admin puede consultar
# ):
#     audit = AuditService()
#     return audit.get_audit_trail(start_date, end_date, event_type, db)


@router.get("/audit-logs/", response_model=List[AuditLogSchema])
async def get_audit_logs(  # ✅ Convertir la función en asíncrona
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    event_type: Optional[str] = None,
    db: Session = Depends(get_db),
    user_info: dict = Depends(get_user_role),
):
    user_role = user_info["role"]
    if user_role.lower() != "administrador":
        raise HTTPException(status_code=403, detail="Not enough privileges")

    user_id = user_info["user_id"]

    user = await AuditService.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")


    query = db.query(AuditLog)

    if start_date:
        query = query.filter(AuditLog.timestamp >= start_date)
    if end_date:
        query = query.filter(AuditLog.timestamp <= end_date)
    if event_type:
        query = query.filter(AuditLog.event_type == event_type)

    AuditService.log_event(
        db=db,
        user_id=user.id,
        event_type="AUDIT_LOGS",
        details={
            "user_username": user.username,
            "email": user.email,
            "role": user.role,
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "event_type": event_type
        }
    )
    return query.order_by(AuditLog.timestamp.desc()).all()


