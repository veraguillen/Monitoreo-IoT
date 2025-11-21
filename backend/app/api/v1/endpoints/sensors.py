from app.services.sensors_service import ArgosSystem
from app.models.reading import Reading
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import random
from typing import Dict, List, Tuple
from datetime import datetime, timezone
from app.db.session import get_db
from fastapi import Query

router = APIRouter(prefix="/sensors")
logging.info("APIRouter inicializado.")

# Constantes
KNOWN_SENSORS = {
    "COMPRESOR_1": {
        "SUCCION": ["112599.0.198405", "112599.0.197737"],
        "CONSUMO_AMPS": ["112599.0.198406", "112599.0.198398"],
        "VELOCIDAD": ["112599.0.200746", "112599.0.199101"]
    },
    # ... (otros sensores)
}

DESIRED_SENSORS = [
    sensor_id
    for param in ["SUCCION", "CONSUMO_AMPS", "VELOCIDAD"]
    for sensor_id in KNOWN_SENSORS["COMPRESOR_1"][param]
]

def get_live_dashboards(db: Session, only_db: bool = False) -> Tuple[Dict, int]:
    """
    Obtiene datos en vivo y/o históricos filtrados para COMPRESOR_1.
    Si only_db=True, evita consultar la API de Netbiter (no consume tokens).
    """
    system = ArgosSystem(
        db=db,
        system_id="0003011FA5420",
        access_key="DFEOEEDCFD12D778A02EC05D2F325072"
    )

    def get_sensor_status(value: float, min_value: float, max_value: float) -> str:
        if value < min_value:
            return "critical"
        elif value > max_value:
            return "warning"
        return "normal"

    live_data = {}
    if not only_db:
        try:
            live_data = system.fetch_live_data() or {}
            logging.info(f"Datos obtenidos de la API: {live_data}")
        except Exception as e:
            logging.error(f"Error al obtener datos de la API: {str(e)}")

    # Filtrado inicial
    filtered_live_data = {
        k: v for k, v in live_data.items()
        if k in DESIRED_SENSORS and v is not None
    }

    if not filtered_live_data:
        logging.warning("Consultando base de datos...")
        filtered_live_data = {}
        for sensor_id in DESIRED_SENSORS:
            latest_reading = db.query(Reading).filter(
                Reading.sensor_id == sensor_id
            ).order_by(Reading.timestamp.desc()).first()

            if latest_reading:
                historical_readings = db.query(Reading).filter(
                    Reading.sensor_id == sensor_id
                ).order_by(Reading.timestamp.desc()).limit(24).all()

                device_meta = next(
                    ((device, param)
                     for device, params in KNOWN_SENSORS.items()
                     for param, ids in params.items()
                     if sensor_id in ids),
                    ("Desconocido", "Desconocido")
                )

                filtered_live_data[sensor_id] = {
                    "sensor_id": sensor_id,
                    "name": f"{device_meta[0]} - {device_meta[1]}",
                    "value": float(latest_reading.value),
                    "lastUpdate": latest_reading.timestamp.astimezone(timezone.utc).isoformat(),
                    "battery": random.randint(50, 100),
                    "signal": random.randint(50, 100),
                    "unit": system._get_unit_by_param(device_meta[1]),
                    "minValue": 0,
                    "maxValue": 100,
                    "historicalData": [
                        {
                            "time": reading.timestamp.astimezone(timezone.utc).isoformat(),
                            "value": float(reading.value),
                            "status": get_sensor_status(float(reading.value), 0, 100)
                        }
                        for reading in historical_readings
                    ]
                }

    if not filtered_live_data:
        return {"error": "No hay datos disponibles"}, 404

    parameters = []
    current_time = datetime.now(timezone.utc)

    for sensor_id, data in filtered_live_data.items():
        try:
            if "lastUpdate" not in data:
                data["lastUpdate"] = current_time.isoformat()

            last_update = (
                datetime.fromisoformat(data["lastUpdate"].replace("Z", "+00:00"))
                if isinstance(data["lastUpdate"], str)
                else data["lastUpdate"]
            )

            sensor_data = {
                **data,
                "status": get_sensor_status(
                    float(data.get("value", 0)),
                    float(data.get("minValue", 0)),
                    float(data.get("maxValue", 100))
                ),
                "age_seconds": int((current_time - last_update).total_seconds())
            }
            parameters.append(sensor_data)

        except Exception as e:
            logging.error(f"Error procesando sensor {sensor_id}: {str(e)}")

    return {"dashboards": [{
        "id": "live",
        "name": "Sensores COMPRESOR_1",
        "parameters": parameters
    }]}, 200


@router.get("/", response_model=List[Dict])
async def get_sensors(
    db: Session = Depends(get_db),
    only_db: bool = Query(False, alias="only_db")
):
    """
    Endpoint final para frontend. Usa datos de la API o solo de la base según `only_db`.
    """
    try:
        data, status_code = get_live_dashboards(db, only_db=only_db)

        if status_code != 200:
            raise HTTPException(
                status_code=status_code,
                detail=data.get("error", "Error desconocido")
            )

        if not data.get("dashboards"):
            return []

        return data["dashboards"][0]["parameters"]

    except HTTPException as e:
        raise e
    except Exception as e:
        logging.error(f"Error crítico: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")



# from app.services.sensors_service import ArgosSystem
# from app.models.reading import Reading
# import logging
# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# import random
# from typing import Dict, List, Tuple
# from datetime import datetime, timezone
# from app.db.session import get_db

# router = APIRouter(prefix="/sensors")
# logging.info("APIRouter inicializado.")

# # Constantes
# KNOWN_SENSORS = {
#     "COMPRESOR_1": {
#         "SUCCION": ["112599.0.198405", "112599.0.197737"],
#         "CONSUMO_AMPS": ["112599.0.198406", "112599.0.198398"],
#         "VELOCIDAD": ["112599.0.200746", "112599.0.199101"]
#     },
#     # ... (otros sensores)
# }

# DESIRED_SENSORS = [
#     sensor_id
#     for param in ["SUCCION", "CONSUMO_AMPS", "VELOCIDAD"]
#     for sensor_id in KNOWN_SENSORS["COMPRESOR_1"][param]
# ]

# def get_live_dashboards(db: Session) -> Tuple[Dict, int]:
#     """
#     Obtiene datos en vivo y históricos filtrados para COMPRESOR_1
#     """
#     system = ArgosSystem(
#         db=db,
#         system_id="0003011FA5420",
#         access_key="DFEOEEDCFD12D778A02EC05D2F325072"
#     )
    
#     def get_sensor_status(value: float, min_value: float, max_value: float) -> str:
#         """
#         Determina el estado del sensor basado en su valor y límites.
#         """
#         if value < min_value:
#             return "critical"
#         elif value > max_value:
#             return "warning"
#         return "normal"
    
#     try:
#         live_data = system.fetch_live_data() or {}
#         logging.info(f"Datos obtenidos de la API: {live_data}")
#     except Exception as e:
#         logging.error(f"Error al obtener datos de la API: {str(e)}")
#         live_data = {}

#     # Filtrado inicial de datos de API
#     filtered_live_data = {
#         k: v for k, v in live_data.items() 
#         if k in DESIRED_SENSORS and v is not None
#     }

#     if not filtered_live_data:
#         logging.warning("Consultando base de datos...")
#         filtered_live_data = {}
#         for sensor_id in DESIRED_SENSORS:
#             # Obtener el último reading para los datos actuales
#             latest_reading = db.query(Reading).filter(
#                 Reading.sensor_id == sensor_id
#             ).order_by(Reading.timestamp.desc()).first()
            
#             if latest_reading:
#                 # Obtener los últimos 24 readings para los datos históricos
#                 historical_readings = db.query(Reading).filter(
#                     Reading.sensor_id == sensor_id
#                 ).order_by(Reading.timestamp.desc()).limit(24).all()
                
#                 # Extracción de metadatos
#                 device_meta = next(
#                     ( (device, param) 
#                     for device, params in KNOWN_SENSORS.items()
#                     for param, ids in params.items()
#                     if sensor_id in ids ),
#                     ("Desconocido", "Desconocido")
#                 )
                
#                 # Verificar si ya existe este sensor en filtered_live_data
#                 if sensor_id in filtered_live_data:
#                     current_data = filtered_live_data[sensor_id]
#                     if "historicalData" not in current_data:
#                         current_data["historicalData"] = []
                    
#                     # Añadir valor actual a historicalData
#                     current_data["historicalData"].append({
#                         "time": current_data["lastUpdate"],
#                         "value": float(current_data["value"]),
#                         "status": get_sensor_status(
#                             float(current_data["value"]),
#                             float(current_data.get("minValue", 0)),
#                             float(current_data.get("maxValue", 100))
#                         )
#                     })

#                     existing_historical_data = current_data.get("historicalData", [])
#                 else:
#                     existing_historical_data = []
                
#                 # Actualizar con nuevos datos
#                 filtered_live_data[sensor_id] = {
#                     "sensor_id": sensor_id,
#                     "name": f"{device_meta[0]} - {device_meta[1]}",
#                     "value": float(latest_reading.value),
#                     "lastUpdate": latest_reading.timestamp.astimezone(timezone.utc).isoformat(),
#                     "battery": random.randint(50, 100),
#                     "signal": random.randint(50, 100),
#                     "unit": system._get_unit_by_param(device_meta[1]),
#                     "minValue": 0,
#                     "maxValue": 100,
#                     "historicalData": existing_historical_data + [
#                         {
#                             "time": reading.timestamp.astimezone(timezone.utc).isoformat(),
#                             "value": float(reading.value),
#                             "status": get_sensor_status(
#                                 float(reading.value),
#                                 0,
#                                 100
#                             )
#                         }
#                         for reading in historical_readings
#                     ]
#                 }

#     if not filtered_live_data:
#         return {"error": "No hay datos disponibles"}, 404

#     parameters = []
#     current_time = datetime.now(timezone.utc)
    
#     for sensor_id, data in filtered_live_data.items():
#         try:
#             if "lastUpdate" not in data:
#                 logging.warning(f"Sensor {sensor_id} no tiene lastUpdate, usando timestamp actual")
#                 data["lastUpdate"] = current_time.isoformat()
                
#             # Convertir lastUpdate a datetime
#             if isinstance(data["lastUpdate"], str):
#                 last_update = datetime.fromisoformat(data["lastUpdate"].replace("Z", "+00:00"))
#             else:
#                 last_update = data["lastUpdate"]

#             sensor_data = {
#                 **data,
#                 "status": get_sensor_status(
#                     float(data.get("value", 0)),
#                     float(data.get("minValue", 0)),
#                     float(data.get("maxValue", 100))
#                 ),
#                 "age_seconds": int((current_time - last_update).total_seconds())
#             }
#             parameters.append(sensor_data)
            
#         except Exception as e:
#             logging.error(f"Error procesando sensor {sensor_id}: {str(e)}")
#             continue

#     return {"dashboards": [{
#         "id": "live",
#         "name": "Sensores COMPRESOR_1",
#         "parameters": parameters
#     }]}, 200

# @router.get("/", response_model=List[Dict])
# async def get_sensors(db: Session = Depends(get_db)):
#     """
#     Endpoint final para frontend
#     """
#     try:
#         data, status_code = get_live_dashboards(db)
        
#         if status_code != 200:
#             raise HTTPException(
#                 status_code=status_code,
#                 detail=data.get("error", "Error desconocido")
#             )
            
#         if not data.get("dashboards"):
#             return []
            
#         return data["dashboards"][0]["parameters"]
        
#     except HTTPException as e:
#         raise e
#     except Exception as e:
#         logging.error(f"Error crítico: {str(e)}", exc_info=True)
#         raise HTTPException(
#             status_code=500,
#             detail="Error interno del servidor"
#         )
    
# from app.services.sensors_service import ArgosSystem
# from app.models.reading import Reading
# import logging
# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# import random
# from typing import Dict, List, Tuple
# from datetime import datetime, timezone
# from app.db.session import get_db

# router = APIRouter(prefix="/sensors")
# logging.info("APIRouter inicializado.")

# # Constantes
# KNOWN_SENSORS = {
#     "COMPRESOR_1": {
#         "SUCCION": ["112599.0.198405", "112599.0.197737"],
#         "CONSUMO_AMPS": ["112599.0.198406", "112599.0.198398"],
#         "VELOCIDAD": ["112599.0.200746", "112599.0.199101"]
#     },
#     # ... (otros sensores)
# }

# DESIRED_SENSORS = [
#     sensor_id
#     for param in ["SUCCION", "CONSUMO_AMPS", "VELOCIDAD"]
#     for sensor_id in KNOWN_SENSORS["COMPRESOR_1"][param]
# ]

# def get_live_dashboards(db: Session) -> Tuple[Dict, int]:
#     """
#     Obtiene datos en vivo y históricos filtrados para COMPRESOR_1
#     """
#     system = ArgosSystem(
#         db=db,
#         system_id="0003011FA5420",
#         access_key="DFEOEEDCFD12D778A02EC05D2F325072"
#     )
    
#     def get_sensor_status(value: float, min_value: float, max_value: float) -> str:
#         """
#         Determina el estado del sensor basado en su valor y límites.
#         """
#         if value < min_value:
#             return "critical"
#         elif value > max_value:
#             return "warning"
#         return "normal"
    
#     try:
#         live_data = system.fetch_live_data() or {}
#     except Exception as e:
#         logging.error(f"Error al obtener datos de la API: {str(e)}")
#         live_data = {}

#     # Filtrado inicial de datos de API
#     filtered_live_data = {
#         k: v for k, v in live_data.items() 
#         if k in DESIRED_SENSORS and v is not None
#     }

#     if not filtered_live_data:
#         logging.warning("Consultando base de datos...")
#         filtered_live_data = {}
#         for sensor_id in DESIRED_SENSORS:
#             # Obtener el último reading para los datos actuales
#             latest_reading = db.query(Reading).filter(
#                 Reading.sensor_id == sensor_id
#             ).order_by(Reading.timestamp.desc()).first()
            
#             if latest_reading:
#                 # Obtener los últimos 24 readings para los datos históricos
#                 historical_readings = db.query(Reading).filter(
#                     Reading.sensor_id == sensor_id
#                 ).order_by(Reading.timestamp.asc()).limit(24).all()
                
#                 # Extracción de metadatos
#                 device_meta = next(
#                     ( (device, param) 
#                     for device, params in KNOWN_SENSORS.items()
#                     for param, ids in params.items()
#                     if sensor_id in ids ),
#                     ("Desconocido", "Desconocido")
#                 )
                
#                 filtered_live_data[sensor_id] = {
#                     "sensor_id": sensor_id,
#                     "name": f"{device_meta[0]} - {device_meta[1]}",
#                     "value": float(latest_reading.value),
#                     "lastUpdate": latest_reading.timestamp.astimezone(timezone.utc).isoformat(),
#                     "battery": random.randint(50, 100),
#                     "signal": random.randint(50, 100),
#                     "unit": system._get_unit_by_param(device_meta[1]),
#                     "minValue": 0,
#                     "maxValue": 100,
#                     "historicalData": [
#                         {
#                             "time": reading.timestamp.astimezone(timezone.utc).isoformat(),
#                             "value": float(reading.value),
#                             "status": get_sensor_status(
#                                 float(reading.value),
#                                 0,
#                                 100
#                             )
#                         }
#                         for reading in historical_readings
#                     ]
#                 }

#     if not filtered_live_data:
#         return {"error": "No hay datos disponibles"}, 404

#     # Procesamiento final
#     parameters = []
#     current_time = datetime.now(timezone.utc)
    
#     for sensor_id, data in filtered_live_data.items():
#         last_update = datetime.fromisoformat(data["lastUpdate"].replace("Z", "")).replace(tzinfo=timezone.utc)
#         parameters.append({
#             **data,
#             "status": get_sensor_status(
#                 float(data["value"]),
#                 float(data.get("minValue", 0)),
#                 float(data.get("maxValue", 0))
#             ),
#             "age_seconds": int((current_time - last_update).total_seconds())
#         })

#     return {"dashboards": [{
#         "id": "live",
#         "name": "Sensores COMPRESOR_1",
#         "parameters": parameters
#     }]}, 200

# @router.get("/", response_model=List[Dict])
# async def get_sensors(db: Session = Depends(get_db)):
#     """
#     Endpoint final para frontend
#     """
#     try:
#         data, status_code = get_live_dashboards(db)
        
#         if status_code != 200:
#             raise HTTPException(
#                 status_code=status_code,
#                 detail=data.get("error", "Error desconocido")
#             )
            
#         if not data.get("dashboards"):
#             return []
            
#         return data["dashboards"][0]["parameters"]
        
#     except HTTPException as e:
#         raise e
#     except Exception as e:
#         logging.error(f"Error crítico: {str(e)}", exc_info=True)
#         raise HTTPException(
#             status_code=500,
#             detail="Error interno del servidor"
#         )