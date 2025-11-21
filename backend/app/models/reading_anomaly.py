from sqlalchemy import Column, Integer, Float, ForeignKey, String, DateTime
from sqlalchemy.orm import relationship
from app.db.base_class import Base
from datetime import datetime, timezone
from typing import Optional

class ReadingAnomaly(Base):
    """
    Modelo SQLAlchemy para almacenar las detecciones de anomalías.
    Cada fila representa una lectura marcada como anómala por el modelo.
    """
    __tablename__ = "reading_anomalies"

    id: int = Column(Integer, primary_key=True, index=True) # PK autoincremental

    reading_id: str = Column(String, ForeignKey("readings.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    prediction_timestamp: datetime = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    anomaly_model_version: Optional[str] = Column("model_version", String(50), nullable=True)

    anomaly_score: float = Column(Float, nullable=False)

    reading = relationship("Reading")