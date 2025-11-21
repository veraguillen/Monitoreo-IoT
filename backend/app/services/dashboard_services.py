import logging
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Depends
from typing import Dict, Tuple, List
import uuid
from datetime import datetime, timezone, timedelta
from app.models.alarm_config import AlarmConfig
from app.schemas.alarm import AlarmCreate
from app.services.sensors_service import ArgosSystem, KNOWN_SENSORS as VALID_SENSOR_IDS  # Importa ArgosSystem y las constantes
from app.models.reading import Reading  # Importa el modelo Reading
from app.models.alarm_event import AlarmEvent
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')




TEMPERATURE_SENSORS = {
    "CAMARA_1": {
        "TEMP_AIRE": ["112598.0.198384", "112598.0.198381"]
    },
    "CAMARA_2": {
        "TEMP_AIRE": ["113104.0.198385"]
    },
    "CAMARA_3": {
        "TEMP_AIRE": ["113105.0.198386"]
    }
}

VALID_TEMPERATURE_SENSOR_IDS = [
    sensor_id
    for device in TEMPERATURE_SENSORS.values()
    for param_sensors in device.values()
    for sensor_id in param_sensors
]


class DashboardService:
    def __init__(self, db: Session):
        self.db = db
        self.argos_system = ArgosSystem(db=db)


    async def _get_sensor_limits(self, sensor_id: str) -> Dict[str, float]:
        """Obtener los límites específicos para un sensor."""
        if "TEMP" in sensor_id.upper():
            return {
                "minValue": -20,
                "maxValue": 5
            }
        elif "COMPRESOR" in sensor_id.upper():
            return {
                "minValue": 0,
                "maxValue": 100
            }
        elif "CONSUMO" in sensor_id.upper():
            return {
                "minValue": 0,
                "maxValue": 100
            }
        elif "VELOCIDAD" in sensor_id.upper():
            return {
                "minValue": 0,
                "maxValue": 100
            }

    async def create_alarm(self, alarm_create: AlarmCreate) -> Tuple[Dict, int]:
        try:
            alarm_id = str(uuid.uuid4())
            db_alarm = AlarmConfig(
                id=alarm_id,
                system_id=alarm_create.system_id,
                sensor_id=alarm_create.sensor_id,
                min_threshold=alarm_create.min_threshold,
                max_threshold=alarm_create.max_threshold,
                severity=alarm_create.severity,
                is_active=alarm_create.is_active,
                alarm_class=alarm_create.alarm_class
            )
            self.db.add(db_alarm)
            self.db.commit()
            self.db.refresh(db_alarm)

            # Obtiene el valor actual del sensor
            live_data = self.argos_system.fetch_live_data()
            current_value = live_data.get(alarm_create.sensor_id)
            if current_value is not None:
                if (alarm_create.min_threshold is not None and current_value < alarm_create.min_threshold) or \
                (alarm_create.max_threshold is not None and current_value > alarm_create.max_threshold):
                    # Crea un evento de alarma
                    event_id = str(uuid.uuid4())
                    db_event = AlarmEvent(
                        id=event_id,
                        alarm_id=alarm_id,
                        value=current_value,
                        timestamp=datetime.now(timezone.utc)
                    )
                    self.db.add(db_event)
                    self.db.commit()
                    logging.info(f"Alarma {alarm_id} activada inmediatamente al crearse: valor {current_value}")

            return {"message": "Alarma creada exitosamente", "alarm_id": alarm_id}, 200
        except Exception as e:
            logging.exception("Error al crear la alarma.")
            self.db.rollback()
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error inesperado al crear la alarma")


    async def check_and_record_alarms(self, live_data: Dict[str, float]):
        alarms = self.db.query(AlarmConfig).filter(AlarmConfig.is_active == True).all()
        for alarm in alarms:
            sensor_id = alarm.sensor_id
            current_value = live_data.get(sensor_id)
            if current_value is not None:
                if (alarm.min_threshold is not None and current_value < alarm.min_threshold) or \
                   (alarm.max_threshold is not None and current_value > alarm.max_threshold):
                    event_id = str(uuid.uuid4())
                    db_event = AlarmEvent(
                        id=event_id,
                        alarm_id=alarm.id,
                        value=current_value
                    )
                    self.db.add(db_event)
                    self.db.commit()
                    logging.info(f"Alarma {alarm.id} activada: valor {current_value}")

    async def get_alarms(self) -> Tuple[List[Dict], int]:
        try:
            live_data = self.argos_system.fetch_live_data()
            await self.check_and_record_alarms(live_data)
            alarms = self.db.query(AlarmConfig).filter(AlarmConfig.is_active == True).all()
            alarm_data = []
            for alarm in alarms:
                sensor_data = live_data.get(alarm.sensor_id)
                if sensor_data is None:
                    value = "N/A"
                    status = "UNKNOWN"
                else:
                    value = sensor_data["value"]
                    if alarm.min_threshold is not None and value < alarm.min_threshold:
                        status = "TRIGGERED"
                    elif alarm.max_threshold is not None and value > alarm.max_threshold:
                        status = "TRIGGERED"
                    else:
                        status = "NORMAL"
                alarm_data.append({
                    "id": alarm.id,
                    "sensor_id": alarm.sensor_id,
                    "severity": alarm.severity,
                    "status": status,
                    "value": value
                })
            logging.info(f"Alarmas obtenidas: {len(alarm_data)}")
            return alarm_data, 200
        except Exception as e:
            logging.exception("Error al obtener el dashboard de alarmas.")
            self.db.rollback()
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error inesperado al obtener el dashboard de alarmas")

    async def get_dashboards(self) -> Tuple[Dict, int]:
        logging.info("get_dashboards(): Iniciando la obtención de datos del dashboard general")
        system = ArgosSystem(db=self.db)
        
        try:
            live_data = system.fetch_live_data()
            if not live_data or all(value is None for value in live_data.values()):
                logging.warning("get_dashboards(): No se obtuvieron datos en vivo de la API, consultando la base de datos")
                live_data = {}
                for sensor_id in TEMPERATURE_SENSORS:
                    latest_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc()).first()
                    if latest_reading:
                        sensor_info = system.get_sensor_info(sensor_id)
                        metrics = system._get_random_metrics()
                        limits = system._get_sensor_limits(sensor_id)
                        value = float(latest_reading.value)
                        status = "warning" if value < limits["minValue"] or value > limits["maxValue"] else "normal"
                        live_data[sensor_id] = {
                            "sensor_id": sensor_id,
                            "name": sensor_info["parameter"],
                            "value": value,
                            "status": status,
                            "battery": metrics["battery"],
                            "signal": metrics["signal"],
                            "lastUpdate": latest_reading.timestamp.isoformat(),
                            "minValue": limits["minValue"],
                            "maxValue": limits["maxValue"],
                            "unit": system._get_unit_by_param(sensor_info["parameter"])
                        }
            
            parameters = []
            for device_name, parameters_data in TEMPERATURE_SENSORS.items():
                for param_name, sensor_ids in parameters_data.items():
                    for sensor_id in sensor_ids:
                        sensor_data = live_data.get(sensor_id)
                        if sensor_data:
                            parameters.append({
                                "sensor_id": sensor_id,
                                "name": f"{device_name} - {param_name}",
                                "value": sensor_data["value"],
                                "status": sensor_data["status"],
                                "battery": sensor_data["battery"],
                                "signal": sensor_data["signal"],
                                "lastUpdate": sensor_data["lastUpdate"],
                                "minValue": sensor_data["minValue"],
                                "maxValue": sensor_data["maxValue"],
                                "unit": sensor_data["unit"]
                            })
            
            if not parameters:
                logging.warning("get_dashboards(): No se encontraron datos válidos")
                return {"error": "No se encontraron datos válidos"}, 404
            
            # Llama a check_and_record_alarms con live_data
            await self.check_and_record_alarms(live_data)
            
            return {
                "dashboards": [{
                    "id": "main",
                    "name": "Dashboard Principal",
                    "parameters": parameters
                }]
            }, 200
        except Exception as e:
            logging.error(f"get_dashboards(): Error inesperado: {str(e)}")
            return {"error": "Error interno del servidor"}, 500

    async def get_historical_dashboards(self, sensor_id: str = None, start_date: str = None, end_date: str = None) -> Tuple[Dict, int]:
        logging.info("get_historical_dashboards(): Iniciando la obtención de datos históricos")
        system = ArgosSystem(db=self.db)    
        try:
            historical_data = system.fetch_all_historical_data()
            if not historical_data:
                logging.error("get_historical_dashboards(): No se pudieron obtener datos históricos")
                return {"error": "No se pudieron obtener datos históricos"}, 500

            processed_data = []
            # Si sensor_id está especificado, filtra solo ese sensor; si no, usa todos
            sensor_ids_to_process = [sensor_id] if sensor_id else VALID_TEMPERATURE_SENSOR_IDS

            for sid in sensor_ids_to_process:
                sensor_info = system.get_sensor_info(sid)
                if not sensor_info:
                    continue
                    
                sensor_data = historical_data.get(sid, [])
                # Filtra por fechas si se proporcionan start_date o end_date
                if start_date or end_date:
                    sensor_data = [
                        entry for entry in sensor_data
                        if (not start_date or entry["time"] >= start_date) and
                        (not end_date or entry["time"] <= end_date)
                    ]
                    
                if sensor_data:
                    metrics = system._get_random_metrics()
                    limits = system._get_sensor_limits(sid)
                    
                    latest = sensor_data[0] if sensor_data else None
                    
                    processed_data.append({
                        "sensor_id": sid,
                        "name": sensor_info["parameter"],
                        "current_value": float(latest["value"]) if latest else 0.0,
                        "status": latest["status"] if latest else "normal",
                        "battery": metrics["battery"],
                        "signal": metrics["signal"],
                        "unit": system._get_unit_by_param(sensor_info["parameter"]),
                        "lastUpdate": latest["time"] if latest else None,
                        "minValue": limits["minValue"],
                        "maxValue": limits["maxValue"],
                        "historicalData": sensor_data
                    })
                    logging.info(f"Datos históricos procesados para {sensor_info['device']} - {sensor_info['parameter']}")

            return {"data": processed_data}, 200
        
        except Exception as e:
            logging.error(f"get_historical_dashboards(): Error inesperado: {str(e)}")
            return {"error": "Error interno del servidor"}, 500



    async def get_temperature_dashboard(self) -> Tuple[Dict, int]:
            """
            Obtener datos específicos de temperatura usando datos en vivo o de la base de datos, incluyendo datos históricos.
            Returns:
                tuple: (dict con los datos o mensaje de error, código de estado HTTP)
            """
            logging.info("get_temperature_dashboard(): Iniciando la obtención de datos de temperatura")
            system = ArgosSystem(db=self.db)

            try:
                live_data = system.fetch_live_data() or {}
                filtered_live_data = {
                    k: v for k, v in live_data.items()
                    if k in VALID_TEMPERATURE_SENSOR_IDS and v is not None
                }

                if not filtered_live_data:
                    logging.warning("get_temperature_dashboard(): No se obtuvieron datos en vivo, consultando la base de datos")
                    filtered_live_data = {}
                    temp_sensor_ids = VALID_TEMPERATURE_SENSOR_IDS

                    for sensor_id in temp_sensor_ids:
                        # Obtener la última lectura
                        latest_reading = self.db.query(Reading).filter(
                            Reading.sensor_id == sensor_id
                        ).order_by(Reading.timestamp.desc()).first()

                        # Obtener las últimas 24 lecturas históricas
                        historical_readings = self.db.query(Reading).filter(
                            Reading.sensor_id == sensor_id
                        ).order_by(Reading.timestamp.desc()).limit(24).all()

                        if latest_reading:
                            sensor_info = system.get_sensor_info(sensor_id)
                            metrics = system._get_random_metrics()
                            limits = system._get_sensor_limits(sensor_id)
                            value = float(latest_reading.value)
                            status = "warning" if value < limits["minValue"] or value > limits["maxValue"] else "normal"

                            # Preparar datos históricos
                            historical_data = [
                                {
                                    "time": reading.timestamp.astimezone(timezone.utc).isoformat(),
                                    "value": float(reading.value),
                                    "status": "warning" if float(reading.value) < limits["minValue"] or float(reading.value) > limits["maxValue"] else "normal"
                                }
                                for reading in historical_readings
                            ]

                            filtered_live_data[sensor_id] = {
                                "sensor_id": sensor_id,
                                "name": sensor_info["parameter"],
                                "value": value,
                                "status": status,
                                "battery": metrics["battery"],
                                "signal": metrics["signal"],
                                "lastUpdate": latest_reading.timestamp.astimezone(timezone.utc).isoformat(),
                                "minValue": limits["minValue"],
                                "maxValue": limits["maxValue"],
                                "unit": system._get_unit_by_param(sensor_info["parameter"]),
                                "historicalData": historical_data
                            }

                parameters = []
                for device_name, parameters_data in TEMPERATURE_SENSORS.items():
                    if "TEMP_AIRE" in parameters_data:
                        for sensor_id in parameters_data["TEMP_AIRE"]:
                            sensor_data = filtered_live_data.get(sensor_id)
                            if sensor_data:
                                parameters.append({
                                    "sensor_id": sensor_id,
                                    "name": f"{device_name} - TEMP_AIRE",
                                    "value": sensor_data["value"],
                                    "status": sensor_data["status"],
                                    "battery": sensor_data["battery"],
                                    "signal": sensor_data["signal"],
                                    "lastUpdate": sensor_data["lastUpdate"],
                                    "minValue": sensor_data["minValue"],
                                    "maxValue": sensor_data["maxValue"],
                                    "unit": sensor_data["unit"],
                                    "historicalData": sensor_data.get("historicalData", [])
                                })

                if not parameters:
                    logging.warning("get_temperature_dashboard(): No se encontraron datos de temperatura")
                    return {"error": "No se encontraron datos de temperatura"}, 404

                return {
                    "dashboards": [{
                        "id": "temperature",
                        "name": "Dashboard de Temperatura",
                        "parameters": parameters
                    }]
                }, 200
            
            except Exception as e:
                logging.error(f"get_temperature_dashboard(): Error inesperado: {str(e)}")
                return {"error": "Error interno del servidor"}, 500



    async def get_database_statistics(self) -> Tuple[Dict, int]:
        """Obtener estadísticas de los datos almacenados en la base de datos"""
        logging.info("get_database_statistics(): Iniciando la obtención de estadísticas")
        system = ArgosSystem(db=self.db)
        
        try:
            stats = system.get_database_stats()
            if not stats:
                logging.error("get_database_statistics(): No se pudieron obtener estadísticas")
                return {"error": "No se pudieron obtener estadísticas"}, 500

            device_stats = {}
            total_readings = 0
            
            for sensor_id, sensor_stats in stats.items():
                device_name = sensor_stats["device"]
                if device_name not in device_stats:
                    device_stats[device_name] = {
                        "total_readings": 0,
                        "parameters": {}
                    }
                
                param_name = sensor_stats["parameter"]
                device_stats[device_name]["parameters"][param_name] = {
                    "sensor_id": sensor_id,
                    "readings": sensor_stats["total_readings"],
                    "first_reading": sensor_stats["first_reading_time"],
                    "last_reading": sensor_stats["last_reading_time"],
                    "last_value": sensor_stats["last_value"]
                }
                
                device_stats[device_name]["total_readings"] += sensor_stats["total_readings"]
                total_readings += sensor_stats["total_readings"]
            
            summary = {
                "total_readings": total_readings,
                "devices": device_stats
            }
            
            logging.info(f"get_database_statistics(): Total de lecturas encontradas: {total_readings}")
            return {"statistics": summary}, 200
        
        except Exception as e:
            logging.error(f"get_database_statistics(): Error inesperado: {str(e)}")
            return {"error": "Error interno del servidor"}, 500

    def _get_unit_by_param(self, param_name: str) -> str:
        """Obtener la unidad de medida basada en el nombre del parámetro"""
        unit_map = {
            "SUCCION": "PSI",
            "CONSUMO_AMPS": "AMPS",
            "VELOCIDAD": "HZ",
            "TEMP_AIRE": "°C"
        }
        return unit_map.get(param_name, "")



    async def get_live_data_dashboard(self) -> Tuple[Dict, int]:
        system = ArgosSystem(db=self.db)
        live_data = system.fetch_live_data()
        
        if not live_data or not any(live_data.values()):
            logging.warning("Consultando base de datos...")
            live_data = {}
            for sensor_id in VALID_SENSOR_IDS:
                latest_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc()).first()
                if latest_reading:
                    sensor_info = system.get_sensor_info(sensor_id)
                    metrics = system._get_random_metrics()
                    limits = system._get_sensor_limits(sensor_id)
                    value = float(latest_reading.value)
                    status = "warning" if not (limits["minValue"] <= value <= limits["maxValue"]) else "normal"
                    last_update = latest_reading.timestamp.astimezone(timezone.utc)
                    live_data[sensor_id] = {
                        "sensor_id": sensor_id,
                        "name": sensor_info["parameter"],
                        "value": value,
                        "status": status,
                        "battery": metrics["battery"],
                        "signal": metrics["signal"],
                        "lastUpdate": last_update.isoformat(),
                        "minValue": limits["minValue"],
                        "maxValue": limits["maxValue"],
                        "unit": system._get_unit_by_param(sensor_info["parameter"])
                    }
        
        if not live_data:
            logging.error("Datos no disponibles")
            return {"error": "No hay datos disponibles"}, 500
        
        parameters = []
        current_time = datetime.now(timezone.utc)
        
        for sensor_id, data in live_data.items():
            if data:
                last_update = datetime.fromisoformat(data["lastUpdate"].replace("Z", "")).replace(tzinfo=timezone.utc)
                age_seconds = int((current_time - last_update).total_seconds())
                parameters.append({
                    **data,
                    "age_seconds": age_seconds,
                    "lastUpdate": last_update.isoformat()
                })
        
        # Llama a check_and_record_alarms con live_data
        await self.check_and_record_alarms(live_data)
        
        return {"dashboards": [{"id": "live", "name": "Live Dashboard", "parameters": parameters}]}, 200

import logging
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Depends
from typing import Dict, Tuple, List
import uuid
from datetime import datetime, timezone, timedelta
from app.models.alarm_config import AlarmConfig
from app.schemas.alarm import AlarmCreate
from app.services.sensors_service import ArgosSystem, KNOWN_SENSORS as VALID_SENSOR_IDS  # Importa ArgosSystem y las constantes
from app.models.reading import Reading  # Importa el modelo Reading
from app.models.alarm_event import AlarmEvent
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')




TEMPERATURE_SENSORS = {
    "CAMARA_1": {
        "TEMP_AIRE": ["112598.0.198384", "112598.0.198381"]
    },
    "CAMARA_2": {
        "TEMP_AIRE": ["113104.0.198385"]
    },
    "CAMARA_3": {
        "TEMP_AIRE": ["113105.0.198386"]
    }
}

VALID_TEMPERATURE_SENSOR_IDS = [
    sensor_id
    for device in TEMPERATURE_SENSORS.values()
    for param_sensors in device.values()
    for sensor_id in param_sensors
]


class DashboardService:
    def __init__(self, db: Session):
        self.db = db
        self.argos_system = ArgosSystem(db=db)


    async def _get_sensor_limits(self, sensor_id: str) -> Dict[str, float]:
        """Obtener los límites específicos para un sensor."""
        if "TEMP" in sensor_id.upper():
            return {
                "minValue": -20,
                "maxValue": 5
            }
        elif "COMPRESOR" in sensor_id.upper():
            return {
                "minValue": 0,
                "maxValue": 100
            }
        elif "CONSUMO" in sensor_id.upper():
            return {
                "minValue": 0,
                "maxValue": 100
            }
        elif "VELOCIDAD" in sensor_id.upper():
            return {
                "minValue": 0,
                "maxValue": 100
            }

    async def create_alarm(self, alarm_create: AlarmCreate) -> Tuple[Dict, int]:
        try:
            alarm_id = str(uuid.uuid4())
            db_alarm = AlarmConfig(
                id=alarm_id,
                system_id=alarm_create.system_id,
                sensor_id=alarm_create.sensor_id,
                min_threshold=alarm_create.min_threshold,
                max_threshold=alarm_create.max_threshold,
                severity=alarm_create.severity,
                is_active=alarm_create.is_active,
                alarm_class=alarm_create.alarm_class
            )
            self.db.add(db_alarm)
            self.db.commit()
            self.db.refresh(db_alarm)

            # Obtiene el valor actual del sensor
            live_data = self.argos_system.fetch_live_data()
            current_value = live_data.get(alarm_create.sensor_id)

            if current_value is not None:
                try:
                    # Handle both dict and direct value cases
                    if isinstance(current_value, dict):
                        current_value = current_value.get("value")

                    current_value = float(current_value)

                    if (alarm_create.min_threshold is not None and current_value < alarm_create.min_threshold) or \
                       (alarm_create.max_threshold is not None and current_value > alarm_create.max_threshold):
                        # Crea un evento de alarma
                        event_id = str(uuid.uuid4())
                        db_event = AlarmEvent(
                            id=event_id,
                            alarm_id=alarm_id,
                            value=current_value,
                            timestamp=datetime.now(timezone.utc)
                        )
                        self.db.add(db_event)
                        self.db.commit()
                        logging.info(f"Alarma {alarm_id} activada inmediatamente al crearse: valor {current_value}")

                except (ValueError, TypeError) as e:
                    logging.error(f"Error al procesar valor del sensor {alarm_create.sensor_id}: {str(e)}")

            return {"message": "Alarma creada exitosamente", "alarm_id": alarm_id}, 200

        except Exception as e:
            logging.exception("Error al crear la alarma.")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error inesperado al crear la alarma"
            )
    async def check_and_record_alarms(self, live_data: Dict[str, Dict]):
        alarms = self.db.query(AlarmConfig).filter(AlarmConfig.is_active == True).all()
        for alarm in alarms:
            sensor_id = alarm.sensor_id
            sensor_data = live_data.get(sensor_id)
            
            # Handle cases where live_data might be a direct value or a dict
            if sensor_data is not None:
                try:
                    # Get the value whether it's direct or in a dict
                    current_value = sensor_data.get("value") if isinstance(sensor_data, dict) else sensor_data
                    
                    # Convert to float if not already
                    if current_value is not None:
                        current_value = float(current_value)
                        
                        if (alarm.min_threshold is not None and current_value < alarm.min_threshold) or \
                           (alarm.max_threshold is not None and current_value > alarm.max_threshold):
                            event_id = str(uuid.uuid4())
                            db_event = AlarmEvent(
                                id=event_id,
                                alarm_id=alarm.id,
                                value=current_value,
                                timestamp=datetime.now(timezone.utc)
                            )
                            self.db.add(db_event)
                            self.db.commit()
                            logging.info(f"Alarma {alarm.id} activada: valor {current_value}")
                            
                except (ValueError, TypeError) as e:
                    logging.error(f"Error al procesar valor del sensor {sensor_id}: {str(e)}")
                    continue

    async def get_alarms(self) -> Tuple[List[Dict], int]:
        try:
            live_data = self.argos_system.fetch_live_data()
            await self.check_and_record_alarms(live_data)
            alarms = self.db.query(AlarmConfig).filter(AlarmConfig.is_active == True).all()
            alarm_data = []

            for alarm in alarms:
                sensor_data = live_data.get(alarm.sensor_id)
                if sensor_data is None:
                    value = "N/A"
                    status = "UNKNOWN"
                else:
                    try:
                        # Handle both dict and direct value cases
                        if isinstance(sensor_data, dict):
                            value = sensor_data.get("value")
                        else:
                            value = sensor_data

                        value = float(value) if value is not None else None

                        if value is None:
                            status = "UNKNOWN"
                        elif alarm.min_threshold is not None and value < alarm.min_threshold:
                            status = "TRIGGERED"
                        elif alarm.max_threshold is not None and value > alarm.max_threshold:
                            status = "TRIGGERED"
                        else:
                            status = "NORMAL"
                    except (ValueError, TypeError) as e:
                        logging.error(f"Error al procesar valor para alarma {alarm.id}: {str(e)}")
                        value = "ERROR"
                        status = "UNKNOWN"

                alarm_data.append({
                    "id": alarm.id,
                    "sensor_id": alarm.sensor_id,
                    "severity": alarm.severity,
                    "status": status,
                    "value": value
                })

            logging.info(f"Alarmas obtenidas: {len(alarm_data)}")
            return alarm_data, 200

        except Exception as e:
            logging.exception("Error al obtener el dashboard de alarmas.")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error inesperado al obtener el dashboard de alarmas"
            )
    async def get_dashboards(self) -> Tuple[Dict, int]:
        logging.info("get_dashboards(): Iniciando la obtención de datos del dashboard general")
        system = ArgosSystem(db=self.db)
        
        try:
            live_data = system.fetch_live_data()
            if not live_data or all(value is None for value in live_data.values()):
                logging.warning("get_dashboards(): No se obtuvieron datos en vivo de la API, consultando la base de datos")
                live_data = {}
                for sensor_id in TEMPERATURE_SENSORS:
                    latest_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc()).first()
                    if latest_reading:
                        sensor_info = system.get_sensor_info(sensor_id)
                        metrics = system._get_random_metrics()
                        limits = system._get_sensor_limits(sensor_id)
                        value = float(latest_reading.value)
                        status = "warning" if value < limits["minValue"] or value > limits["maxValue"] else "normal"
                        live_data[sensor_id] = {
                            "sensor_id": sensor_id,
                            "name": sensor_info["parameter"],
                            "value": value,
                            "status": status,
                            "battery": metrics["battery"],
                            "signal": metrics["signal"],
                            "lastUpdate": latest_reading.timestamp.isoformat(),
                            "minValue": limits["minValue"],
                            "maxValue": limits["maxValue"],
                            "unit": system._get_unit_by_param(sensor_info["parameter"])
                        }
            
            parameters = []
            for device_name, parameters_data in TEMPERATURE_SENSORS.items():
                for param_name, sensor_ids in parameters_data.items():
                    for sensor_id in sensor_ids:
                        sensor_data = live_data.get(sensor_id)
                        if sensor_data:
                            parameters.append({
                                "sensor_id": sensor_id,
                                "name": f"{device_name} - {param_name}",
                                "value": sensor_data["value"],
                                "status": sensor_data["status"],
                                "battery": sensor_data["battery"],
                                "signal": sensor_data["signal"],
                                "lastUpdate": sensor_data["lastUpdate"],
                                "minValue": sensor_data["minValue"],
                                "maxValue": sensor_data["maxValue"],
                                "unit": sensor_data["unit"]
                            })
            
            if not parameters:
                logging.warning("get_dashboards(): No se encontraron datos válidos")
                return {"error": "No se encontraron datos válidos"}, 404
            
          
            await self.check_and_record_alarms(live_data)
            
            return {
                "dashboards": [{
                    "id": "main",
                    "name": "Dashboard Principal",
                    "parameters": parameters
                }]
            }, 200
        except Exception as e:
            logging.error(f"get_dashboards(): Error inesperado: {str(e)}")
            return {"error": "Error interno del servidor"}, 500

    async def get_historical_dashboards(self, sensor_id: str = None, start_date: str = None, end_date: str = None) -> Tuple[Dict, int]:
        logging.info("get_historical_dashboards(): Iniciando la obtención de datos históricos")
        system = ArgosSystem(db=self.db)    
        try:
            historical_data = system.fetch_all_historical_data()
            if not historical_data:
                logging.error("get_historical_dashboards(): No se pudieron obtener datos históricos")
                return {"error": "No se pudieron obtener datos históricos"}, 500

            processed_data = []
        
            sensor_ids_to_process = [sensor_id] if sensor_id else VALID_TEMPERATURE_SENSOR_IDS

            for sid in sensor_ids_to_process:
                sensor_info = system.get_sensor_info(sid)
                if not sensor_info:
                    continue
                    
                sensor_data = historical_data.get(sid, [])
                # Filtra por fechas si se proporcionan start_date o end_date
                if start_date or end_date:
                    sensor_data = [
                        entry for entry in sensor_data
                        if (not start_date or entry["time"] >= start_date) and
                        (not end_date or entry["time"] <= end_date)
                    ]
                    
                if sensor_data:
                    metrics = system._get_random_metrics()
                    limits = system._get_sensor_limits(sid)
                    
                    latest = sensor_data[0] if sensor_data else None
                    
                    processed_data.append({
                        "sensor_id": sid,
                        "name": sensor_info["parameter"],
                        "current_value": float(latest["value"]) if latest else 0.0,
                        "status": latest["status"] if latest else "normal",
                        "battery": metrics["battery"],
                        "signal": metrics["signal"],
                        "unit": system._get_unit_by_param(sensor_info["parameter"]),
                        "lastUpdate": latest["time"] if latest else None,
                        "minValue": limits["minValue"],
                        "maxValue": limits["maxValue"],
                        "historicalData": sensor_data
                    })
                    logging.info(f"Datos históricos procesados para {sensor_info['device']} - {sensor_info['parameter']}")

            return {"data": processed_data}, 200
        
        except Exception as e:
            logging.error(f"get_historical_dashboards(): Error inesperado: {str(e)}")
            return {"error": "Error interno del servidor"}, 500

    async def get_temperature_dashboard(self) -> Tuple[Dict, int]:
        """
        Obtener datos específicos de temperatura usando datos en vivo o de la base de datos, incluyendo datos históricos.
        Returns:
            tuple: (dict con los datos o mensaje de error, código de estado HTTP)
        """
        logging.info("get_temperature_dashboard(): Iniciando la obtención de datos de temperatura")
        system = ArgosSystem(db=self.db)

        try:
            # Obtener datos en vivo
            live_data = system.fetch_live_data() or {}
            logging.info(f"Datos obtenidos de la API: {len(live_data)} sensores")
            
          
            filtered_live_data = {}
            for k, v in live_data.items():
                if k in VALID_TEMPERATURE_SENSOR_IDS and v is not None:
                    # CORRECCIÓN: Asegurarse de que v es un diccionario
                    if not isinstance(v, dict):
                        logging.warning(f"Sensor {k} tiene un valor no válido: {v}")
                        continue
                    filtered_live_data[k] = v

        
            if not filtered_live_data:
                logging.warning("get_temperature_dashboard(): No se obtuvieron datos en vivo, consultando la base de datos")
                filtered_live_data = {}
                temp_sensor_ids = VALID_TEMPERATURE_SENSOR_IDS

                for sensor_id in temp_sensor_ids:
                    # Obtener la última lectura
                    latest_reading = self.db.query(Reading).filter(
                        Reading.sensor_id == sensor_id
                    ).order_by(Reading.timestamp.desc()).first()

                    # Obtener las últimas 24 lecturas históricas
                    historical_readings = self.db.query(Reading).filter(
                        Reading.sensor_id == sensor_id
                    ).order_by(Reading.timestamp.desc()).limit(24).all()

                    if latest_reading:
                        sensor_info = system.get_sensor_info(sensor_id)
                        if not sensor_info:
                            logging.warning(f"No se encontró información para el sensor {sensor_id}")
                            continue
                            
                        metrics = system._get_random_metrics()
                        limits = system._get_sensor_limits(sensor_id)
                        value = float(latest_reading.value)
                        

                        status = "warning" if value < limits["minValue"] or value > limits["maxValue"] else "normal"

                        # Preparar datos históricos
                        historical_data = []
                        for reading in historical_readings:
                            reading_value = float(reading.value)
                            reading_status = "warning" if reading_value < limits["minValue"] or reading_value > limits["maxValue"] else "normal"
                            historical_data.append({
                                "time": reading.timestamp.astimezone(timezone.utc).isoformat(),
                                "value": reading_value,
                                "status": reading_status
                            })

                        filtered_live_data[sensor_id] = {
                            "sensor_id": sensor_id,
                            "name": sensor_info["parameter"],
                            "value": value,
                            "status": status,  
                            "battery": metrics["battery"],
                            "signal": metrics["signal"],
                            "lastUpdate": latest_reading.timestamp.astimezone(timezone.utc).isoformat(),
                            "minValue": limits["minValue"],
                            "maxValue": limits["maxValue"],
                            "unit": system._get_unit_by_param(sensor_info["parameter"]),
                            "historicalData": historical_data
                        }

            
            parameters = []
            for device_name, parameters_data in TEMPERATURE_SENSORS.items():
                if "TEMP_AIRE" in parameters_data:
                    for sensor_id in parameters_data["TEMP_AIRE"]:
                        sensor_data = filtered_live_data.get(sensor_id)
                        if sensor_data:
                            parameter = {
                                "sensor_id": sensor_id,
                                "name": f"{device_name} - TEMP_AIRE",
                                "value": sensor_data.get("value", 0),
                                "status": sensor_data.get("status", "normal"),  # CORRECCIÓN: Usar .get() con valor por defecto
                                "battery": sensor_data.get("battery", 80),
                                "signal": sensor_data.get("signal", 70),
                                "lastUpdate": sensor_data.get("lastUpdate", datetime.now(timezone.utc).isoformat()),
                                "minValue": sensor_data.get("minValue", -30),
                                "maxValue": sensor_data.get("maxValue", 10),
                                "unit": sensor_data.get("unit", "°C"),
                                "historicalData": sensor_data.get("historicalData", [])
                            }
                            parameters.append(parameter)

            if not parameters:
                logging.warning("get_temperature_dashboard(): No se encontraron datos de temperatura")
                return {"error": "No se encontraron datos de temperatura"}, 404

            return {
                "dashboards": [{
                    "id": "temperature",
                    "name": "Dashboard de Temperatura",
                    "parameters": parameters
                }]
            }, 200
        
        except Exception as e:
            logging.error(f"get_temperature_dashboard(): Error inesperado: {str(e)}")
            import traceback
            logging.error(traceback.format_exc())
            return {"error": "Error interno del servidor"}, 500

    async def get_database_statistics(self) -> Tuple[Dict, int]:
        """Obtener estadísticas de los datos almacenados en la base de datos"""
        logging.info("get_database_statistics(): Iniciando la obtención de estadísticas")
        system = ArgosSystem(db=self.db)
        
        try:
            stats = system.get_database_stats()
            if not stats:
                logging.error("get_database_statistics(): No se pudieron obtener estadísticas")
                return {"error": "No se pudieron obtener estadísticas"}, 500

            device_stats = {}
            total_readings = 0
            
            for sensor_id, sensor_stats in stats.items():
                device_name = sensor_stats["device"]
                if device_name not in device_stats:
                    device_stats[device_name] = {
                        "total_readings": 0,
                        "parameters": {}
                    }
                
                param_name = sensor_stats["parameter"]
                device_stats[device_name]["parameters"][param_name] = {
                    "sensor_id": sensor_id,
                    "readings": sensor_stats["total_readings"],
                    "first_reading": sensor_stats["first_reading_time"],
                    "last_reading": sensor_stats["last_reading_time"],
                    "last_value": sensor_stats["last_value"]
                }
                
                device_stats[device_name]["total_readings"] += sensor_stats["total_readings"]
                total_readings += sensor_stats["total_readings"]
            
            summary = {
                "total_readings": total_readings,
                "devices": device_stats
            }
            
            logging.info(f"get_database_statistics(): Total de lecturas encontradas: {total_readings}")
            return {"statistics": summary}, 200
        
        except Exception as e:
            logging.error(f"get_database_statistics(): Error inesperado: {str(e)}")
            return {"error": "Error interno del servidor"}, 500

    def _get_unit_by_param(self, param_name: str) -> str:
        """Obtener la unidad de medida basada en el nombre del parámetro"""
        unit_map = {
            "SUCCION": "PSI",
            "CONSUMO_AMPS": "AMPS",
            "VELOCIDAD": "HZ",
            "TEMP_AIRE": "°C"
        }
        return unit_map.get(param_name, "")

    async def get_live_data_dashboard(self) -> Tuple[Dict, int]:
        system = ArgosSystem(db=self.db)
        live_data = system.fetch_live_data()
        
        if not live_data or not any(live_data.values()):
            logging.warning("Consultando base de datos...")
            live_data = {}
            for sensor_id in VALID_SENSOR_IDS:
                latest_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc()).first()
                if latest_reading:
                    sensor_info = system.get_sensor_info(sensor_id)
                    metrics = system._get_random_metrics()
                    limits = system._get_sensor_limits(sensor_id)
                    value = float(latest_reading.value)
                    status = "warning" if not (limits["minValue"] <= value <= limits["maxValue"]) else "normal"
                    last_update = latest_reading.timestamp.astimezone(timezone.utc)
                    live_data[sensor_id] = {
                        "sensor_id": sensor_id,
                        "name": sensor_info["parameter"],
                        "value": value,
                        "status": status,
                        "battery": metrics["battery"],
                        "signal": metrics["signal"],
                        "lastUpdate": last_update.isoformat(),
                        "minValue": limits["minValue"],
                        "maxValue": limits["maxValue"],
                        "unit": system._get_unit_by_param(sensor_info["parameter"])
                    }
        
        if not live_data:
            logging.error("Datos no disponibles")
            return {"error": "No hay datos disponibles"}, 500
        
        parameters = []
        current_time = datetime.now(timezone.utc)
        
        for sensor_id, data in live_data.items():
            if data:
                last_update = datetime.fromisoformat(data["lastUpdate"].replace("Z", "")).replace(tzinfo=timezone.utc)
                age_seconds = int((current_time - last_update).total_seconds())
                parameters.append({
                    **data,
                    "age_seconds": age_seconds,
                    "lastUpdate": last_update.isoformat()
                })
        
        # Llama a check_and_record_alarms con live_data
        await self.check_and_record_alarms(live_data)
        
        return {"dashboards": [{"id": "live", "name": "Live Dashboard", "parameters": parameters}]}, 200
    

# import logging
# from sqlalchemy.orm import Session
# from fastapi import HTTPException, status, Depends
# from typing import Dict, Tuple, List
# import uuid
# from datetime import datetime, timezone, timedelta
# from app.models.alarm_config import AlarmConfig
# from app.schemas.alarm import AlarmCreate
# from app.services.sensors_service import ArgosSystem, KNOWN_SENSORS as VALID_SENSOR_IDS  # Importa ArgosSystem y las constantes
# from app.models.reading import Reading  # Importa el modelo Reading
# from app.models.alarm_event import AlarmEvent
# logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')




# TEMPERATURE_SENSORS = {
#     "CAMARA_1": {
#         "TEMP_AIRE": ["112598.0.198384", "112598.0.198381"]
#     },
#     "CAMARA_2": {
#         "TEMP_AIRE": ["113104.0.198385"]
#     },
#     "CAMARA_3": {
#         "TEMP_AIRE": ["113105.0.198386"]
#     }
# }

# VALID_TEMPERATURE_SENSOR_IDS = [
#     sensor_id
#     for device in TEMPERATURE_SENSORS.values()
#     for param_sensors in device.values()
#     for sensor_id in param_sensors
# ]


# class DashboardService:
#     def __init__(self, db: Session):
#         self.db = db
#         self.argos_system = ArgosSystem(db=db)


#     async def _get_sensor_limits(self, sensor_id: str) -> Dict[str, float]:
#         """Obtener los límites específicos para un sensor."""
#         if "TEMP" in sensor_id.upper():
#             return {
#                 "minValue": -20,
#                 "maxValue": 5
#             }
#         elif "COMPRESOR" in sensor_id.upper():
#             return {
#                 "minValue": 0,
#                 "maxValue": 100
#             }
#         elif "CONSUMO" in sensor_id.upper():
#             return {
#                 "minValue": 0,
#                 "maxValue": 100
#             }
#         elif "VELOCIDAD" in sensor_id.upper():
#             return {
#                 "minValue": 0,
#                 "maxValue": 100
#             }

#     async def create_alarm(self, alarm_create: AlarmCreate) -> Tuple[Dict, int]:
#         try:
#             alarm_id = str(uuid.uuid4())
#             db_alarm = AlarmConfig(
#                 id=alarm_id,
#                 system_id=alarm_create.system_id,
#                 sensor_id=alarm_create.sensor_id,
#                 min_threshold=alarm_create.min_threshold,
#                 max_threshold=alarm_create.max_threshold,
#                 severity=alarm_create.severity,
#                 is_active=alarm_create.is_active,
#                 alarm_class=alarm_create.alarm_class
#             )
#             self.db.add(db_alarm)
#             self.db.commit()
#             self.db.refresh(db_alarm)

#             # Obtiene el valor actual del sensor
#             live_data = self.argos_system.fetch_live_data()
#             current_value = live_data.get(alarm_create.sensor_id)
#             if current_value is not None:
#                 if (alarm_create.min_threshold is not None and current_value < alarm_create.min_threshold) or \
#                 (alarm_create.max_threshold is not None and current_value > alarm_create.max_threshold):
#                     # Crea un evento de alarma
#                     event_id = str(uuid.uuid4())
#                     db_event = AlarmEvent(
#                         id=event_id,
#                         alarm_id=alarm_id,
#                         value=current_value,
#                         timestamp=datetime.now(timezone.utc)
#                     )
#                     self.db.add(db_event)
#                     self.db.commit()
#                     logging.info(f"Alarma {alarm_id} activada inmediatamente al crearse: valor {current_value}")

#             return {"message": "Alarma creada exitosamente", "alarm_id": alarm_id}, 200
#         except Exception as e:
#             logging.exception("Error al crear la alarma.")
#             self.db.rollback()
#             raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error inesperado al crear la alarma")


#     async def check_and_record_alarms(self, live_data: Dict[str, float]):
#         alarms = self.db.query(AlarmConfig).filter(AlarmConfig.is_active == True).all()
#         for alarm in alarms:
#             sensor_id = alarm.sensor_id
#             current_value = live_data.get(sensor_id)
#             if current_value is not None:
#                 if (alarm.min_threshold is not None and current_value < alarm.min_threshold) or \
#                    (alarm.max_threshold is not None and current_value > alarm.max_threshold):
#                     event_id = str(uuid.uuid4())
#                     db_event = AlarmEvent(
#                         id=event_id,
#                         alarm_id=alarm.id,
#                         value=current_value
#                     )
#                     self.db.add(db_event)
#                     self.db.commit()
#                     logging.info(f"Alarma {alarm.id} activada: valor {current_value}")

#     async def get_alarms(self) -> Tuple[List[Dict], int]:
#         try:
#             live_data = self.argos_system.fetch_live_data()
#             await self.check_and_record_alarms(live_data)
#             alarms = self.db.query(AlarmConfig).filter(AlarmConfig.is_active == True).all()
#             alarm_data = []
#             for alarm in alarms:
#                 sensor_data = live_data.get(alarm.sensor_id)
#                 if sensor_data is None:
#                     value = "N/A"
#                     status = "UNKNOWN"
#                 else:
#                     value = sensor_data["value"]
#                     if alarm.min_threshold is not None and value < alarm.min_threshold:
#                         status = "TRIGGERED"
#                     elif alarm.max_threshold is not None and value > alarm.max_threshold:
#                         status = "TRIGGERED"
#                     else:
#                         status = "NORMAL"
#                 alarm_data.append({
#                     "id": alarm.id,
#                     "sensor_id": alarm.sensor_id,
#                     "severity": alarm.severity,
#                     "status": status,
#                     "value": value
#                 })
#             logging.info(f"Alarmas obtenidas: {len(alarm_data)}")
#             return alarm_data, 200
#         except Exception as e:
#             logging.exception("Error al obtener el dashboard de alarmas.")
#             self.db.rollback()
#             raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error inesperado al obtener el dashboard de alarmas")

#     async def get_dashboards(self) -> Tuple[Dict, int]:
#         logging.info("get_dashboards(): Iniciando la obtención de datos del dashboard general")
#         system = ArgosSystem(db=self.db)
        
#         try:
#             live_data = system.fetch_live_data()
#             if not live_data or all(value is None for value in live_data.values()):
#                 logging.warning("get_dashboards(): No se obtuvieron datos en vivo de la API, consultando la base de datos")
#                 live_data = {}
#                 for sensor_id in TEMPERATURE_SENSORS:
#                     latest_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc()).first()
#                     if latest_reading:
#                         sensor_info = system.get_sensor_info(sensor_id)
#                         metrics = system._get_random_metrics()
#                         limits = system._get_sensor_limits(sensor_id)
#                         value = float(latest_reading.value)
#                         status = "warning" if value < limits["minValue"] or value > limits["maxValue"] else "normal"
#                         live_data[sensor_id] = {
#                             "sensor_id": sensor_id,
#                             "name": sensor_info["parameter"],
#                             "value": value,
#                             "status": status,
#                             "battery": metrics["battery"],
#                             "signal": metrics["signal"],
#                             "lastUpdate": latest_reading.timestamp.isoformat(),
#                             "minValue": limits["minValue"],
#                             "maxValue": limits["maxValue"],
#                             "unit": system._get_unit_by_param(sensor_info["parameter"])
#                         }
            
#             parameters = []
#             for device_name, parameters_data in TEMPERATURE_SENSORS.items():
#                 for param_name, sensor_ids in parameters_data.items():
#                     for sensor_id in sensor_ids:
#                         sensor_data = live_data.get(sensor_id)
#                         if sensor_data:
#                             parameters.append({
#                                 "sensor_id": sensor_id,
#                                 "name": f"{device_name} - {param_name}",
#                                 "value": sensor_data["value"],
#                                 "status": sensor_data["status"],
#                                 "battery": sensor_data["battery"],
#                                 "signal": sensor_data["signal"],
#                                 "lastUpdate": sensor_data["lastUpdate"],
#                                 "minValue": sensor_data["minValue"],
#                                 "maxValue": sensor_data["maxValue"],
#                                 "unit": sensor_data["unit"]
#                             })
            
#             if not parameters:
#                 logging.warning("get_dashboards(): No se encontraron datos válidos")
#                 return {"error": "No se encontraron datos válidos"}, 404
            
#             # Llama a check_and_record_alarms con live_data
#             await self.check_and_record_alarms(live_data)
            
#             return {
#                 "dashboards": [{
#                     "id": "main",
#                     "name": "Dashboard Principal",
#                     "parameters": parameters
#                 }]
#             }, 200
#         except Exception as e:
#             logging.error(f"get_dashboards(): Error inesperado: {str(e)}")
#             return {"error": "Error interno del servidor"}, 500

#     async def get_historical_dashboards(self, sensor_id: str = None, start_date: str = None, end_date: str = None) -> Tuple[Dict, int]:
#         logging.info("get_historical_dashboards(): Iniciando la obtención de datos históricos")
#         system = ArgosSystem(db=self.db)    
#         try:
#             historical_data = system.fetch_all_historical_data()
#             if not historical_data:
#                 logging.error("get_historical_dashboards(): No se pudieron obtener datos históricos")
#                 return {"error": "No se pudieron obtener datos históricos"}, 500

#             processed_data = []
#             # Si sensor_id está especificado, filtra solo ese sensor; si no, usa todos
#             sensor_ids_to_process = [sensor_id] if sensor_id else VALID_TEMPERATURE_SENSOR_IDS

#             for sid in sensor_ids_to_process:
#                 sensor_info = system.get_sensor_info(sid)
#                 if not sensor_info:
#                     continue
                    
#                 sensor_data = historical_data.get(sid, [])
#                 # Filtra por fechas si se proporcionan start_date o end_date
#                 if start_date or end_date:
#                     sensor_data = [
#                         entry for entry in sensor_data
#                         if (not start_date or entry["time"] >= start_date) and
#                         (not end_date or entry["time"] <= end_date)
#                     ]
                    
#                 if sensor_data:
#                     metrics = system._get_random_metrics()
#                     limits = system._get_sensor_limits(sid)
                    
#                     latest = sensor_data[0] if sensor_data else None
                    
#                     processed_data.append({
#                         "sensor_id": sid,
#                         "name": sensor_info["parameter"],
#                         "current_value": float(latest["value"]) if latest else 0.0,
#                         "status": latest["status"] if latest else "normal",
#                         "battery": metrics["battery"],
#                         "signal": metrics["signal"],
#                         "unit": system._get_unit_by_param(sensor_info["parameter"]),
#                         "lastUpdate": latest["time"] if latest else None,
#                         "minValue": limits["minValue"],
#                         "maxValue": limits["maxValue"],
#                         "historicalData": sensor_data
#                     })
#                     logging.info(f"Datos históricos procesados para {sensor_info['device']} - {sensor_info['parameter']}")

#             return {"data": processed_data}, 200
        
#         except Exception as e:
#             logging.error(f"get_historical_dashboards(): Error inesperado: {str(e)}")
#             return {"error": "Error interno del servidor"}, 500



#     async def get_temperature_dashboard(self) -> Tuple[Dict, int]:
#             """
#             Obtener datos específicos de temperatura usando datos en vivo o de la base de datos, incluyendo datos históricos.
#             Returns:
#                 tuple: (dict con los datos o mensaje de error, código de estado HTTP)
#             """
#             logging.info("get_temperature_dashboard(): Iniciando la obtención de datos de temperatura")
#             system = ArgosSystem(db=self.db)

#             try:
#                 live_data = system.fetch_live_data() or {}
#                 filtered_live_data = {
#                     k: v for k, v in live_data.items()
#                     if k in VALID_TEMPERATURE_SENSOR_IDS and v is not None
#                 }

#                 if not filtered_live_data:
#                     logging.warning("get_temperature_dashboard(): No se obtuvieron datos en vivo, consultando la base de datos")
#                     filtered_live_data = {}
#                     temp_sensor_ids = VALID_TEMPERATURE_SENSOR_IDS

#                     for sensor_id in temp_sensor_ids:
#                         # Obtener la última lectura
#                         latest_reading = self.db.query(Reading).filter(
#                             Reading.sensor_id == sensor_id
#                         ).order_by(Reading.timestamp.desc()).first()

#                         # Obtener las últimas 24 lecturas históricas
#                         historical_readings = self.db.query(Reading).filter(
#                             Reading.sensor_id == sensor_id
#                         ).order_by(Reading.timestamp.desc()).limit(24).all()

#                         if latest_reading:
#                             sensor_info = system.get_sensor_info(sensor_id)
#                             metrics = system._get_random_metrics()
#                             limits = system._get_sensor_limits(sensor_id)
#                             value = float(latest_reading.value)
#                             status = "warning" if value < limits["minValue"] or value > limits["maxValue"] else "normal"

#                             # Preparar datos históricos
#                             historical_data = [
#                                 {
#                                     "time": reading.timestamp.astimezone(timezone.utc).isoformat(),
#                                     "value": float(reading.value),
#                                     "status": "warning" if float(reading.value) < limits["minValue"] or float(reading.value) > limits["maxValue"] else "normal"
#                                 }
#                                 for reading in historical_readings
#                             ]

#                             filtered_live_data[sensor_id] = {
#                                 "sensor_id": sensor_id,
#                                 "name": sensor_info["parameter"],
#                                 "value": value,
#                                 "status": status,
#                                 "battery": metrics["battery"],
#                                 "signal": metrics["signal"],
#                                 "lastUpdate": latest_reading.timestamp.astimezone(timezone.utc).isoformat(),
#                                 "minValue": limits["minValue"],
#                                 "maxValue": limits["maxValue"],
#                                 "unit": system._get_unit_by_param(sensor_info["parameter"]),
#                                 "historicalData": historical_data
#                             }

#                 parameters = []
#                 for device_name, parameters_data in TEMPERATURE_SENSORS.items():
#                     if "TEMP_AIRE" in parameters_data:
#                         for sensor_id in parameters_data["TEMP_AIRE"]:
#                             sensor_data = filtered_live_data.get(sensor_id)
#                             if sensor_data:
#                                 parameters.append({
#                                     "sensor_id": sensor_id,
#                                     "name": f"{device_name} - TEMP_AIRE",
#                                     "value": sensor_data["value"],
#                                     "status": sensor_data["status"],
#                                     "battery": sensor_data["battery"],
#                                     "signal": sensor_data["signal"],
#                                     "lastUpdate": sensor_data["lastUpdate"],
#                                     "minValue": sensor_data["minValue"],
#                                     "maxValue": sensor_data["maxValue"],
#                                     "unit": sensor_data["unit"],
#                                     "historicalData": sensor_data.get("historicalData", [])
#                                 })

#                 if not parameters:
#                     logging.warning("get_temperature_dashboard(): No se encontraron datos de temperatura")
#                     return {"error": "No se encontraron datos de temperatura"}, 404

#                 return {
#                     "dashboards": [{
#                         "id": "temperature",
#                         "name": "Dashboard de Temperatura",
#                         "parameters": parameters
#                     }]
#                 }, 200
            
#             except Exception as e:
#                 logging.error(f"get_temperature_dashboard(): Error inesperado: {str(e)}")
#                 return {"error": "Error interno del servidor"}, 500



#     async def get_database_statistics(self) -> Tuple[Dict, int]:
#         """Obtener estadísticas de los datos almacenados en la base de datos"""
#         logging.info("get_database_statistics(): Iniciando la obtención de estadísticas")
#         system = ArgosSystem(db=self.db)
        
#         try:
#             stats = system.get_database_stats()
#             if not stats:
#                 logging.error("get_database_statistics(): No se pudieron obtener estadísticas")
#                 return {"error": "No se pudieron obtener estadísticas"}, 500

#             device_stats = {}
#             total_readings = 0
            
#             for sensor_id, sensor_stats in stats.items():
#                 device_name = sensor_stats["device"]
#                 if device_name not in device_stats:
#                     device_stats[device_name] = {
#                         "total_readings": 0,
#                         "parameters": {}
#                     }
                
#                 param_name = sensor_stats["parameter"]
#                 device_stats[device_name]["parameters"][param_name] = {
#                     "sensor_id": sensor_id,
#                     "readings": sensor_stats["total_readings"],
#                     "first_reading": sensor_stats["first_reading_time"],
#                     "last_reading": sensor_stats["last_reading_time"],
#                     "last_value": sensor_stats["last_value"]
#                 }
                
#                 device_stats[device_name]["total_readings"] += sensor_stats["total_readings"]
#                 total_readings += sensor_stats["total_readings"]
            
#             summary = {
#                 "total_readings": total_readings,
#                 "devices": device_stats
#             }
            
#             logging.info(f"get_database_statistics(): Total de lecturas encontradas: {total_readings}")
#             return {"statistics": summary}, 200
        
#         except Exception as e:
#             logging.error(f"get_database_statistics(): Error inesperado: {str(e)}")
#             return {"error": "Error interno del servidor"}, 500

#     def _get_unit_by_param(self, param_name: str) -> str:
#         """Obtener la unidad de medida basada en el nombre del parámetro"""
#         unit_map = {
#             "SUCCION": "PSI",
#             "CONSUMO_AMPS": "AMPS",
#             "VELOCIDAD": "HZ",
#             "TEMP_AIRE": "°C"
#         }
#         return unit_map.get(param_name, "")



#     async def get_live_data_dashboard(self) -> Tuple[Dict, int]:
#         system = ArgosSystem(db=self.db)
#         live_data = system.fetch_live_data()
        
#         if not live_data or not any(live_data.values()):
#             logging.warning("Consultando base de datos...")
#             live_data = {}
#             for sensor_id in VALID_SENSOR_IDS:
#                 latest_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc()).first()
#                 if latest_reading:
#                     sensor_info = system.get_sensor_info(sensor_id)
#                     metrics = system._get_random_metrics()
#                     limits = system._get_sensor_limits(sensor_id)
#                     value = float(latest_reading.value)
#                     status = "warning" if not (limits["minValue"] <= value <= limits["maxValue"]) else "normal"
#                     last_update = latest_reading.timestamp.astimezone(timezone.utc)
#                     live_data[sensor_id] = {
#                         "sensor_id": sensor_id,
#                         "name": sensor_info["parameter"],
#                         "value": value,
#                         "status": status,
#                         "battery": metrics["battery"],
#                         "signal": metrics["signal"],
#                         "lastUpdate": last_update.isoformat(),
#                         "minValue": limits["minValue"],
#                         "maxValue": limits["maxValue"],
#                         "unit": system._get_unit_by_param(sensor_info["parameter"])
#                     }
        
#         if not live_data:
#             logging.error("Datos no disponibles")
#             return {"error": "No hay datos disponibles"}, 500
        
#         parameters = []
#         current_time = datetime.now(timezone.utc)
        
#         for sensor_id, data in live_data.items():
#             if data:
#                 last_update = datetime.fromisoformat(data["lastUpdate"].replace("Z", "")).replace(tzinfo=timezone.utc)
#                 age_seconds = int((current_time - last_update).total_seconds())
#                 parameters.append({
#                     **data,
#                     "age_seconds": age_seconds,
#                     "lastUpdate": last_update.isoformat()
#                 })
        
#         # Llama a check_and_record_alarms con live_data
#         await self.check_and_record_alarms(live_data)
        
#         return {"dashboards": [{"id": "live", "name": "Live Dashboard", "parameters": parameters}]}, 200
