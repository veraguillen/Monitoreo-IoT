<<<<<<< HEAD
from sqlalchemy.orm import Session
from app.models.reading import Reading, LiveReading
from datetime import datetime, timedelta

def get_live_reading(db: Session, sensor_id: str, minutes: int = 10) -> LiveReading:
    cutoff = datetime.utcnow() - timedelta(minutes=minutes)
    return db.query(LiveReading).filter(
        LiveReading.sensor_id == sensor_id,
        LiveReading.timestamp >= cutoff
    ).order_by(LiveReading.timestamp.desc()).first()

def update_live_reading(db: Session, sensor_id: str, value: float, timestamp: datetime) -> LiveReading:
    reading = db.query(LiveReading).filter(LiveReading.sensor_id == sensor_id).first()
    if not reading:
        reading = LiveReading(
            id=f"{sensor_id}_live",
            sensor_id=sensor_id,
            value=value,
            timestamp=timestamp,
            age_seconds=0
        )
        db.add(reading)
    else:
        reading.value = value
        reading.timestamp = timestamp
        reading.age_seconds = int((datetime.utcnow() - timestamp).total_seconds())
    db.commit()
    return reading

def calculate_hourly_averages(db: Session):
    yesterday = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    for sensor_id in VALID_SENSOR_IDS:
        readings = db.query(Reading).filter(
            Reading.sensor_id == sensor_id,
            Reading.timestamp >= yesterday,
            Reading.timestamp < yesterday + timedelta(days=1)
        ).all()
        hourly_data = {}
        for reading in readings:
            hour = reading.timestamp.replace(minute=0, second=0, microsecond=0)
            if hour not in hourly_data:
                hourly_data[hour] = []
            hourly_data[hour].append(reading.value)
        for hour, values in hourly_data.items():
            avg = sum(values) / len(values)
=======
from sqlalchemy.orm import Session
from app.models.reading import Reading, LiveReading
from datetime import datetime, timedelta

def get_live_reading(db: Session, sensor_id: str, minutes: int = 10) -> LiveReading:
    cutoff = datetime.utcnow() - timedelta(minutes=minutes)
    return db.query(LiveReading).filter(
        LiveReading.sensor_id == sensor_id,
        LiveReading.timestamp >= cutoff
    ).order_by(LiveReading.timestamp.desc()).first()

def update_live_reading(db: Session, sensor_id: str, value: float, timestamp: datetime) -> LiveReading:
    reading = db.query(LiveReading).filter(LiveReading.sensor_id == sensor_id).first()
    if not reading:
        reading = LiveReading(
            id=f"{sensor_id}_live",
            sensor_id=sensor_id,
            value=value,
            timestamp=timestamp,
            age_seconds=0
        )
        db.add(reading)
    else:
        reading.value = value
        reading.timestamp = timestamp
        reading.age_seconds = int((datetime.utcnow() - timestamp).total_seconds())
    db.commit()
    return reading

def calculate_hourly_averages(db: Session):
    yesterday = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    for sensor_id in VALID_SENSOR_IDS:
        readings = db.query(Reading).filter(
            Reading.sensor_id == sensor_id,
            Reading.timestamp >= yesterday,
            Reading.timestamp < yesterday + timedelta(days=1)
        ).all()
        hourly_data = {}
        for reading in readings:
            hour = reading.timestamp.replace(minute=0, second=0, microsecond=0)
            if hour not in hourly_data:
                hourly_data[hour] = []
            hourly_data[hour].append(reading.value)
        for hour, values in hourly_data.items():
            avg = sum(values) / len(values)
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
            # Guardar en tabla hourly_averages (a definir)