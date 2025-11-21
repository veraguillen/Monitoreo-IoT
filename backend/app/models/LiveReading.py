<<<<<<< HEAD
from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.orm import relationship
from backend.app.db.base_class import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, DateTime
class LiveReading(Base):
    __tablename__ = "live_readings"
    id = Column(String, primary_key=True)  # Mantener como String
    sensor_id = Column(String, ForeignKey("sensors.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    value = Column(Float, nullable=False)
    age_seconds = Column(Integer, default=0)
=======
from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.orm import relationship
from backend.app.db.base_class import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, DateTime
class LiveReading(Base):
    __tablename__ = "live_readings"
    id = Column(String, primary_key=True)  # Mantener como String
    sensor_id = Column(String, ForeignKey("sensors.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    value = Column(Float, nullable=False)
    age_seconds = Column(Integer, default=0)
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
    sensor = relationship("Sensor")