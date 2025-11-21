from sqlalchemy import Column, Integer, Float, ForeignKey, String, DateTime
from sqlalchemy.orm import relationship
from app.db.base_class import Base


class Reading(Base):
    __tablename__ = "readings"
    
    id = Column(Integer, primary_key=True)
    sensor_id = Column(String, ForeignKey("sensors.id"))
    timestamp = Column(DateTime(timezone=True), nullable=False)
    value = Column(Float, nullable=False)
    digital_signature = Column(String, nullable=False)
    
    sensor = relationship("Sensor", back_populates="readings")
