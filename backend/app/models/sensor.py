from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.orm import relationship
from app.db.base_class import Base
from app.models.alarm import Alarm

class Sensor(Base):
    __tablename__ = "sensors"
    
    id = Column(String, primary_key=True)  # Cambiar a String
    name = Column(String, nullable=False)
    location = Column(String, nullable=False)
    type = Column(String, nullable=False)
    active = Column(Boolean, default=True)
    sampling_rate = Column(Integer)  # in seconds
    readings = relationship("Reading", back_populates="sensor")
    alarms = relationship("Alarm", back_populates="sensor")


