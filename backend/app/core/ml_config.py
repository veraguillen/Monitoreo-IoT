import os
from pathlib import Path
from typing import List
from datetime import timedelta
import logging


try:
    BACKEND_PROJECT_ROOT = Path(__file__).parent.parent.parent.resolve()
    logging.info(f"Raíz del proyecto backend detectada en: {BACKEND_PROJECT_ROOT}")
except NameError:
    logging.warning("__file__ no definido, usando CWD como raíz.")
    BACKEND_PROJECT_ROOT = Path(os.getcwd()).resolve()
    if not (BACKEND_PROJECT_ROOT / "app").is_dir():
         logging.error(f"Directorio actual ({BACKEND_PROJECT_ROOT}) no parece ser la raíz del backend.")

# --- Lista de Features ---
MODEL_FEATURES: List[str] = [
    'value', 'hour', 'dayofweek', 'value_lag1_sens', 'value_lag3_sens',
    'value_lag6_sens', 'value_roll_mean6_sens', 'value_roll_std6_sens',
    'value_roll_mean12_sens', 'value_roll_std12_sens', 'value_diff1_sens'
]

# --- Parámetros usados para generar features ---
LAGS_TO_CALCULATE: List[int] = [1, 3, 6]
ROLLING_WINDOWS_TO_CALCULATE: List[int] = [6, 12]

# --- Rutas a Artefactos Guardados  ---
MODEL_DIR_NAME: str = "trained_models"
MODEL_FILENAME: str = "anomaly_models_by_sensor.joblib"
SCALER_FILENAME: str = "scalers_by_sensor.joblib"

# --- >>> Construir rutas ABSOLUTAS usando la raíz <<<---
MODEL_SAVE_PATH: str = str(BACKEND_PROJECT_ROOT / MODEL_DIR_NAME / MODEL_FILENAME)
SCALER_SAVE_PATH: str = str(BACKEND_PROJECT_ROOT / MODEL_DIR_NAME / SCALER_FILENAME)
# -----------------------------------------------------

# --- Constantes para Tarea de Predicción ---
MIN_CONTEXT_POINTS_FOR_PREDICTION: int = max(ROLLING_WINDOWS_TO_CALCULATE) + max(LAGS_TO_CALCULATE) + 1

# Parámetros del Scheduler
SCHEDULER_INTERVAL_MINUTES: int = 6
SCHEDULER_LOOKBACK_MINUTES: int = 10

