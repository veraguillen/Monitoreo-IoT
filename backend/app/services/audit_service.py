from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog
from datetime import datetime
import uuid
import logging
from app.models.user import User

logger = logging.getLogger(__name__)

class AuditService:
    @staticmethod
    def log_event(
        db: Session,
        user_id: str,
        event_type: str,
        details: dict
    ) -> None:
        try:
            logging.info("Iniciando save audit log")
            audit_log = AuditLog(
                id=str(uuid.uuid4()),
                user_id=user_id,
                event_type=event_type,
                details=details,
                timestamp=datetime.utcnow()
            )
            db.add(audit_log)
            db.commit()
            logging.info("Audit log saved successfully.")
        except Exception as e:
            db.rollback()
            logger.error(f"Error al registrar evento de auditoría: {str(e)}")

    @staticmethod
    async def get_user_by_id(db: Session, id: str) -> User:
        """Busca un usuario en la base de datos por su ID y retorna sus datos."""
        try:
            user = db.query(User).filter(User.id == id).first()
            if not user:
                logger.warning(f"Usuario con ID {id} no encontrado.")
                return None 
            return user
        except Exception as e:
            logger.error(f"Error al buscar usuario por ID {id}: {str(e)}")
            return None
