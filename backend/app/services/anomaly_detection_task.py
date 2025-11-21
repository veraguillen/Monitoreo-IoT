import logging
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.models.reading import Reading
from app.models.reading_anomaly import ReadingAnomaly
from app.services.anomaly_detection_service import predict_anomaly
from app.core.ml_config import MIN_CONTEXT_POINTS_FOR_PREDICTION, SCHEDULER_LOOKBACK_MINUTES
from datetime import datetime, timedelta, timezone
import pandas as pd
from sqlalchemy import desc, not_, exists
import sys


logger = logging.getLogger(f"anomaly_task.{__name__}")
if not logger.hasHandlers():
     log_formatter = logging.Formatter('%(asctime)s - %(levelname)s - [%(name)s] - %(message)s')
     stream_handler = logging.StreamHandler(sys.stdout)
     stream_handler.setFormatter(log_formatter)
     logger.addHandler(stream_handler)
     logger.setLevel(logging.INFO)
     logger.propagate = False


def check_recent_readings_for_anomalies():
    """
    Tarea programada para buscar lecturas recientes sin análisis de anomalías,
    obtener su contexto, predecir y guardar el resultado en la tabla ReadingAnomaly.
    """
    logger.info("SCHEDULER TASK: Iniciando tarea de detección de anomalías...")
    db: Session = SessionLocal()
    if not db:
        logger.error("SCHEDULER TASK: No se pudo obtener sesión de BD.")
        return

    processed_count = 0
    error_count = 0
    anomalies_found_in_run = 0
    try:
        # 1. Encontrar lecturas recientes no analizadas
        cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=SCHEDULER_LOOKBACK_MINUTES)
        logger.debug(f"Buscando lecturas desde: {cutoff_time}")

        # Query para Opción B: Buscar lecturas SIN entrada en reading_anomalies
        subquery = exists().where(ReadingAnomaly.reading_id == Reading.id)
        unchecked_readings_query = db.query(Reading).filter(
            Reading.timestamp >= cutoff_time,
            not_(subquery)
        ).order_by(Reading.sensor_id, Reading.timestamp)

        unchecked_readings = unchecked_readings_query.all()
        logger.info(f"SCHEDULER TASK: Se encontraron {len(unchecked_readings)} lecturas recientes no analizadas.")

        if not unchecked_readings:
            return 

        # Agrupar por sensor para eficiencia
        readings_by_sensor = {}
        for r in unchecked_readings:
            if r.sensor_id not in readings_by_sensor: readings_by_sensor[r.sensor_id] = []
            readings_by_sensor[r.sensor_id].append(r)

        # 2. Procesar cada sensor con lecturas nuevas
        for sensor_id, readings_to_check in readings_by_sensor.items():
            if not readings_to_check: continue
            logger.info(f"SCHEDULER TASK: Procesando {len(readings_to_check)} lecturas para sensor {sensor_id}...")

            # Obtener contexto histórico inicial para el primer punto a verificar
            first_timestamp_to_check = min(r.timestamp for r in readings_to_check)
            historical_context_objs = db.query(Reading).filter(
                Reading.sensor_id == sensor_id,
                Reading.timestamp < first_timestamp_to_check
            ).order_by(desc(Reading.timestamp)).limit(MIN_CONTEXT_POINTS_FOR_PREDICTION - 1).all() # -1 porque añadiremos el actual

            historical_context_list = [
                {'sensor_id': h.sensor_id, 'timestamp': h.timestamp, 'value': float(h.value)}
                for h in reversed(historical_context_objs) # Ordenar cronológicamente
            ]
            df_history = pd.DataFrame(historical_context_list)


            # Procesar cada lectura nueva para este sensor
            for reading_obj in readings_to_check:
                processed_count += 1

                # Construir DataFrame de contexto (historia + punto actual)
                current_point_df = pd.DataFrame([{
                    'sensor_id': reading_obj.sensor_id,
                    'timestamp': reading_obj.timestamp,
                    'value': float(reading_obj.value) # Asegurar float
                }])
                df_context_full = pd.concat([df_history, current_point_df], ignore_index=True)

                # Preparar DataFrame para la función de predicción
                try:
                    df_context_full['timestamp'] = pd.to_datetime(df_context_full['timestamp'], errors='coerce', utc=True)
                    # Eliminar filas con NaNs SOLO en este contexto temporal antes de predecir
                    df_context_full.dropna(subset=['timestamp', 'value'], inplace=True)
                    if len(df_context_full) < MIN_CONTEXT_POINTS_FOR_PREDICTION:
                         logger.warning(f"Contexto insuficiente ({len(df_context_full)} < {MIN_CONTEXT_POINTS_FOR_PREDICTION}) después de NaNs para {sensor_id} @ {reading_obj.timestamp}. Saltando.")
                         error_count += 1
                         continue # Saltar si no hay suficiente historia después de limpiar NaNs
                    # Establecer índice después de asegurar que hay suficientes puntos
                    df_context_full.set_index('timestamp', inplace=True)
                    df_context_full.sort_index(inplace=True)
                    df_context_full.index.name = 'timestamp_idx' # Renombrar por consistencia con el servicio

                except Exception as e_df_prep:
                     logger.error(f"Error preparando contexto para {sensor_id} @ {reading_obj.timestamp}: {e_df_prep}")
                     error_count += 1
                     continue # Saltar a la siguiente lectura

                # 3. Realizar Predicción
                prediction, score = predict_anomaly(sensor_id, df_context_full)

                # 4. Guardar Resultado (Opción B: Insertar en reading_anomalies)
                if prediction == -1: # Solo registrar si es anomalía
                    try:
                        # Verificar si ya existe para evitar error UNIQUE si la tarea se ejecuta muy rápido o se solapa
                        exists_check = db.query(ReadingAnomaly.id).filter(ReadingAnomaly.reading_id == reading_obj.id).scalar() is not None
                        if not exists_check:
                            anomaly_record = ReadingAnomaly(
                                reading_id=reading_obj.id, 
                                anomaly_model_version="IF_0.5_v1", 
                                anomaly_score=score,
                                prediction_timestamp=reading_obj.timestamp,
                            )
                            db.add(anomaly_record)
                            # Commit se hará al final del sensor
                            logger.info(f"  -> ANOMALÍA DETECTADA y registrada para Sensor {sensor_id} @ {reading_obj.timestamp}: Score={score:.3f}")
                            anomalies_found_in_run += 1
                        else:
                            logger.debug(f"Registro de anomalía para Reading ID {reading_obj.id} ya existía. Omitiendo inserción.")
                    except Exception as e_insert_anomaly:
                         logger.error(f"Error insertando en ReadingAnomaly para Reading ID {reading_obj.id}: {e_insert_anomaly}")
                         error_count += 1

                elif prediction == 1:
                    logger.debug(f"  -> Sensor {sensor_id} @ {reading_obj.timestamp}: Normal (Score={score:.3f})")
                else: # prediction is None
                    logger.warning(f"  -> Falló la predicción para Sensor {sensor_id} @ {reading_obj.timestamp}. No se registró anomalía.")
                    error_count += 1

                # Actualizar df_history para la siguiente iteración: eliminar la fila más antigua
                # y añadir la actual (convertida de nuevo a diccionario)
                # Asegurarse de que df_history mantenga el tamaño máximo necesario
                new_history_entry = {'sensor_id': reading_obj.sensor_id, 'timestamp': reading_obj.timestamp, 'value': float(reading_obj.value)}
                temp_df = pd.DataFrame([new_history_entry]) # Convertir a DataFrame para concatenar fácilmente
                df_history = pd.concat([df_history, temp_df], ignore_index=True).tail(MIN_CONTEXT_POINTS_FOR_PREDICTION)


            # Commit DESPUÉS de procesar todas las lecturas de UN sensor
            try:
                 logger.debug(f"Intentando commit para sensor {sensor_id}...")
                 db.commit()
                 logger.info(f"Cambios confirmados para sensor {sensor_id}.")
            except Exception as e_commit:
                 logger.error(f"Error haciendo commit para sensor {sensor_id}: {e_commit}", exc_info=True)
                 db.rollback() # Revertir todos los cambios para este sensor si falla el commit final
                 error_count += len(readings_to_check) # Marcar todos como error si falla el commit

    except Exception as e:
        logger.error(f"SCHEDULER TASK: Error general en la tarea de detección: {e}", exc_info=True)
        if db: db.rollback() # Revertir cambios si hubo error general
        # Contar todos los no procesados como error si falló antes del bucle principal
        if 'unchecked_readings' in locals() and processed_count == 0:
            error_count = len(unchecked_readings)
    finally:
        if db:
            db.close() # Siempre cerrar la sesión
            logger.info("SCHEDULER TASK: Sesión de BD cerrada.")
        logger.info(f"SCHEDULER TASK: Tarea completada. Procesados: {processed_count}, Errores: {error_count}, Nuevas Anomalías Registradas: {anomalies_found_in_run}")

