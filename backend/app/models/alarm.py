from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.base_class import Base

from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, ARRAY

class Alarm(Base):
    __tablename__ = "alarms"
    
    id = Column(String, primary_key=True)  # Cambiar a String
    sensor_id = Column(String, ForeignKey("sensors.id"))  # Cambiar a String
    type = Column(String, nullable=False)  # HIGH, LOW, RAPID_CHANGE
    threshold = Column(Float, nullable=False)
    enabled = Column(Boolean, default=True)
    notification_emails = Column(ARRAY(String))
    notification_phones = Column(ARRAY(String))
    

    # Mueve la importación aquí
    @classmethod
    def get_sensor_class(cls):
        from app.models.sensor import Sensor
        return Sensor
    # Relación con Sensor
<<<<<<< HEAD
    sensor = relationship("Sensor", back_populates="alarms")


=======
    sensor = relationship("Sensor", back_populates="alarms")
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
