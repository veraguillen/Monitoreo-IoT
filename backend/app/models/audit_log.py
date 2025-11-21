from app.db.base_class import Base
from sqlalchemy import JSON, Column, DateTime, ForeignKey, String
class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(String, primary_key=True)  # Mantener como String
    user_id = Column(String, ForeignKey("users.id"))  # Mantener como String
    timestamp = Column(DateTime(timezone=True), nullable=False)
    event_type = Column(String, nullable=False)
    details = Column(JSON, nullable=False)