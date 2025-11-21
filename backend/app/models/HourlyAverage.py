<<<<<<< HEAD
from sqlalchemy import Column, Integer, String, Boolean
from backend.app.db.base_class import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, DateTime
class HourlyAverage(Base):
    __tablename__ = "hourly_averages"
    id = Column(String, primary_key=True)  # Mantener como String
    sensor_id = Column(String, ForeignKey("sensors.id"), nullable=False)  # Mantener como String
    hour = Column(DateTime(timezone=True), nullable=False)
=======
from sqlalchemy import Column, Integer, String, Boolean
from backend.app.db.base_class import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, DateTime
class HourlyAverage(Base):
    __tablename__ = "hourly_averages"
    id = Column(String, primary_key=True)  # Mantener como String
    sensor_id = Column(String, ForeignKey("sensors.id"), nullable=False)  # Mantener como String
    hour = Column(DateTime(timezone=True), nullable=False)
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
    average_value = Column(Float, nullable=False)