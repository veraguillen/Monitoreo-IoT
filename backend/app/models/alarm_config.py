<<<<<<< HEAD
from sqlalchemy import Column, String, Float, Boolean, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()

class AlarmConfig(Base):
    __tablename__ = "alarm_config"

    id = Column(String, primary_key=True, index=True)  # Puedes usar un UUID para generar IDs únicos
    system_id = Column(String, index=True)
    sensor_id = Column(String, index=True)
    min_threshold = Column(Float, nullable=True)
    max_threshold = Column(Float, nullable=True)
    severity = Column(String)  # Ej: "ALTA", "MEDIA", "BAJA"
    is_active = Column(Boolean, default=True)
    alarm_class = Column(String, nullable=True)
    triggered = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
=======
from sqlalchemy import Column, String, Float, Boolean, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()

class AlarmConfig(Base):
    __tablename__ = "alarm_config"

    id = Column(String, primary_key=True, index=True)  # Puedes usar un UUID para generar IDs únicos
    system_id = Column(String, index=True)
    sensor_id = Column(String, index=True)
    min_threshold = Column(Float, nullable=True)
    max_threshold = Column(Float, nullable=True)
    severity = Column(String)  # Ej: "ALTA", "MEDIA", "BAJA"
    is_active = Column(Boolean, default=True)
    alarm_class = Column(String, nullable=True)
    triggered = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())