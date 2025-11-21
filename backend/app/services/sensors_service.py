import requests
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta, timezone
import logging
from sqlalchemy.orm import Session
from apscheduler.schedulers.background import BackgroundScheduler
from random import uniform
from ..db.session import get_db  
from ..models.device import DeviceParameter
from ..models.sensor import Sensor
from ..models.reading import Reading
from ..models.alarm import Alarm
from ..core.config import settings
import os

# Instancia del scheduler
scheduler = BackgroundScheduler()

# Constantes
KNOWN_SENSORS = {
    "COMPRESOR_1": {
        "SUCCION": ["112599.0.198405", "112599.0.197737"],
        "CONSUMO_AMPS": ["112599.0.198406", "112599.0.198398"],
        "VELOCIDAD": ["112599.0.200746", "112599.0.199101"]
    },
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

VALID_SENSOR_IDS = [
    sensor_id
    for device in KNOWN_SENSORS.values()
    for param_sensors in device.values()
    for sensor_id in param_sensors
]


class ArgosSystem:
    def __init__(self, db: Session, system_id: str = None, access_key: str = None, api_base_url: str = "https://api.netbiter.net/operation/v1/rest/json"):
        self.system_id = system_id or os.getenv('SYSTEM_ID') or settings.SYSTEM_ID
        self.access_key = access_key or os.getenv('ACCESS_KEY') or settings.ACCESS_KEY
        self.api_base_url = api_base_url
        logging.info(f"Inicializando ArgosSystem con db: {db}")
        self.db = db
        self._initialize_sensors()

    def _initialize_sensors(self):
        """Inicializar sensores conocidos en la base de datos"""
        logging.info("Inicializando sensores...")
        try:
            for device_name, parameters in KNOWN_SENSORS.items():
                logging.info(f"Procesando dispositivo: {device_name}")
                for param_name, sensor_ids in parameters.items():
                    for sensor_id in sensor_ids:
                        logging.info(f"Buscando sensor con ID: {sensor_id}")
                        sensor = self.db.query(Sensor).filter(Sensor.id == sensor_id).first()
                        if not sensor:
                            logging.info(f"Sensor no encontrado. Creando nuevo sensor: {sensor_id}")
                            sensor = Sensor(
                                id=sensor_id,
                                name=f"{device_name}_{param_name}",
                                type="sensor",
                                active=True
                            )
                            self.db.add(sensor)
            self.db.commit()
            logging.info("Sensores inicializados correctamente.")
        except Exception as e:
            logging.error(f"Error inicializando sensores: {e}")
            self.db.rollback()

    def _get_latest_cached(self, sensor_id: str, valid_range: int = None):
        """
        Obtiene el valor más reciente de un sensor desde la base de datos.
    
        Args:
            sensor_id (str): ID del sensor a consultar.
            valid_range (int, opcional): Rango de validez en segundos.
    
        Returns:
            dict: Datos más recientes del sensor o None si no se encuentran.
        """
        try:
            logging.info(f"Obteniendo datos recientes para el sensor: {sensor_id}")
            query = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc())
            
            if valid_range:
                from datetime import datetime, timedelta
                cutoff_time = datetime.now(timezone.utc) - timedelta(seconds=valid_range)
                query = query.filter(Reading.timestamp >= cutoff_time)
            
            latest_reading = query.first()
            if latest_reading:
                return {
                    "sensor_id": latest_reading.sensor_id,
                    "value": latest_reading.value,
                    "timestamp": latest_reading.timestamp
                }
            logging.info(f"No se encontraron datos recientes para el sensor: {sensor_id}")
            return None
        except Exception as e:
            logging.error(f"Error al obtener datos recientes del sensor {sensor_id}: {e}")
            return None

    def _fetch_api_batch(self, params: dict) -> dict:
        """
        Realiza una solicitud a la API de Argos para obtener datos en lote.
    
        Args:
            params (dict): Parámetros para la solicitud API.
    
        Returns:
            dict: Respuesta de la API.
        """
        try:
            url = f"{self.api_base_url}"
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.access_key}"
            }
            response = requests.post(url, json=params, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logging.error(f"Error al hacer solicitud a la API de Argos: {e}")
            raise

    def _get_api_params(self, start_date, end_date, sensor_ids_param):
        return {
            "startDate": start_date.isoformat(),
            "endDate": end_date.isoformat(),
            "sensorIds": sensor_ids_param,
            "access_key": self.access_key
        }

    def update_live_data(self):
        """Actualizar datos en vivo desde la API y guardarlos en la base de datos"""
        logging.info("Ejecutando job para actualizar datos en vivo...")
        try:
            # Obtener datos actuales antes de actualizar
            current_data = {}
            for sensor_id in VALID_SENSOR_IDS:
                latest_reading = self.db.query(Reading).filter(
                    Reading.sensor_id == sensor_id
                ).order_by(Reading.timestamp.desc()).first()
                
                if latest_reading:
                    current_data[sensor_id] = {
                        "value": float(latest_reading.value),
                        "timestamp": latest_reading.timestamp
                    }
            
            # Obtener nuevos datos en vivo
            live_data = self.fetch_live_data()
            
            for sensor_id, data in live_data.items():
                if data:
                    # Crear nueva lectura
                    reading = Reading(
                        id=f"{sensor_id}_{data['timestamp']}",
                        sensor_id=sensor_id,
                        timestamp=datetime.fromisoformat(data['timestamp'].replace('Z', '+00:00') if isinstance(data['timestamp'], str) else data['timestamp'].isoformat()),
                        value=float(data["value"]),
                        digital_signature=f"signature_{sensor_id}_{data['timestamp']}"
                    )
                    
                    # Si tenemos datos anteriores para este sensor, guardarlos en historicalData
                    if sensor_id in current_data:
                        # Obtener historicalData existente o crear nuevo
                        historical_readings = self.db.query(Reading).filter(
                            Reading.sensor_id == sensor_id
                        ).order_by(Reading.timestamp.desc()).limit(24).all()
                        
                        # Añadir el valor actual a historicalData
                        historical_data = [
                            {
                                "time": reading.timestamp.astimezone(timezone.utc).isoformat(),
                                "value": float(reading.value),
                                "status": self._get_status(sensor_id, float(reading.value))
                            }
                            for reading in historical_readings
                        ]
                        
                        # Guardar historicalData en algún lugar si es necesario
                        # Por ejemplo, podría guardarse en una tabla separada o en un campo JSON
                        
                    self.db.add(reading)
                    
            self.db.commit()
            logging.info("Live data updated successfully")
        except Exception as e:
            logging.error(f"Error updating live data: {e}")
            self.db.rollback()

    def fetch_all_historical_data(self) -> Dict[str, List[Dict]]:
        """Obtener datos históricos para todos los sensores conocidos."""
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=20)
        results = {}
        sensors_needing_api = []

        # Primero intentar obtener datos de la base de datos
        for sensor_id in VALID_SENSOR_IDS:
            db_readings = self._get_db_readings(sensor_id, start_date, end_date)
            if db_readings:
                results[sensor_id] = self._format_db_readings(sensor_id, db_readings)
            else:
                sensors_needing_api.append(sensor_id)

        if sensors_needing_api:
            results.update(self._fetch_historical_data_from_api(sensors_needing_api, start_date, end_date))

        return results

    def _get_db_readings(self, sensor_id: str, start_date: datetime, end_date: datetime) -> List[Reading]:
        """Obtener lecturas de la base de datos para un sensor específico."""
        try:
            return (
                self.db.query(Reading)
                .filter(
                    Reading.sensor_id == sensor_id,
                    Reading.timestamp >= start_date,
                    Reading.timestamp <= end_date
                )
                .order_by(Reading.timestamp.desc())
                .all()
            )
        except Exception as e:
            logging.error(f"Error consultando la base de datos para {sensor_id}: {e}")
            return []

    def _format_db_readings(self, sensor_id: str, readings: List[Reading]) -> List[Dict]:
        """Formatear lecturas de la base de datos."""
        return [
            {
                "time": reading.timestamp.isoformat(),
                "value": float(reading.value),
                "status": self._get_status(sensor_id, float(reading.value))
            }
            for reading in readings
        ]

    def _fetch_historical_data_from_api(self, sensor_ids: List[str], start_date: datetime, end_date: datetime) -> Dict[str, List[Dict]]:
        """Obtener datos históricos desde la API para una lista de sensores."""
        results = {}
        batch_size = 3
        for i in range(0, len(sensor_ids), batch_size):
            batch_sensors = sensor_ids[i:i + batch_size]
            sensor_ids_param = ",".join(batch_sensors)
            url = f"{self.api_base_url}/system/{self.system_id}/log"
            params = {
                "access_key": self.access_key,
                "startdate": start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "enddate": end_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "sensorid": sensor_ids_param,
                "limitrows": 2000,
                "sortorder": "desc"
            }
            try:
                response = requests.get(url, params=params, timeout=30)
                if response.status_code == 404:
                    self._fetch_individual_sensor_data(batch_sensors, start_date, end_date, results)
                else:
                    response.raise_for_status()
                    data = response.json()
                    for sensor_id in batch_sensors:
                        sensor_data = [reading for reading in data if str(reading.get("sensorId")) == sensor_id]
                        if sensor_data:
                            self._save_historical_data(sensor_id, sensor_data)
                            results[sensor_id] = self._format_api_readings(sensor_id, sensor_data)
            except requests.RequestException as e:
                logging.error(f"Error obteniendo datos históricos para el lote: {e}")
                for sensor_id in batch_sensors:
                    results[sensor_id] = []
        return results

    async def get_sensor_readings(
        self,
        sensor_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Reading]:
        """
        Obtiene las lecturas de un sensor en un rango de fechas.
        """
        return (
            self.db.query(Reading)
            .filter(
                Reading.sensor_id == sensor_id,
                Reading.timestamp >= start_date,
                Reading.timestamp <= end_date
            )
            .order_by(Reading.timestamp)
            .all()
        )

    async def get_alarms(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[Alarm]:
        """
        Obtiene las alarmas en un rango de fechas.
        """
        return (
            self.db.query(Alarm)
            .filter(
                Alarm.timestamp >= start_date,
                Alarm.timestamp <= end_date
            )
            .order_by(Alarm.timestamp)
            .all()
        )

    def _fetch_individual_sensor_data(self, sensor_ids: List[str], start_date: datetime, end_date: datetime, results: Dict):
        """Obtener datos históricos para sensores individuales desde la API."""
        for sensor_id in sensor_ids:
            single_url = f"{self.api_base_url}/system/{self.system_id}/log/{sensor_id}"
            single_params = {
                "access_key": self.access_key,
                "startdate": start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "enddate": end_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "limitrows": 2000,
                "sortorder": "desc"
            }
            try:
                single_response = requests.get(single_url, params=single_params, timeout=30)
                if single_response.status_code == 200:
                    data = single_response.json()
                    sensor_data = data["logParameter"] if isinstance(data, dict) and "logParameter" in data else data if isinstance(data, list) else []
                    if sensor_data:
                        self._save_historical_data(sensor_id, sensor_data)
                        results[sensor_id] = self._format_api_readings(sensor_id, sensor_data)
            except requests.RequestException as e:
                logging.error(f"Error obteniendo datos para sensor individual {sensor_id}: {e}")
                results[sensor_id] = []

    def _format_api_readings(self, sensor_id: str, readings: List[Dict]) -> List[Dict]:
        """Formatear lecturas de la API."""
        return [
            {
                "time": reading["timestamp"],
                "value": float(reading["value"]),
                "status": self._get_status(sensor_id, float(reading["value"]))
            }
            for reading in readings
        ]

    def _get_status(self, sensor_id: str, value: float) -> str:
        """Determinar el estado del sensor basado en su valor."""
        if "PSI" in sensor_id:
            return "normal" if 0 <= value <= 100 else "warning"
        elif "TEMP" in sensor_id.upper():
            return "normal" if -10 <= value <= 30 else "warning"
        elif "AMPS" in sensor_id.upper():
            return "normal" if 0 <= value <= 50 else "warning"
        elif "HZ" in sensor_id.upper():
            return "normal" if 0 <= value <= 60 else "warning"
        return "normal" if 0 <= value <= 100 else "warning"

    def _save_historical_data(self, sensor_id: str, historical_data: List[Dict]):
        """Guardar datos históricos en la base de datos."""
        try:
            batch_size = 100
            for i in range(0, len(historical_data), batch_size):
                batch = historical_data[i:i + batch_size]
                for data in batch:
                    reading = Reading(
                        id=f"{sensor_id}_{data['timestamp']}",
                        sensor_id=sensor_id,
                        timestamp=datetime.fromisoformat(data['timestamp'].replace('Z', '+00:00')),
                        value=float(data['value']),
                        digital_signature=f"signature_{sensor_id}_{data['timestamp']}"
                    )
                    self.db.merge(reading)
                self.db.commit()
            logging.info(f"Datos guardados exitosamente para {sensor_id}")
        except Exception as e:
            logging.error(f"Error al guardar datos históricos en DB para {sensor_id}: {e}")
            self.db.rollback()

    def get_sensor_info(self, sensor_id: str) -> Optional[Dict]:
        """Obtener información de un sensor específico."""
        for device_name, parameters in KNOWN_SENSORS.items():
            for param_name, sensor_ids in parameters.items():
                if sensor_id in sensor_ids:
                    return {
                        "device": device_name,
                        "parameter": param_name,
                        "sensor_id": sensor_id
                    }
        return None

    def get_database_stats(self) -> Dict:
        """Obtener estadísticas de los datos almacenados en la base de datos."""
        stats = {}
        try:
            for sensor_id in VALID_SENSOR_IDS:
                total_readings = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).count()
                if total_readings > 0:
                    first_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.asc()).first()
                    last_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc()).first()
                    sensor_info = self.get_sensor_info(sensor_id)
                    stats[sensor_id] = {
                        "total_readings": total_readings,
                        "first_reading_time": first_reading.timestamp.isoformat() if first_reading else None,
                        "last_reading_time": last_reading.timestamp.isoformat() if last_reading else None,
                        "last_value": last_reading.value if last_reading else None,
                        "device": sensor_info["device"] if sensor_info else "Unknown",
                        "parameter": sensor_info["parameter"] if sensor_info else "Unknown"
                    }
                else:
                    stats[sensor_id] = {
                        "total_readings": 0,
                        "first_reading_time": None,
                        "last_reading_time": None,
                        "last_value": None,
                        "device": "Unknown",
                        "parameter": "Unknown"
                    }
            return stats
        except Exception as e:
            logging.error(f"Error obteniendo estadísticas de la base de datos: {e}")
            return {}

    def _get_random_metrics(self) -> Dict:
        """Generar métricas aleatorias para batería y señal."""
        return {
            "battery": round(uniform(60, 95), 2),
            "signal": round(uniform(60, 85), 2)
        }

    def fetch_live_data(self) -> dict:
        """
        Obtiene datos en vivo de todos los sensores utilizando el endpoint /live.
        
        Returns:
            dict: Datos de todos los sensores.
        """
        try:
    
            sensors = self.db.query(Sensor).filter(Sensor.active == True).all()
            if not sensors:
                return {}

            
            current_data = {}
            for sensor in sensors:
                latest_reading = self.db.query(Reading).filter(
                    Reading.sensor_id == sensor.id
                ).order_by(Reading.timestamp.desc()).first()
                
                if latest_reading:
                   
                    historical_readings = self.db.query(Reading).filter(
                        Reading.sensor_id == sensor.id
                    ).order_by(Reading.timestamp.desc()).limit(24).all()
                    
                    historical_data = [
                        {
                            "time": reading.timestamp.astimezone(timezone.utc).isoformat(),
                            "value": float(reading.value),
                            "status": self._get_status(sensor.id, float(reading.value))
                        }
                        for reading in historical_readings
                    ]
                    
                    current_data[sensor.id] = {
                        "value": float(latest_reading.value),
                        "timestamp": latest_reading.timestamp,
                        "historicalData": historical_data
                    }

           
            url = f"{self.api_base_url}/system/{self.system_id}/live"
            
          
            params = {"accesskey": self.access_key}
            
          
            for sensor in sensors:
             
                if "id" not in params:
                    params["id"] = []
                if isinstance(params["id"], list):
                    params["id"].append(str(sensor.id))
                else:
                    params["id"] = [params["id"], str(sensor.id)]
            
            # Hacer la solicitud a la API
            logging.info(f"Realizando solicitud a {url} con parámetros: {params}")
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            response_data = response.json()
            
            # Procesar los datos
            data = {}
            now = datetime.now(timezone.utc)
            now_iso = now.isoformat()
            
            # SOLUCIÓN: Manejar ambos formatos de respuesta posibles
            if isinstance(response_data, dict) and "liveParameter" in response_data:
                # Formato original esperado
                for reading in response_data.get("liveParameter", []):
                    sensor_id = reading.get("id")
                    if sensor_id and "value" in reading:
                        # Si ya tenemos datos para este sensor, preservar historicalData
                        if sensor_id in current_data:
                            data[sensor_id] = {
                                "value": reading.get("value"),
                                "timestamp": now,
                                "lastUpdate": now_iso,
                                "historicalData": current_data[sensor_id].get("historicalData", []) + [{
                                    "time": current_data[sensor_id]["timestamp"].astimezone(timezone.utc).isoformat(),
                                    "value": current_data[sensor_id]["value"],
                                    "status": self._get_status(sensor_id, current_data[sensor_id]["value"])
                                }]
                            }
                        else:
                            data[sensor_id] = {
                                "value": reading.get("value"),
                                "timestamp": now,
                                "lastUpdate": now_iso,
                                "historicalData": []
                            }
                    elif sensor_id and "errorCode" in reading:
                        logging.warning(f"Sensor {sensor_id} reportó error: {reading.get('errorCode')}")
            elif isinstance(response_data, list):
                # Nuevo formato detectado en los logs
                for reading in response_data:
                    sensor_id = reading.get("id")
                    if sensor_id and "value" in reading:
                        # Si ya tenemos datos para este sensor, preservar historicalData
                        if sensor_id in current_data:
                            data[sensor_id] = {
                                "value": reading.get("value"),
                                "timestamp": now,
                                "lastUpdate": now_iso,
                                "historicalData": current_data[sensor_id].get("historicalData", []) + [{
                                    "time": current_data[sensor_id]["timestamp"].astimezone(timezone.utc).isoformat(),
                                    "value": current_data[sensor_id]["value"],
                                    "status": self._get_status(sensor_id, current_data[sensor_id]["value"])
                                }]
                            }
                        else:
                            data[sensor_id] = {
                                "value": reading.get("value"),
                                "timestamp": now,
                                "lastUpdate": now_iso,
                                "historicalData": []
                            }
                    elif sensor_id and "errorCode" in reading:
                        logging.warning(f"Sensor {sensor_id} reportó error: {reading.get('errorCode')}")
            else:
                logging.warning(f"Formato de respuesta no reconocido: {response_data}")
            
            logging.info(f"Datos en vivo obtenidos para {len(data)} sensores")
            return data

        except Exception as e:
            logging.error(f"Error al obtener datos en vivo: {e}")
            return {}

    def _fetch_individual_live_data(self, sensor_ids: List[str], start_date: datetime, end_date: datetime, results: Dict):
        """Obtener datos en vivo para sensores individuales desde la API."""
        for sensor_id in sensor_ids:
            single_url = f"{self.api_base_url}/system/{self.system_id}/log/{sensor_id}"
            single_params = self._get_api_params(start_date, end_date, sensor_id)  # Pasa sensor_id como sensor_ids_param
            try:
                single_response = requests.get(single_url, params=single_params, timeout=60)
                if single_response.status_code == 200:
                    data = single_response.json()
                    results[sensor_id] = self._process_single_sensor_response(sensor_id, data, start_date, end_date)
                else:
                    logging.warning(f"Respuesta no exitosa para sensor {sensor_id}: {single_response.status_code}")
                    results[sensor_id] = None
            except requests.RequestException as e:
                logging.error(f"Error obteniendo datos en vivo para sensor {sensor_id}: {e}")
                results[sensor_id] = None

    def _process_single_sensor_response(self, sensor_id: str, response_data: Dict, start_date: datetime, end_date: datetime) -> Optional[Dict]:
        """Procesar la respuesta de un sensor individual."""
        if isinstance(response_data, dict) and "logParameter" in response_data:
            sensor_data = response_data["logParameter"]
        else:
            sensor_data = response_data if isinstance(response_data, list) else []
        
        if not sensor_data:
            logging.warning(f"No se encontraron datos en vivo para el sensor {sensor_id}")
            return None
            
        latest_reading = sensor_data[0]
        value = float(latest_reading["value"])
        sensor_info = self.get_sensor_info(sensor_id)
        metrics = self._get_random_metrics()
        limits = self._get_sensor_limits(sensor_id)
        
        status = "warning" if value < limits["minValue"] or value > limits["maxValue"] else "normal"
        
        return {
            "sensor_id": sensor_id,
            "name": sensor_info.get("parameter", "Unknown"),
            "value": value,
            "status": status,
            "battery": metrics["battery"],
            "signal": metrics["signal"],
            "unit": self._get_unit_by_param(sensor_info.get("parameter", "")),
            "lastUpdate": latest_reading["timestamp"],
            "minValue": limits["minValue"],
            "maxValue": limits["maxValue"]
        }

    def _get_sensor_limits(self, sensor_id: str) -> Dict:
        """Obtener límites min/max según el tipo de sensor."""
        if "TEMP" in sensor_id:
            return {"minValue": -30.0, "maxValue": 10.0}
        elif "PSI" in sensor_id or "SUCCION" in sensor_id:
            return {"minValue": 0.0, "maxValue": 150.0}
        elif "AMPS" in sensor_id:
            return {"minValue": 0.0, "maxValue": 30.0}
        elif "VELOCIDAD" in sensor_id:
            return {"minValue": 0.0, "maxValue": 100.0}
        else:
            return {"minValue": 0.0, "maxValue": 100.0}

    def _get_unit_by_param(self, param_name: str) -> str:
        """Obtener la unidad de medida basada en el nombre del parámetro."""
        unit_map = {
            "SUCCION": "PSI",
            "CONSUMO_AMPS": "AMPS",
            "VELOCIDAD": "Hz",
            "TEMP_AIRE": "°C",
            "SETPOINT TEMP": "°C"
        }
        return unit_map.get(param_name, "")

    def calculate_hourly_averages(self):
        """Calcula los promedios horarios de los sensores"""
        try:
            # Obtener todos los sensores
            sensors = self.db.query(Sensor).all()
            
            for sensor in sensors:
                # Obtener datos del último día
                now = datetime.now()
                start_of_day = datetime(now.year, now.month, now.day)
                
                # Consultar datos del sensor en el último día
                readings = self.db.query(Reading).filter(
                    Reading.sensor_id == sensor.id,
                    Reading.timestamp >= start_of_day
                ).order_by(Reading.timestamp).all()
                
                if not readings:
                    continue
                
                # Agrupar por hora y calcular promedios
                hourly_averages = {}
                for reading in readings:
                    hour = reading.timestamp.hour
                    if hour not in hourly_averages:
                        hourly_averages[hour] = {
                            'count': 0,
                            'sum': 0
                        }
                    hourly_averages[hour]['count'] += 1
                    hourly_averages[hour]['sum'] += reading.value
                
                # Guardar promedios horarios
                for hour, data in hourly_averages.items():
                    average = data['sum'] / data['count']
                    # Comprueba si existe el modelo HourlyAverage
                    try:
                        from ..models.hourly_average import HourlyAverage
                        hourly_avg = HourlyAverage(
                            sensor_id=sensor.id,
                            hour=hour,
                            average_value=average,
                            date=now.date()
                        )
                        self.db.add(hourly_avg)
                    except ImportError:
                        logging.warning("Modelo HourlyAverage no encontrado, no se guardarán promedios horarios")
                        break
            
            self.db.commit()
            logging.info("Promedios horarios calculados exitosamente")
            
        except Exception as e:
            self.db.rollback()
            logging.error(f"Error calculando promedios horarios: {str(e)}")
            raise

def update_live_data_job():
    with get_db() as db:  # Obtén la sesión de la base de datos
        system = ArgosSystem(db=db)  # Asegúrate de pasar la sesión de la base de datos
        system.update_live_data()  # Llama al método para actualizar datos en vivo


# Iniciar el scheduler
scheduler.add_job(update_live_data_job, 'interval', minutes=30)
try:
    scheduler.add_job(lambda: ArgosSystem(db=next(get_db())).calculate_hourly_averages(), 'cron', hour=0, minute=0)
    scheduler.start()
except Exception as e:
<<<<<<< HEAD
    logging.error(f"Error al iniciar el scheduler: {e}")
=======
    logging.error(f"Error al iniciar el scheduler: {e}")





#     import requests
# from typing import List, Dict, Optional, Tuple
# from datetime import datetime, timedelta, timezone
# import logging
# from sqlalchemy.orm import Session
# from apscheduler.schedulers.background import BackgroundScheduler
# from random import uniform
# from ..db.session import get_db  
# from ..models.device import DeviceParameter
# from ..models.sensor import Sensor
# from ..models.reading import Reading
# from ..models.alarm import Alarm
# from ..core.config import settings
# import os

# # Instancia del scheduler
# scheduler = BackgroundScheduler()

# # Constantes
# KNOWN_SENSORS = {
#     "COMPRESOR_1": {
#         "SUCCION": ["112599.0.198405", "112599.0.197737"],
#         "CONSUMO_AMPS": ["112599.0.198406", "112599.0.198398"],
#         "VELOCIDAD": ["112599.0.200746", "112599.0.199101"]
#     },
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

# VALID_SENSOR_IDS = [
#     sensor_id
#     for device in KNOWN_SENSORS.values()
#     for param_sensors in device.values()
#     for sensor_id in param_sensors
# ]




# class ArgosSystem:
#     def __init__(self, db: Session, system_id: str = None, access_key: str = None, api_base_url: str = "https://api.netbiter.net/operation/v1/rest/json"):
#         self.system_id = os.getenv('SYSTEM_ID') or settings.SYSTEM_ID
#         self.access_key = os.getenv('ACCESS_KEY') or settings.ACCESS_KEY
#         self.api_base_url = "https://api.netbiter.net/operation/v1/rest/json"
#         logging.info(f"Inicializando ArgosSystem con db: {db}")
#         self.db = db
#         self._initialize_sensors()

#     def _initialize_sensors(self):
#         """Inicializar sensores conocidos en la base de datos"""
#         logging.info("Inicializando sensores...")
#         try:
#             for device_name, parameters in KNOWN_SENSORS.items():
#                 logging.info(f"Procesando dispositivo: {device_name}")
#                 for param_name, sensor_ids in parameters.items():
#                     for sensor_id in sensor_ids:
#                         logging.info(f"Buscando sensor con ID: {sensor_id}")
#                         sensor = self.db.query(Sensor).filter(Sensor.id == sensor_id).first()
#                         if not sensor:
#                             logging.info(f"Sensor no encontrado. Creando nuevo sensor: {sensor_id}")
#                             sensor = Sensor(
#                                 id=sensor_id,
#                                 name=f"{device_name}_{param_name}",
#                                 type="sensor",
#                                 active=True
#                             )
#                             self.db.add(sensor)
#             self.db.commit()
#             logging.info("Sensores inicializados correctamente.")
#         except Exception as e:
#             logging.error(f"Error inicializando sensores: {e}")
#             self.db.rollback()

#     def _get_latest_cached(self, sensor_id: str, valid_range: int = None):
#         """
#         Obtiene el valor más reciente de un sensor desde la base de datos.
    
#         Args:
#             sensor_id (str): ID del sensor a consultar.
#             valid_range (int, opcional): Rango de validez en segundos.
    
#         Returns:
#             dict: Datos más recientes del sensor o None si no se encuentran.
#         """
#         try:
#             logging.info(f"Obteniendo datos recientes para el sensor: {sensor_id}")
#             query = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc())
            
#             if valid_range:
#                 from datetime import datetime, timedelta
#                 cutoff_time = datetime.now(timezone.utc) - timedelta(seconds=valid_range)
#                 query = query.filter(Reading.timestamp >= cutoff_time)
            
#             latest_reading = query.first()
#             if latest_reading:
#                 return {
#                     "sensor_id": latest_reading.sensor_id,
#                     "value": latest_reading.value,
#                     "timestamp": latest_reading.timestamp
#                 }
#             logging.info(f"No se encontraron datos recientes para el sensor: {sensor_id}")
#             return None
#         except Exception as e:
#             logging.error(f"Error al obtener datos recientes del sensor {sensor_id}: {e}")
#             return None



#     def _fetch_api_batch(self, params: dict) -> dict:
#         """
#         Realiza una solicitud a la API de Argos para obtener datos en lote.
    
#         Args:
#             params (dict): Parámetros para la solicitud API.
    
#         Returns:
#             dict: Respuesta de la API.
#         """
#         try:
#             url = f"{self.api_base_url}/batch"
#             headers = {
#                 "Content-Type": "application/json",
#                 "Authorization": f"Bearer {self.access_key}"
#             }
#             response = requests.post(url, json=params, headers=headers)
#             response.raise_for_status()
#             return response.json()
#         except requests.RequestException as e:
#             logging.error(f"Error al hacer solicitud a la API de Argos: {e}")
#             raise

#     def _get_api_params(self, start_date, end_date, sensor_ids_param):
#         return {
#             "startDate": start_date.isoformat(),
#             "endDate": end_date.isoformat(),
#             "sensorIds": sensor_ids_param,
#             "access_key": self.access_key
#         }

#     def update_live_data(self):
#         """Actualizar datos en vivo desde la API y guardarlos en la base de datos"""
#         logging.info("Ejecutando job para actualizar datos en vivo...")
#         with get_db() as db:
            
#             system = ArgosSystem(db=db)
#             system.update_live_data()
#         try:
#             live_data = self.fetch_live_data()
#             for sensor_id, data in live_data.items():
#                 if data:
#                     reading = Reading(
#                         id=f"{sensor_id}_{data['lastUpdate']}",
#                         sensor_id=sensor_id,
#                         timestamp=datetime.fromisoformat(data['lastUpdate'].replace('Z', '+00:00')),
#                         value=float(data["value"]),
#                         digital_signature=f"signature_{sensor_id}_{data['lastUpdate']}"
#                     )
#                     self.db.add(reading)
#             self.db.commit()
#             logging.info("Live data updated successfully")
#         except Exception as e:
#             logging.error(f"Error updating live data: {e}")
#             self.db.rollback()

#     def fetch_all_historical_data(self) -> Dict[str, List[Dict]]:
#         """Obtener datos históricos para todos los sensores conocidos."""
#         end_date = datetime.now(timezone.utc)
#         start_date = end_date - timedelta(days=20)
#         results = {}
#         sensors_needing_api = []

#         # Primero intentar obtener datos de la base de datos
#         for sensor_id in VALID_SENSOR_IDS:
#             db_readings = self._get_db_readings(sensor_id, start_date, end_date)
#             if db_readings:
#                 results[sensor_id] = self._format_db_readings(sensor_id, db_readings)
#             else:
#                 sensors_needing_api.append(sensor_id)

#         if sensors_needing_api:
#             results.update(self._fetch_historical_data_from_api(sensors_needing_api, start_date, end_date))

#         return results

#     def _get_db_readings(self, sensor_id: str, start_date: datetime, end_date: datetime) -> List[Reading]:
#         """Obtener lecturas de la base de datos para un sensor específico."""
#         try:
#             return (
#                 self.db.query(Reading)
#                 .filter(
#                     Reading.sensor_id == sensor_id,
#                     Reading.timestamp >= start_date,
#                     Reading.timestamp <= end_date
#                 )
#                 .order_by(Reading.timestamp.desc())
#                 .all()
#             )
#         except Exception as e:
#             logging.error(f"Error consultando la base de datos para {sensor_id}: {e}")
#             return []

#     def _format_db_readings(self, sensor_id: str, readings: List[Reading]) -> List[Dict]:
#         """Formatear lecturas de la base de datos."""
#         return [
#             {
#                 "time": reading.timestamp.isoformat(),
#                 "value": float(reading.value),
#                 "status": self._get_status(sensor_id, float(reading.value))
#             }
#             for reading in readings
#         ]

#     def _fetch_historical_data_from_api(self, sensor_ids: List[str], start_date: datetime, end_date: datetime) -> Dict[str, List[Dict]]:
#         """Obtener datos históricos desde la API para una lista de sensores."""
#         results = {}
#         batch_size = 3
#         for i in range(0, len(sensor_ids), batch_size):
#             batch_sensors = sensor_ids[i:i + batch_size]
#             sensor_ids_param = ",".join(batch_sensors)
#             url = f"{self.api_base_url}/system/{self.system_id}/log"
#             params = {
#                 "access_key": self.access_key,
#                 "startdate": start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
#                 "enddate": end_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
#                 "sensorid": sensor_ids_param,
#                 "limitrows": 2000,
#                 "sortorder": "desc"
#             }
#             try:
#                 response = requests.get(url, params=params, timeout=30)
#                 if response.status_code == 404:
#                     self._fetch_individual_sensor_data(batch_sensors, start_date, end_date, results)
#                 else:
#                     response.raise_for_status()
#                     data = response.json()
#                     for sensor_id in batch_sensors:
#                         sensor_data = [reading for reading in data if str(reading.get("sensorId")) == sensor_id]
#                         if sensor_data:
#                             self._save_historical_data(sensor_id, sensor_data)
#                             results[sensor_id] = self._format_api_readings(sensor_id, sensor_data)
#             except requests.RequestException as e:
#                 logging.error(f"Error obteniendo datos históricos para el lote: {e}")
#                 for sensor_id in batch_sensors:
#                     results[sensor_id] = []
#         return results




#     async def get_sensor_readings(
#         self,
#         sensor_id: str,
#         start_date: datetime,
#         end_date: datetime
#     ) -> List[Reading]:
#         """
#         Obtiene las lecturas de un sensor en un rango de fechas.
#         """
#         return (
#             self.db.query(SensorReading)
#             .filter(
#                 SensorReading.sensor_id == sensor_id,
#                 SensorReading.timestamp >= start_date,
#                 SensorReading.timestamp <= end_date
#             )
#             .order_by(SensorReading.timestamp)
#             .all()
#         )

#     async def get_alarms(
#         self,
#         start_date: datetime,
#         end_date: datetime
#     ) -> List[Alarm]:
#         """
#         Obtiene las alarmas en un rango de fechas.
#         """
#         return (
#             self.db.query(Alarm)
#             .filter(
#                 Alarm.timestamp >= start_date,
#                 Alarm.timestamp <= end_date
#             )
#             .order_by(Alarm.timestamp)
#             .all()
#         )

#     def _fetch_individual_sensor_data(self, sensor_ids: List[str], start_date: datetime, end_date: datetime, results: Dict):
#         """Obtener datos históricos para sensores individuales desde la API."""
#         for sensor_id in sensor_ids:
#             single_url = f"{self.api_base_url}/system/{self.system_id}/log/{sensor_id}"
#             single_params = {
#                 "access_key": self.access_key,
#                 "startdate": start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
#                 "enddate": end_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
#                 "limitrows": 2000,
#                 "sortorder": "desc"
#             }
#             try:
#                 single_response = requests.get(single_url, params=single_params, timeout=30)
#                 if single_response.status_code == 200:
#                     data = single_response.json()
#                     sensor_data = data["logParameter"] if isinstance(data, dict) and "logParameter" in data else data if isinstance(data, list) else []
#                     if sensor_data:
#                         self._save_historical_data(sensor_id, sensor_data)
#                         results[sensor_id] = self._format_api_readings(sensor_id, sensor_data)
#             except requests.RequestException as e:
#                 logging.error(f"Error obteniendo datos para sensor individual {sensor_id}: {e}")
#                 results[sensor_id] = []

#     def _format_api_readings(self, sensor_id: str, readings: List[Dict]) -> List[Dict]:
#         """Formatear lecturas de la API."""
#         return [
#             {
#                 "time": reading["timestamp"],
#                 "value": float(reading["value"]),
#                 "status": self._get_status(sensor_id, float(reading["value"]))
#             }
#             for reading in readings
#         ]

#     def _get_status(self, sensor_id: str, value: float) -> str:
#         """Determinar el estado del sensor basado en su valor."""
#         if "PSI" in sensor_id:
#             return "normal" if 0 <= value <= 100 else "warning"
#         elif "TEMP" in sensor_id.upper():
#             return "normal" if -10 <= value <= 30 else "warning"
#         elif "AMPS" in sensor_id.upper():
#             return "normal" if 0 <= value <= 50 else "warning"
#         elif "HZ" in sensor_id.upper():
#             return "normal" if 0 <= value <= 60 else "warning"
#         return "normal" if 0 <= value <= 100 else "warning"

#     def _save_historical_data(self, sensor_id: str, historical_data: List[Dict]):
#         """Guardar datos históricos en la base de datos."""
#         try:
#             batch_size = 100
#             for i in range(0, len(historical_data), batch_size):
#                 batch = historical_data[i:i + batch_size]
#                 for data in batch:
#                     reading = Reading(
#                         id=f"{sensor_id}_{data['timestamp']}",
#                         sensor_id=sensor_id,
#                         timestamp=datetime.fromisoformat(data['timestamp'].replace('Z', '+00:00')),
#                         value=float(data['value']),
#                         digital_signature=f"signature_{sensor_id}_{data['timestamp']}"
#                     )
#                     self.db.merge(reading)
#                 self.db.commit()
#             logging.info(f"Datos guardados exitosamente para {sensor_id}")
#         except Exception as e:
#             logging.error(f"Error al guardar datos históricos en DB para {sensor_id}: {e}")
#             self.db.rollback()

#     def get_sensor_info(self, sensor_id: str) -> Optional[Dict]:
#         """Obtener información de un sensor específico."""
#         for device_name, parameters in KNOWN_SENSORS.items():
#             for param_name, sensor_ids in parameters.items():
#                 if sensor_id in sensor_ids:
#                     return {
#                         "device": device_name,
#                         "parameter": param_name,
#                         "sensor_id": sensor_id
#                     }
#         return None

#     def get_database_stats(self) -> Dict:
#         """Obtener estadísticas de los datos almacenados en la base de datos."""
#         stats = {}
#         try:
#             for sensor_id in VALID_SENSOR_IDS:
#                 total_readings = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).count()
#                 if total_readings > 0:
#                     first_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.asc()).first()
#                     last_reading = self.db.query(Reading).filter(Reading.sensor_id == sensor_id).order_by(Reading.timestamp.desc()).first()
#                     sensor_info = self.get_sensor_info(sensor_id)
#                     stats[sensor_id] = {
#                         "total_readings": total_readings,
#                         "first_reading_time": first_reading.timestamp.isoformat() if first_reading else None,
#                         "last_reading_time": last_reading.timestamp.isoformat() if last_reading else None,
#                         "last_value": last_reading.value if last_reading else None,
#                         "device": sensor_info["device"] if sensor_info else "Unknown",
#                         "parameter": sensor_info["parameter"] if sensor_info else "Unknown"
#                     }
#                 else:
#                     stats[sensor_id] = {
#                         "total_readings": 0,
#                         "first_reading_time": None,
#                         "last_reading_time": None,
#                         "last_value": None,
#                         "device": "Unknown",
#                         "parameter": "Unknown"
#                     }
#             return stats
#         except Exception as e:
#             logging.error(f"Error obteniendo estadísticas de la base de datos: {e}")
#             return {}

#     def _get_random_metrics(self) -> Dict:
#         """Generar métricas aleatorias para batería y señal."""
#         return {
#             "battery": round(uniform(60, 95), 2),
#             "signal": round(uniform(60, 85), 2)
#         }

#     def fetch_live_data(self) -> dict:
#         """
#         Obtiene datos en vivo de todos los sensores.

#         Returns:
#             dict: Datos de todos los sensores.
#         """
#         try:
#             # Obtener todos los sensores activos
#             sensors = self.db.query(Sensor).filter(Sensor.active == True).all()
#             if not sensors:
#                 return {}

#             # Preparar parámetros para la API
#             sensor_ids = [str(sensor.id) for sensor in sensors]
#             params = self._get_api_params(
#                 start_date=datetime.now(timezone.utc) - timedelta(minutes=5),
#                 end_date=datetime.now(timezone.utc),
#                 sensor_ids_param=",".join(sensor_ids)
#             )

#             # Hacer la solicitud a la API
#             response = self._fetch_api_batch(params)
#             if not response.get("success"):
#                 logging.error(f"Error en la respuesta de la API: {response.get('error')}")
#                 return {}

#             # Procesar los datos
#             data = {}
#             for reading in response.get("data", []):
#                 sensor_id = reading.get("sensorId")
#                 if sensor_id:
#                     data[sensor_id] = {
#                         "value": reading.get("value"),
#                         "timestamp": datetime.fromisoformat(reading.get("timestamp"))
#                     }
#             return data

#         except Exception as e:
#             logging.error(f"Error al obtener datos en vivo: {e}")
#             return {}
#     def _fetch_individual_live_data(self, sensor_ids: List[str], start_date: datetime, end_date: datetime, results: Dict):
#         """Obtener datos en vivo para sensores individuales desde la API."""
#         for sensor_id in sensor_ids:
#             single_url = f"{self.api_base_url}/system/{self.system_id}/log/{sensor_id}"
#             single_params = self._get_api_params(start_date, end_date, sensor_id)  # Pasa sensor_id como sensor_ids_param
#             try:
#                 single_response = requests.get(single_url, params=single_params, timeout=60)
#                 if single_response.status_code == 200:
#                     data = single_response.json()
#                     results[sensor_id] = self._process_single_sensor_response(sensor_id, data, start_date, end_date)
#                 else:
#                     logging.warning(f"Respuesta no exitosa para sensor {sensor_id}: {single_response.status_code}")
#                     results[sensor_id] = None
#             except requests.RequestException as e:
#                 logging.error(f"Error obteniendo datos en vivo para sensor {sensor_id}: {e}")
#                 results[sensor_id] = None

#     def _process_single_sensor_response(self, sensor_id: str, response_data: Dict, start_date: datetime, end_date: datetime) -> Optional[Dict]:
#         """Procesar la respuesta de un sensor individual."""
#         if isinstance(response_data, dict) and "logParameter" in response_data:
#             sensor_data = response_data["logParameter"]
#         else:
#             sensor_data = response_data if isinstance(response_data, list) else []
        
#         if not sensor_data:
#             logging.warning(f"No se encontraron datos en vivo para el sensor {sensor_id}")
#             return None
            
#         latest_reading = sensor_data[0]
#         value = float(latest_reading["value"])
#         sensor_info = self.get_sensor_info(sensor_id)
#         metrics = self._get_random_metrics()
#         limits = self._get_sensor_limits(sensor_id)
        
#         status = "warning" if value < limits["minValue"] or value > limits["maxValue"] else "normal"
        
#         return {
#             "sensor_id": sensor_id,
#             "name": sensor_info.get("parameter", "Unknown"),
#             "value": value,
#             "status": status,
#             "battery": metrics["battery"],
#             "signal": metrics["signal"],
#             "unit": self._get_unit_by_param(sensor_info.get("parameter", "")),
#             "lastUpdate": latest_reading["timestamp"],
#             "minValue": limits["minValue"],
#             "maxValue": limits["maxValue"]
#         }

#     def _get_sensor_limits(self, sensor_id: str) -> Dict:
#         """Obtener límites min/max según el tipo de sensor."""
#         if "TEMP" in sensor_id:
#             return {"minValue": -30.0, "maxValue": 10.0}
#         elif "PSI" in sensor_id or "SUCCION" in sensor_id:
#             return {"minValue": 0.0, "maxValue": 150.0}
#         elif "AMPS" in sensor_id:
#             return {"minValue": 0.0, "maxValue": 30.0}
#         elif "VELOCIDAD" in sensor_id:
#             return {"minValue": 0.0, "maxValue": 100.0}
#         else:
#             return {"minValue": 0.0, "maxValue": 100.0}

#     def _get_unit_by_param(self, param_name: str) -> str:
#         """Obtener la unidad de medida basada en el nombre del parámetro."""
#         unit_map = {
#             "SUCCION": "PSI",
#             "CONSUMO_AMPS": "AMPS",
#             "VELOCIDAD": "Hz",
#             "TEMP_AIRE": "°C",
#             "SETPOINT TEMP": "°C"
#         }
#         return unit_map.get(param_name, "")

#     def calculate_hourly_averages(self):
#         """Calcula los promedios horarios de los sensores"""
#         try:
#             # Obtener todos los sensores
#             sensors = self.db.query(Sensor).all()
            
#             for sensor in sensors:
#                 # Obtener datos del último día
#                 now = datetime.now()
#                 start_of_day = datetime(now.year, now.month, now.day)
                
#                 # Consultar datos del sensor en el último día
#                 readings = self.db.query(SensorReading).filter(
#                     SensorReading.sensor_id == sensor.id,
#                     SensorReading.timestamp >= start_of_day
#                 ).order_by(SensorReading.timestamp).all()
                
#                 if not readings:
#                     continue
                
#                 # Agrupar por hora y calcular promedios
#                 hourly_averages = {}
#                 for reading in readings:
#                     hour = reading.timestamp.hour
#                     if hour not in hourly_averages:
#                         hourly_averages[hour] = {
#                             'count': 0,
#                             'sum': 0
#                         }
#                     hourly_averages[hour]['count'] += 1
#                     hourly_averages[hour]['sum'] += reading.value
                
#                 # Guardar promedios horarios
#                 for hour, data in hourly_averages.items():
#                     average = data['sum'] / data['count']
#                     hourly_avg = HourlyAverage(
#                         sensor_id=sensor.id,
#                         hour=hour,
#                         average_value=average,
#                         date=now.date()
#                     )
#                     self.db.add(hourly_avg)
            
#             self.db.commit()
#             logging.info("Promedios horarios calculados exitosamente")
            
#         except Exception as e:
#             self.db.rollback()
#             logging.error(f"Error calculando promedios horarios: {str(e)}")
#             raise

# def update_live_data_job():
#     with get_db() as db:  # Obtén la sesión de la base de datos
#         system = ArgosSystem(db=db)  # Asegúrate de pasar la sesión de la base de datos
#         system.update_live_data()  # Llama al método para actualizar datos en vivo


# # Iniciar el scheduler
# scheduler.add_job(update_live_data_job, 'interval', minutes=30)
# scheduler.add_job(lambda: ArgosSystem(db=next(get_db())).calculate_hourly_averages(), 'cron', hour=0, minute=0)
# scheduler.start()   
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
