import pandas as pd
import os
import logging
import sys
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib
from typing import Optional, Dict, List, Tuple
from datetime import datetime
import threading
from pathlib import Path 

logger = logging.getLogger(f"ml_service.{__name__}")
if not logger.hasHandlers():
    log_formatter = logging.Formatter('%(asctime)s - %(levelname)s - [%(name)s] - %(message)s')
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(log_formatter)
    logger.addHandler(stream_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

try:
    from app.core import ml_config
except ImportError:
    logger.critical("Fallo crítico al importar ml_config desde app.core. La aplicación no puede continuar sin configuración de ML.")
    sys.exit(1)

models: Dict[str, IsolationForest] = {}
scalers: Dict[str, Optional[StandardScaler]] = {}
models_loaded = False
scalers_loaded = False # Estado separado para scalers
loading_lock = threading.Lock() # Para carga segura en hilos

# --- Función para cargar modelos y scalers (Lazy Loading con Ruta Absoluta) ---
def _load_models_and_scalers():
    """Carga modelos y scalers desde las rutas definidas en ml_config si no están cargados."""
    global models, scalers, models_loaded, scalers_loaded, loading_lock

    # Doble verificación con bloqueo para eficiencia y seguridad en hilos
    if models_loaded and scalers_loaded:
        return True

    with loading_lock:
        # Volver a verificar dentro del lock por si otro hilo lo cargó mientras esperaba
        if models_loaded and scalers_loaded:
            return True

        logging.info("--- Iniciando carga de modelos y scalers (Lazy Loading) ---")
        local_models_loaded = False # Usar variables locales para estado de esta carga
        local_scalers_loaded = False

        try:
            absolute_model_path = ml_config.MODEL_SAVE_PATH
            absolute_scaler_path = ml_config.SCALER_SAVE_PATH

            # Cargar Modelos
            logging.info(f"Buscando modelo en ruta: {absolute_model_path}")
            if os.path.exists(absolute_model_path):
                models_temp = joblib.load(absolute_model_path)
                # Verificar si es un diccionario como esperamos
                if isinstance(models_temp, dict):
                    models.update(models_temp) # Actualizar diccionario global
                    logging.info(f"Modelos ({len(models)}) cargados exitosamente.")
                    local_models_loaded = True
                else:
                    logging.error(f"Archivo de modelos ({absolute_model_path}) no contiene un diccionario.")
            else:
                logging.error(f"Archivo de modelos NO ENCONTRADO en: {absolute_model_path}")

            # Cargar Scalers
            logging.info(f"Buscando scaler en ruta: {absolute_scaler_path}")
            if os.path.exists(absolute_scaler_path):
                scalers_temp = joblib.load(absolute_scaler_path)
                if isinstance(scalers_temp, dict):
                    scalers.update(scalers_temp) # Actualizar diccionario global
                    logging.info(f"Scalers ({len(scalers)}) cargados exitosamente.")
                    local_scalers_loaded = True
                else:
                     logging.error(f"Archivo de scalers ({absolute_scaler_path}) no contiene un diccionario.")
            else:
                logging.warning(f"Archivo de scalers no encontrado en: {absolute_scaler_path}. Se continuará sin scalers.")
                local_scalers_loaded = True # Consideramos "cargado" aunque esté vacío

            if local_models_loaded:
                 models_loaded = True
            if local_scalers_loaded: 
                 scalers_loaded = True

            logging.info("--- Carga de modelos y scalers intentada ---")
            return models_loaded

        except Exception as e:
            logging.error(f"Error crítico cargando modelos/scalers: {e}", exc_info=True)
            # Asegurar que el estado refleje el fallo
            models_loaded = False
            scalers_loaded = False
            return False # Indicar fallo

# --- Función para Calcular Features ---
def calculate_features(df_context: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula las features de ML necesarias en un DataFrame de contexto.
    Asume índice DatetimeIndex, columnas 'sensor_id', 'value'.
    IMPORTANTE: df_context debe estar ordenado por ['sensor_id', index] ANTES.
    """
    if df_context.empty or 'value' not in df_context.columns or 'sensor_id' not in df_context.columns:
        logger.warning("DataFrame de contexto inválido en calculate_features.")
        return pd.DataFrame(columns=ml_config.MODEL_FEATURES)

    df_out = df_context.copy()
    index_name = df_out.index.name or 'timestamp_idx' # Usar nombre del índice

    logger.debug(f"Calculando features para {len(df_out)} puntos...")
    try:
        # Características de Tiempo
        df_out['hour'] = df_out.index.hour
        df_out['dayofweek'] = df_out.index.dayofweek

        # Características de Lag (Agrupadas)
        for lag in ml_config.LAGS_TO_CALCULATE:
            df_out[f'value_lag{lag}_sens'] = df_out.groupby('sensor_id')['value'].shift(lag)

        # Características de Ventana Móvil (Agrupadas)
        for window in ml_config.ROLLING_WINDOWS_TO_CALCULATE:
            # Usar apply para manejar grupos pequeños donde rolling puede fallar
            # y asegurar que min_periods funcione correctamente dentro de apply
            mean_col = f'value_roll_mean{window}_sens'
            std_col = f'value_roll_std{window}_sens'

            df_out[mean_col] = df_out.groupby('sensor_id')['value'] \
                .transform(lambda x: x.rolling(window=window, min_periods=1, closed='left').mean())

            # Calcular std dev, llenar NaNs (de std dev con <2 puntos) con 0
            df_out[std_col] = df_out.groupby('sensor_id')['value'] \
                .transform(lambda x: x.rolling(window=window, min_periods=1, closed='left').std())
            df_out[std_col] = df_out[std_col].fillna(0)


        # Característica de Diferencia (Agrupada)
        df_out['value_diff1_sens'] = df_out.groupby('sensor_id')['value'].diff().fillna(0)

        # Seleccionar y reordenar solo las features esperadas
        features_present = [f for f in ml_config.MODEL_FEATURES if f in df_out.columns]
        df_features = df_out[features_present]

        # Comprobar si faltan features (indica error en lógica o config)
        missing_features = [f for f in ml_config.MODEL_FEATURES if f not in df_features.columns]
        if missing_features:
             logger.error(f"Error en calculate_features: Faltan features después del cálculo: {missing_features}")
             # Rellenar con NaN para evitar error de forma, aunque indica problema
             for mf in missing_features: df_features[mf] = pd.NA

        # Asegurar el orden correcto de columnas como se usó en el entrenamiento
        return df_features[ml_config.MODEL_FEATURES]

    except Exception as e_calc:
        logger.error(f"Error durante el cálculo de features: {e_calc}", exc_info=True)
        # Devolver DF vacío con columnas esperadas en caso de error grave
        return pd.DataFrame(columns=ml_config.MODEL_FEATURES)


# --- Función Principal de Predicción ---
def predict_anomaly(sensor_id: str, df_point_with_context: pd.DataFrame) -> Tuple[Optional[int], Optional[float]]:
    """
    Realiza la predicción de anomalía para el ÚLTIMO punto en df_point_with_context.
    Devuelve: (predicción (-1 o 1), score) o (None, None) si falla.
    """
    # 1. Asegurar que los modelos estén cargados (Lazy Load)
    if not _load_models_and_scalers():
         logger.error(f"Predicción abortada para {sensor_id}: Modelos/Scalers no cargados.")
         return None, None

    # 2. Verificar si hay modelo para este sensor
    if sensor_id not in models:
        logger.warning(f"No hay modelo para el sensor {sensor_id}. No se puede predecir.")
        return None, None # O podría devolver (1, None) indicando Normal por defecto

    # 3. Verificar contexto mínimo
    if df_point_with_context.empty or len(df_point_with_context) < 2:
        logger.warning(f"Contexto insuficiente para calcular features para {sensor_id}.")
        return None, None

    # 4. Calcular Features para el contexto completo
    try:
        # Asegurar orden antes de calcular features
        df_point_with_context_sorted = df_point_with_context.sort_values(by=['sensor_id', df_point_with_context.index.name])
        df_with_features = calculate_features(df_point_with_context_sorted)

        # Seleccionar solo la última fila (el punto a predecir)
        # Asegurarse de usar la lista correcta de features de la config
        features_last_point = df_with_features.iloc[-1:][ml_config.MODEL_FEATURES]

        # Verificar NaNs en las features DEL PUNTO a predecir
        if features_last_point.isnull().any().any():
            logger.warning(f"NaNs en features calculadas para {sensor_id} @ {df_point_with_context.index[-1]}. No se puede predecir.")
            logger.debug(f"Valores con NaN:\n{features_last_point[features_last_point.isnull().any(axis=1)]}")
            return None, None # No predecir si faltan features clave
    except KeyError as ke:
         logger.error(f"Error de clave (columna faltante?) calculando/seleccionando features para {sensor_id}: {ke}")
         return None, None
    except Exception as e_feat:
        logger.error(f"Error calculando/seleccionando features para {sensor_id}: {e_feat}", exc_info=True)
        return None, None

    # 5. Escalar Features (usando el scaler guardado)
    scaler = scalers.get(sensor_id)
    X_input_np: Optional[pd.DataFrame] = None # Para type checking
    if scaler:
        try:
            # Pasar DataFrame con nombres de columna correctos y en orden
            X_input_np = scaler.transform(features_last_point)
        except ValueError as ve:
            logger.error(f"Error de valor al escalar features para predicción en {sensor_id}: {ve}. ¿Inconsistencia de features?")
            return None, None
        except Exception as e_scale:
            logging.error(f"Error escalando features para predicción en {sensor_id}: {e_scale}")
            return None, None
    else:
        # Si no hay scaler, usar los valores directamente (como array numpy)
        X_input_np = features_last_point.values

    if X_input_np is None: # Doble check
        logging.error(f"X_input_np es None inesperadamente para {sensor_id}")
        return None, None

    # 6. Predecir
    try:
        model = models[sensor_id]
        prediction = model.predict(X_input_np)[0]
        score = model.decision_function(X_input_np)[0]
        logger.debug(f"Predicción para {sensor_id} @ {df_point_with_context.index[-1]}: Pred={prediction}, Score={score:.4f}")
        return int(prediction), float(score)
    except Exception as e_pred:
        logger.error(f"Error en la predicción para {sensor_id}: {e_pred}", exc_info=True)
        return None, None