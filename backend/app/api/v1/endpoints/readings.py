from fastapi import APIRouter, Query, Depends, HTTPException
from typing import Optional, List
from sqlalchemy.orm import Session
from app.core.security import get_user_id
from app.db.session import get_db
from datetime import datetime
from app.models.reading import Reading as ReadingModel
from app.schemas.reading import Reading as ReadingSchema
import logging
from app.services.audit_service import AuditService

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/", response_model=List[ReadingSchema])
async def get_readings(
    sensor_id: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_user_id)
):
    try:
        #buscamos usuario 
        user = await AuditService.get_user_by_id(db, current_user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        logger.info(f"Received request with params: sensor_id={sensor_id}, start_date={start_date}, end_date={end_date}")
        
        # Primero, verificamos si hay datos en la base de datos
        all_readings = db.query(ReadingModel).all()
        logger.info(f"Total readings in database: {len(all_readings)}")
        if all_readings:
            logger.info(f"Sample timestamp: {all_readings[0].timestamp}")
        
        query = db.query(ReadingModel)
        logger.info(f"Initial query: {query}")

        if sensor_id:
            query = query.filter(ReadingModel.sensor_id == sensor_id)
            logger.info(f"Added sensor_id filter: {query}")

        # Convertir las fechas de string a datetime
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
            # Añadir hora 00:00:00
            start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
            query = query.filter(ReadingModel.timestamp >= start_date)
            logger.info(f"Added start_date filter: {query}")

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
            # Añadir hora 23:59:59
            end_date = end_date.replace(hour=23, minute=59, second=59, microsecond=999999)
            query = query.filter(ReadingModel.timestamp <= end_date)
            logger.info(f"Added end_date filter: {query}")

        readings = query.all()
        logger.info(f"Found {len(readings)} readings")
        
        # Transformar los resultados para incluir el nombre del sensor
        transformed_readings = []
        for reading in readings:
            reading_dict = {
                "id": reading.id,
                "sensor_id": reading.sensor_id,
                "name": reading.sensor.name if reading.sensor else None,
                "timestamp": reading.timestamp,
                "value": reading.value,
                "digital_signature": reading.digital_signature
            }
            transformed_readings.append(reading_dict)

        # Registrar evento de las busqueda
        logger.info("Inicia save de audit de busqueda de lecturas históricas.")
        AuditService.log_event(
            db=db,
            user_id=user.id,
            event_type="FIND_HISTORICAL_READINGS",
            details={
                "user_username": user.username,
                "email": user.email,
                "role": user.role,
                "sensor_id": sensor_id,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            }
        )
        logger.info("Audit de busqueda de lecturas históricas guardado exitosamente.")

        logger.info(f"Returning {len(transformed_readings)} transformed readings")
        return transformed_readings
    except Exception as e:
        logger.error(f"Error retrieving readings: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))