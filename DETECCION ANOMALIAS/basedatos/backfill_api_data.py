# -*- coding: utf-8 -*-
import psycopg2
import psycopg2.extras # Para usar execute_batch (más eficiente)
import os
from dotenv import load_dotenv
import sys
import requests
from datetime import datetime, timedelta, timezone
import time
import logging
from typing import List, Tuple, Optional, Dict # Para type hints (buena práctica)
from urllib.parse import urlencode # Para construir query strings

# --- Configuración de Logging ---
# Configura cómo se mostrarán los mensajes de progreso y error
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
        # Puedes añadir logging.FileHandler('backfill.log', encoding='utf-8') para guardar en archivo
    ]
)

# --- Cargar variables de entorno ---
# Busca un archivo .env en el directorio actual o superior y carga las variables
# override=True asegura que las variables del .env tengan prioridad sobre las del sistema
try:
    if load_dotenv(override=True):
        logging.info("Variables de entorno cargadas desde archivo .env.")
    else:
        logging.warning("Archivo .env no encontrado o vacío. Se usarán variables de entorno del sistema si existen.")
except Exception as e_dotenv:
    logging.error(f"Error al cargar .env: {e_dotenv}")

# --- Constantes y Configuración ---
# Define DIRECTAMENTE la lista de sensores para los que quieres el backfill
VALID_SENSOR_IDS = [
    "112598.0.198384", "113104.0.198385", "113105.0.198386", "112599.0.200746",
    "112599.0.198406", "112599.0.198405", "112598.0.198381", "112599.0.199101",
    "112599.0.198398", "112599.0.197737"
]
logging.info(f"Se procesarán los siguientes {len(VALID_SENSOR_IDS)} sensores específicos: {VALID_SENSOR_IDS}")

# --- Parámetros de Configuración Leídos del Entorno ---
SYSTEM_ID = os.getenv('SYSTEM_ID')
ACCESS_KEY = os.getenv('ACCESS_KEY')
API_BASE_URL_TEMPLATE = os.getenv('API_BASE_URL_TEMPLATE', "https://api.netbiter.net/operation/v1/rest/json/system/{systemid}/log/{sensorid}")
DB_HOST = os.getenv('DB_HOST')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')
DB_SSLMODE = os.getenv('DB_SSLMODE', 'require')

# --- Parámetros del Backfill (Ajustables) ---
MONTHS_TO_BACKFILL = 6 # Cuántos meses de historial solicitar
API_LIMIT_ROWS = 750 # Límite máximo de filas por llamada según documentación
# CHUNK_TIME_DELTA no es necesario si la paginación por timestamp funciona bien
API_CALL_DELAY_SECONDS = 1 # Pausa corta entre llamadas
DB_BATCH_SIZE = 500 # Registros a insertar en BD a la vez
MAX_API_ATTEMPTS_PER_CALL = 4 # Reintentos por llamada API

# --- Verificar configuración esencial ---
required_configs = {'SYSTEM_ID': SYSTEM_ID, 'ACCESS_KEY': ACCESS_KEY, 'DB_HOST': DB_HOST, 'DB_NAME': DB_NAME, 'DB_USER': DB_USER, 'DB_PASSWORD': DB_PASSWORD}
missing_configs = [k for k, v in required_configs.items() if v is None]
if missing_configs:
    logging.error(f"Error: Faltan las siguientes variables de entorno obligatorias: {', '.join(missing_configs)}")
    sys.exit(1) # Salir si faltan credenciales/configuración esencial

# --- Conexión a la Base de Datos (Parámetros) ---
db_params = {'host': DB_HOST, 'port': DB_PORT, 'database': DB_NAME, 'user': DB_USER, 'password': DB_PASSWORD, 'sslmode': DB_SSLMODE}
conn = None # Variable de conexión global para poder cerrarla en finally

# --- Función para llamar a la API (GET con limitrows y formato fecha Z) ---
def fetch_sensor_log_page(system_id: str, sensor_id: str, access_key: str, start_dt: datetime, end_dt: datetime) -> Optional[List[Dict]]:
    """Llama a la API usando GET para obtener UNA PÁGINA del log de UN sensor."""
    api_url = API_BASE_URL_TEMPLATE.format(systemid=system_id, sensorid=sensor_id)

    # Formato de fecha YYYY-MM-DDTHH:MM:SSZ exigido por la documentación
    start_str = start_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
    end_str = end_dt.strftime('%Y-%m-%dT%H:%M:%SZ')

    query_params = {
        'accesskey': access_key,
        'startdate': start_str,
        'enddate': end_str,
        'limitrows': API_LIMIT_ROWS, # Incluir siempre el límite
        'sortorder': 'asc'        # Pedir ascendente para facilitar paginación por tiempo
    }

    # Construir URL completa con query string codificada correctamente
    full_url = f"{api_url}?{urlencode(query_params)}"
    logging.info(f"Llamando API (GET): sensor={sensor_id}, start={start_str}, end={end_str}, limit={API_LIMIT_ROWS}")
    logging.debug(f"URL: {full_url}") # Loguear URL completa si level=DEBUG

    headers = {"Accept": "application/json"} # Asegurarse de pedir JSON
    try:
        # Realizar la solicitud GET
        response = requests.get(full_url, headers=headers, timeout=90) # Timeout más largo
        response.raise_for_status() # Lanza excepción para 4xx/5xx
        logging.debug(f"Respuesta API OK (status {response.status_code}) para sensor {sensor_id}.")
        # Verificar si la respuesta está vacía antes de intentar decodificar JSON
        if not response.content:
             logging.warning(f"Respuesta API vacía (status {response.status_code}) para sensor {sensor_id}.")
             # Devolver lista vacía en el formato esperado por el procesador
             return []
        # Si hay contenido, intentar decodificar como JSON
        return response.json()
    except requests.exceptions.JSONDecodeError as json_err:
        logging.error(f"Error decodificando JSON de API para sensor {sensor_id}: {json_err}")
        logging.error(f"Respuesta recibida (parcial): {response.text[:500]}")
        return None # Indicar fallo
    except requests.exceptions.Timeout:
        logging.error(f"Timeout API (GET) para sensor {sensor_id} ({start_str} a {end_str})")
        return None
    except requests.exceptions.HTTPError as http_err:
        logging.error(f"Error HTTP {http_err.response.status_code} API (GET) para sensor {sensor_id}: {http_err}")
        try: logging.error(f"Respuesta API (error HTTP): {http_err.response.text[:500]}")
        except Exception: pass
        if http_err.response.status_code == 400: logging.error("-> Error 400 sugiere revisar formato de fechas, IDs o parámetros en la URL.")
        return None
    except requests.exceptions.RequestException as req_err:
        logging.error(f"Error Red/Conexión API (GET) para sensor {sensor_id}: {req_err}")
        return None
    except Exception as e:
        logging.error(f"Error inesperado llamando API (GET) para sensor {sensor_id}: {e}")
        return None

# --- Función para procesar la respuesta API (CORREGIDA para respuesta directa de lista) ---
def process_sensor_log_response(api_response: Optional[List[Dict]], sensor_id_request: str) -> Tuple[List[Tuple], Optional[datetime]]:
    """
    Procesa la respuesta JSON (esperada como LISTA directa) del log de un sensor.
    Formato de tupla: (reading_id, sensor_id, timestamp_dt, value_float, digital_signature) <-- CONTIENE reading_id
    Devuelve: Lista de tuplas procesadas y el último timestamp procesado (para paginación).
    """
    processed_data = []
    last_timestamp_dt = None # Para la paginación

    if not isinstance(api_response, list):
        if api_response is None: logging.error(f"Se recibió None como respuesta de API para sensor {sensor_id_request}. No se puede procesar.")
        else: logging.warning(f"Respuesta API no es una lista como se esperaba para sensor {sensor_id_request}: {type(api_response)} - {str(api_response)[:500]}")
        return [], None # Devuelve vacío si no es una lista o es None

    readings_list = api_response # La respuesta YA ES la lista
    logging.info(f"API devolvió {len(readings_list)} registros para sensor {sensor_id_request} en esta página.")

    # Procesar cada registro de la lista
    for reading in readings_list:
        if not isinstance(reading, dict):
            logging.warning(f"Elemento inesperado en la lista, no es un diccionario: {reading}")
            continue # Saltar este elemento y seguir con el próximo
        try:
            # Extraer valores (asumiendo claves 'timestamp' y 'value' según documentación)
            timestamp_str = reading.get('timestamp')
            value_str = reading.get('value')

            # Validar que los campos esenciales existan en este diccionario
            if not all([timestamp_str, value_str]):
                logging.warning(f"Registro API incompleto (faltan timestamp o value), saltando: {reading}")
                continue

            # Convertir timestamp a datetime con timezone UTC
            try:
                # Reemplazar Z con +00:00 y asegurar timezone UTC
                timestamp_dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00')).astimezone(timezone.utc)
            except ValueError as e_ts:
                 logging.warning(f"Timestamp inválido '{timestamp_str}', saltando registro. Error: {e_ts}")
                 continue

            # Convertir valor a float
            try:
                value_float = float(value_str)
            except (ValueError, TypeError):
                logging.warning(f"Valor no numérico '{value_str}' para sensor {sensor_id_request}, saltando registro.")
                continue

            # Crear el ID único (character varying) que es la PK real de la tabla
            reading_id = f"{sensor_id_request}_{timestamp_dt.isoformat()}"
            # Crear la firma digital simple (o None si la columna lo permite)
            digital_signature = f"signature_{reading_id}"
            # digital_signature = None # Descomentar si la columna 'digital_signature' permite NULL

            # Crear la tupla con los 5 VALORES para el INSERT
            processed_data.append((
                reading_id,           # 1 -> id (character varying)
                sensor_id_request,    # 2 -> sensor_id (character varying)
                timestamp_dt,         # 3 -> timestamp (timestamp with time zone)
                value_float,          # 4 -> value (double precision)
                digital_signature     # 5 -> digital_signature (character varying)
            ))
            last_timestamp_dt = timestamp_dt # Guardar último timestamp para paginación
        except Exception as e_proc:
            logging.error(f"Error procesando registro API individual: {reading} - Error: {e_proc}")
            # Continuar con el siguiente registro en lugar de detener todo

    logging.info(f"Se procesaron {len(processed_data)} registros válidos para sensor {sensor_id_request}.")
    # Devolver la lista procesada y el último timestamp
    return processed_data, last_timestamp_dt

# --- Función Principal del Backfill (GET, Paginación por Tiempo, INSERT Corregido para PK 'id') ---
def run_backfill_get_paginated():
    global conn # Declarar conn como global para poder cerrarla en finally
    conn = None # Asegurar que conn está definido al inicio
    total_fetched_api = 0         # Contador total de registros obtenidos de la API
    total_rows_affected_db = 0    # Contador total de filas afectadas en la BD (insertadas + ignoradas)

    # Definir rango TOTAL del backfill
    end_date_global = datetime.now(timezone.utc)
    start_date_global = end_date_global - timedelta(days=30 * MONTHS_TO_BACKFILL) # Cálculo aproximado
    logging.info(f"Iniciando backfill TOTAL: {start_date_global.date()} a {end_date_global.date()}")

    try:
        # --- Conectar a la BD (una sola vez al inicio) ---
        logging.info("Conectando a la base de datos PostgreSQL...")
        conn = psycopg2.connect(**db_params)
        conn.autocommit = False # Controlar transacciones manualmente
        logging.info("Conexión a BD exitosa.")

        # --- BUCLE EXTERNO 1: Iterar sobre cada SENSOR de interés ---
        for sensor_id in VALID_SENSOR_IDS:
            logging.info(f"\n========== Procesando Sensor: {sensor_id} ==========")
            # Iniciar el tiempo para este sensor desde el inicio global del backfill
            current_page_start_dt = start_date_global
            sensor_total_fetched = 0
            sensor_total_affected = 0

            # --- BUCLE EXTERNO 2: Paginación basada en tiempo para ESTE SENSOR ---
            while current_page_start_dt < end_date_global:
                # La fecha final para la llamada API es siempre la global para asegurar que capturamos todo el rango
                current_api_end_dt = end_date_global
                logging.info(f"\n--- Solicitando página para Sensor {sensor_id} desde {current_page_start_dt.strftime('%Y-%m-%dT%H:%M:%SZ')} ---")

                api_attempts = 0
                api_response = None # Reiniciar respuesta

                # --- BUCLE INTERNO PARA REINTENTOS API ---
                while api_attempts < MAX_API_ATTEMPTS_PER_CALL:
                    api_response = fetch_sensor_log_page(
                        SYSTEM_ID, sensor_id, ACCESS_KEY,
                        current_page_start_dt,
                        current_api_end_dt
                    )
                    time.sleep(API_CALL_DELAY_SECONDS) # Pausa después de CADA intento
                    if api_response is not None: # API respondió (éxito o error JSON manejable)
                        break # Salir del bucle de reintentos
                    else: # API falló completamente (timeout, error HTTP no JSON, etc.)
                        api_attempts += 1
                        logging.error(f"Fallo {api_attempts}/{MAX_API_ATTEMPTS_PER_CALL} en llamada API para sensor {sensor_id}. Reintentando tras pausa...")
                        if api_attempts < MAX_API_ATTEMPTS_PER_CALL:
                            time.sleep(5 * api_attempts) # Pausa incremental
                        else:
                            logging.error(f"Máx reintentos API alcanzado para sensor {sensor_id} desde {current_page_start_dt}. Saltando esta página/resto del sensor.")
                            # No break aquí, api_response seguirá siendo None

                # Si la API falló todos los reintentos, api_response será None, saltamos al siguiente sensor
                if api_response is None:
                    logging.error(f"No se pudo obtener respuesta de API para sensor {sensor_id} después de {MAX_API_ATTEMPTS_PER_CALL} intentos. Abortando para este sensor.")
                    break # Salir del bucle de paginación (while) para este sensor

                # --- Procesar la respuesta de la página actual ---
                # process_sensor_log_response siempre devuelve dos valores ahora
                batch_data, last_timestamp_in_batch = process_sensor_log_response(api_response, sensor_id)
                total_fetched_api += len(batch_data)
                sensor_total_fetched += len(batch_data)

                # --- Insertar el lote de datos (Query SQL CORREGIDA para PK 'id') ---
                if batch_data:
                    logging.info(f"Intentando insertar/ignorar lote de {len(batch_data)} registros...")
                    try:
                        with conn.cursor() as cur:
                            # INSERT incluye 'id', ON CONFLICT en 'id' (PK)
                            sql_insert = """
                                INSERT INTO public."readings" (id, sensor_id, "timestamp", value, digital_signature)
                                VALUES (%s, %s, %s, %s, %s)
                                ON CONFLICT (id) DO NOTHING;
                            """
                            # Asumiendo que la columna 'id' (character varying) es la PK o tiene UNIQUE constraint

                            affected_count = 0 # Reiniciar contador para este lote
                            # Usar execute_batch si está disponible
                            if hasattr(psycopg2, 'extras') and hasattr(psycopg2.extras, 'execute_batch'):
                                psycopg2.extras.execute_batch(cur, sql_insert, batch_data, page_size=DB_BATCH_SIZE)
                                affected_count = cur.rowcount if cur.rowcount is not None else 0
                                logging.info(f"  psycopg2.extras.execute_batch afectó {affected_count} filas.")
                            else: # Fallback a bucle si no
                                logging.warning("psycopg2.extras.execute_batch no disponible, usando bucle execute (menos eficiente).")
                                for record in batch_data: # record ahora tiene 5 elementos
                                    cur.execute(sql_insert, record)
                                    affected_count += cur.rowcount if cur.rowcount is not None else 0
                                logging.info(f"  Bucle execute afectó {affected_count} filas.")

                            total_rows_affected_db += affected_count
                            sensor_total_affected += affected_count
                        conn.commit() # Commit después de cada página/lote exitoso
                        logging.info(f"  Lote confirmado en BD.")
                    except (Exception, psycopg2.DatabaseError) as db_error:
                        logging.error(f"  ERROR al insertar lote en DB para sensor {sensor_id}: {db_error}", exc_info=True)
                        logging.error(f"  Datos del lote fallido (primeros 2): {batch_data[:2]}") # Loguear inicio del lote
                        conn.rollback() # Deshacer cambios del lote fallido
                        logging.warning("  Lote fallido no insertado. Continuando...")
                        # Considera añadir lógica para guardar batch_data fallido en un archivo
                else:
                    # Esto es normal si la API devuelve una lista vacía [] o no procesó nada
                    logging.info(f"No se procesaron datos válidos en esta página de la API para sensor {sensor_id}.")


                # --- Lógica de Paginación por Tiempo ---
                # Avanzar SOLAMENTE si obtuvimos el número máximo de filas Y un timestamp válido
                if len(batch_data) == API_LIMIT_ROWS and last_timestamp_in_batch is not None:
                    # La nueva fecha de inicio es el timestamp del último registro + un delta mínimo
                    current_page_start_dt = last_timestamp_in_batch + timedelta(microseconds=1)
                    logging.info(f"Se recibieron {API_LIMIT_ROWS} filas (límite). Preparando siguiente página desde {current_page_start_dt.strftime('%Y-%m-%dT%H:%M:%SZ')}")
                else:
                    # Si recibimos menos del límite, o no hubo último timestamp, asumimos fin para este sensor
                    logging.info(f"Se recibieron {len(batch_data)} filas (<{API_LIMIT_ROWS}). Asumiendo fin de datos para sensor {sensor_id}.")
                    break # Salir del bucle de paginación (while) para este sensor

            # --- FIN BUCLE EXTERNO 2 (Paginación por Tiempo) ---
            logging.info(f"Fin del procesamiento para Sensor {sensor_id}. Total procesado para sensor: {sensor_total_fetched}, Filas BD afectadas: {sensor_total_affected}")
        # --- FIN BUCLE EXTERNO 1 (Sensores) ---

        logging.info("\nTodos los sensores procesados.")

    except KeyboardInterrupt:
         logging.warning("\nInterrupción por teclado detectada. Intentando rollback y cierre...")
         if conn: conn.rollback()
    except (Exception, psycopg2.Error) as error:
         # Loguear el traceback completo para errores generales
         logging.error(f"Error general crítico durante el proceso de backfill: {error}", exc_info=True)
         if conn: conn.rollback() # Deshacer cualquier transacción pendiente
    finally:
        # --- Cerrar la conexión a la BD (MUY IMPORTANTE) ---
        if conn is not None:
            try:
                conn.close()
                logging.info("Conexión a PostgreSQL cerrada.")
            except Exception as e_close:
                 logging.error(f"Error al cerrar la conexión a la BD: {e_close}")

    # --- Resumen Final ---
    logging.info(f"\n--- Resumen del Backfill ---")
    logging.info(f"Período Solicitado: {start_date_global.date()} a {end_date_global.date()}")
    logging.info(f"Registros totales obtenidos de API (aprox): {total_fetched_api}")
    logging.info(f"Filas afectadas en BD (INSERTs + CONFLICTs ignorados, aprox): {total_rows_affected_db}")
    logging.info(f"--- Backfill completado ---")

# --- Punto de Entrada ---
if __name__ == "__main__":
    # Recordatorio: Asegúrate de que la columna 'id' (character varying) sea la PK o tenga una UNIQUE constraint
    # en la tabla 'readings' para que ON CONFLICT (id) funcione correctamente.
    logging.info("Iniciando el script de backfill (Método GET, Paginación por Tiempo, PK en 'id')...")
    run_backfill_get_paginated() # Llamar a la función principal