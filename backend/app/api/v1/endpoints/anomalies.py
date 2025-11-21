from fastapi import APIRouter, Query, Depends, HTTPException
from typing import Optional, List
from sqlalchemy.orm import Session, joinedload, selectinload # selectinload es bueno para relaciones to-one
from sqlalchemy import desc # Importar desc para ordenar
from app.db.session import get_db # Asegúrate que la ruta sea correcta
from app.models.reading_anomaly import ReadingAnomaly
from app.models.reading import Reading # Necesario para cargar la relación y el sensor
from app.models.sensor import Sensor # Necesario para cargar la relación del sensor
from app.schemas.reading_anomaly import ReadingAnomaly as ReadingAnomalySchema, ReadingAnomalyList # Tu esquema Pydantic
from datetime import datetime, timezone # Importar timezone
import logging

router = APIRouter()
logger = logging.getLogger(f"api.{__name__}") # Logger específico para este endpoint

@router.get("/", response_model=ReadingAnomalyList, summary="Obtener Anomalías Detectadas")
async def get_anomalies(
    sensor_id: Optional[str] = Query(None, description="Filtrar por ID de sensor específico"),
    start_date: Optional[str] = Query(None, description="Fecha inicio de la lectura original (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Fecha fin de la lectura original (YYYY-MM-DD)"),
    skip: int = Query(0, description="Número de registros a saltar (paginación)", ge=0),
    limit: int = Query(100, description="Número máximo de registros a devolver", ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """
    Obtiene una lista paginada de las detecciones de anomalías registradas,
    opcionalmente filtrada por sensor y/o rango de fechas de la lectura original.
    Incluye detalles de la lectura original y el nombre del sensor.
    """
    logger.info(f"GET /anomalies - Filtros: sensor_id={sensor_id}, start={start_date}, end={end_date}, skip={skip}, limit={limit}")
    try:
        # Query Base: Seleccionar de ReadingAnomaly y cargar relaciones necesarias
        query = db.query(ReadingAnomaly).options(
            # Cargar la relación 'reading' y, anidado, la relación 'sensor' de esa lectura
            selectinload(ReadingAnomaly.reading).selectinload(Reading.sensor)
        )

        # Aplicar filtros si se proporcionan
        # Necesitamos hacer JOIN a Reading si filtramos por campos de Reading
        needs_join = False
        if sensor_id: needs_join = True
        if start_date: needs_join = True
        if end_date: needs_join = True

        if needs_join:
            query = query.join(ReadingAnomaly.reading) # JOIN explícito

        if sensor_id:
            query = query.filter(Reading.sensor_id == sensor_id)
        if start_date:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d').replace(hour=0, minute=0, second=0, tzinfo=timezone.utc)
                query = query.filter(Reading.timestamp >= start_dt)
            except ValueError:
                 raise HTTPException(status_code=400, detail="Formato de fecha inválido para start_date. Usa YYYY-MM-DD.")
        if end_date:
            try:
                end_dt = datetime.strptime(end_date, '%Y-%m-%d').replace(hour=23, minute=59, second=59, microsecond=999999, tzinfo=timezone.utc)
                query = query.filter(Reading.timestamp <= end_dt)
            except ValueError:
                 raise HTTPException(status_code=400, detail="Formato de fecha inválido para end_date. Usa YYYY-MM-DD.")

        # Contar total DESPUÉS de aplicar filtros
        total = query.count()
        logger.info(f"Total de anomalías encontradas (post-filtro): {total}")

        # --- >>> CORRECCIÓN: Ordenar por campo de ReadingAnomaly <<< ---
        # Ordenar por cuándo se detectó la anomalía (más recientes primero)
        anomalies_db = query.order_by(desc(ReadingAnomaly.prediction_timestamp)).offset(skip).limit(limit).all()
        # ----------------------------------------------------------

        # --- Transformación y Poblado de Campos Relacionados ---
        # Pydantic V2 con from_attributes debería intentar mapear automáticamente.
        # Este bucle asegura que los campos relacionados se añadan explícitamente
        # al diccionario antes de re-validar con el schema para la respuesta.
        results = []
        for anomaly in anomalies_db:
             # Validación inicial/mapeo base desde el objeto SQLAlchemy
             schema_instance = ReadingAnomalySchema.model_validate(anomaly)
             # Convertir a diccionario para poder añadir/modificar campos relacionados
             anomaly_dict = schema_instance.model_dump()

             # Poblar campos desde las relaciones cargadas (si existen)
             if anomaly.reading:
                  anomaly_dict['reading_timestamp'] = anomaly.reading.timestamp
                  anomaly_dict['reading_value'] = anomaly.reading.value
                  # sensor_id ya está implícito si filtramos, pero añadirlo puede ser útil
                  # anomaly_dict['sensor_id'] = anomaly.reading.sensor_id
                  if anomaly.reading.sensor:
                       anomaly_dict['sensor_name'] = anomaly.reading.sensor.name
                  else:
                       anomaly_dict['sensor_name'] = None # O un valor por defecto
             else: # Si la relación reading no se cargó o es None
                  anomaly_dict['reading_timestamp'] = None
                  anomaly_dict['reading_value'] = None
                  anomaly_dict['sensor_name'] = None

             # Opcional: Re-validar el diccionario completo con Pydantic antes de añadirlo
             # Esto asegura que la estructura final es correcta según el schema
             # results.append(ReadingAnomalySchema(**anomaly_dict))
             # O simplemente añadir el diccionario si confías en el mapeo inicial y la adición
             results.append(anomaly_dict)


        logger.info(f"Devolviendo {len(results)} anomalías para la página (skip={skip}, limit={limit}).")
        # Devolver en el formato esperado por ReadingAnomalyList
        return {"anomalies": results, "total": total}

    except HTTPException:
         raise # Re-lanzar excepciones HTTP para que FastAPI las maneje
    except Exception as e:
        logger.error(f"Error inesperado en get_anomalies: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor al obtener anomalías.")
