<<<<<<< HEAD
from app.db.session import Base
from sqlalchemy import Column, String, Float, ForeignKey, func, DateTime
from sqlalchemy.sql import func

class AlarmEvent(Base):
    __tablename__ = 'alarm_event'
    id = Column(String, primary_key=True)
    alarm_id = Column(String, ForeignKey('alarm_configs.id'))
    trigger_time = Column(DateTime, default=func.current_timestamp())
    value = Column(Float)

    def __repr__(self):
=======
from app.db.session import Base
from sqlalchemy import Column, String, Float, ForeignKey, func, DateTime
from sqlalchemy.sql import func

class AlarmEvent(Base):
    __tablename__ = 'alarm_event'
    id = Column(String, primary_key=True)
    alarm_id = Column(String, ForeignKey('alarm_config.id'))
    trigger_time = Column(DateTime, default=func.current_timestamp())
    value = Column(Float)

    def __repr__(self):
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
        return f"AlarmEvent(id={self.id}, alarm_id={self.alarm_id}, trigger_time={self.trigger_time}, value={self.value})"