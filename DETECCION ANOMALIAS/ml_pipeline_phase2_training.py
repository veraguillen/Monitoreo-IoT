import pandas as pd
import os
import logging
import sys
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib # Para guardar/cargar modelos y scalers
from typing import List, Dict, Optional

# --- Configuración de Logging ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

# --- Parámetros y Rutas de Archivos ---
INPUT_DATA_DIR = "processed_data"
FULL_DATA_FILE = os.path.join(INPUT_DATA_DIR, "df_model_with_features.parquet") # Archivo guardado por Fase 1

OUTPUT_MODEL_DIR = "trained_models"
os.makedirs(OUTPUT_MODEL_DIR, exist_ok=True)
MODEL_SAVE_PATH = os.path.join(OUTPUT_MODEL_DIR, "anomaly_models_by_sensor.joblib")
SCALER_SAVE_PATH = os.path.join(OUTPUT_MODEL_DIR, "scalers_by_sensor.joblib")

# --- Hiperparámetros del Modelo ---
CONTAMINATION_RATE = 0.005
N_ESTIMATORS = 100
RANDOM_STATE = 42

# --- *** CORRECCIÓN 1: Definir EXPECTED_FEATURES aquí fuera de la función *** ---
# Asegúrate de que esta lista coincida EXACTAMENTE con las features
# que generaste y quieres usar de df_model_with_features.parquet
# (Excluye 'sensor_id', 'timestamp', 'timestamp_idx')
EXPECTED_FEATURES = [
    'value',
    'hour',
    'dayofweek',
    'value_lag1_sens',
    'value_lag3_sens',
    'value_lag6_sens',
    'value_roll_mean6_sens',
    'value_roll_std6_sens',
    'value_roll_mean12_sens',
    'value_roll_std12_sens',
    'value_diff1_sens'
]
# ---------------------------------------------------------------------------

# --- Función Principal de Entrenamiento ---
def train_anomaly_models():
    """
    Carga el DataFrame preprocesado completo de la Fase 1,
    entrena un modelo Isolation Forest por sensor usando las features especificadas,
    y guarda los modelos y scalers entrenados.
    """
    # No necesitamos 'global EXPECTED_FEATURES' aquí

    # --- Cargar Datos Procesados COMPLETOS de Fase 1 ---
    logging.info(f"--- Fase 2: Cargando Datos Procesados Completos ---")
    try:
        # Verificar existencia del archivo principal
        if not os.path.exists(FULL_DATA_FILE):
            logging.error(f"Error: No se encontró el archivo de entrada necesario: '{FULL_DATA_FILE}'")
            logging.error(f"Asegúrate de que la Fase 1 ('ml_pipeline_phase1.py') se ejecutó correctamente y guardó este archivo en '{INPUT_DATA_DIR}'.")
            sys.exit(1)

        # Cargar DataFrame completo
        logging.info(f"Cargando datos desde: {FULL_DATA_FILE}")
        df_processed = pd.read_parquet(FULL_DATA_FILE)
        logging.info(f"Cargados {len(df_processed)} registros desde '{FULL_DATA_FILE}'.")

        # --- Reconstruir Índice de Tiempo ---
        if 'timestamp_idx' in df_processed.columns:
             df_processed['timestamp_idx'] = pd.to_datetime(df_processed['timestamp_idx'])
             df_processed.set_index('timestamp_idx', inplace=True)
             logging.info("Índice 'timestamp_idx' recreado.")
        elif 'timestamp' in df_processed.columns: # Fallback al timestamp original si existe
             logging.warning("Columna 'timestamp_idx' no encontrada, usando 'timestamp' como índice.")
             df_processed['timestamp'] = pd.to_datetime(df_processed['timestamp'])
             df_processed.set_index('timestamp', inplace=True)
             df_processed.index.name = 'timestamp_idx' # Renombrar para consistencia
        else:
             logging.error("No se pudo establecer un índice de tiempo (ni 'timestamp_idx' ni 'timestamp' encontrados).")
             sys.exit(1)

        # --- *** CORRECCIÓN 2: Verificar Columnas Esenciales y Features DESPUÉS de cargar *** ---
        logging.info("Verificando columnas necesarias en el DataFrame cargado...")
        required_base_cols = ['sensor_id'] # Columnas base necesarias además de las features
        all_required_cols = required_base_cols + EXPECTED_FEATURES
        missing_cols = [col for col in all_required_cols if col not in df_processed.columns]
        if missing_cols:
            logging.error(f"ERROR: Faltan columnas esenciales o features en el archivo cargado: {missing_cols}")
            logging.error(f"Columnas disponibles: {df_processed.columns.tolist()}")
            logging.error("Asegúrate de que la Fase 1 generó y guardó estas columnas y que la lista EXPECTED_FEATURES es correcta.")
            sys.exit(1)
        logging.info(f"Todas las columnas requeridas ({len(all_required_cols)}) y features ({len(EXPECTED_FEATURES)}) validadas.")
        # ----------------------------------------------------------------------------------

    except Exception as e_load:
        logging.error(f"Error crítico al cargar o preparar datos procesados: {e_load}", exc_info=True)
        sys.exit(1)


    # --- Entrenamiento por Sensor ---
    logging.info("\n--- Iniciando Entrenamiento por Sensor ---")
    sensores_a_modelar = df_processed['sensor_id'].unique() # Usar df_processed ahora
    models_by_sensor: Dict[str, IsolationForest] = {}
    scalers_by_sensor: Dict[str, Optional[StandardScaler]] = {}

    for sensor_id in sensores_a_modelar:
        logging.info(f"\n--- Procesando Sensor: {sensor_id} ---")

        # 1. Filtrar datos y seleccionar SOLO las features para este sensor
        # Usar la lista global EXPECTED_FEATURES directamente
        X_sensor = df_processed.loc[df_processed['sensor_id'] == sensor_id, EXPECTED_FEATURES].copy()

        if len(X_sensor) < 50:
            logging.warning(f"Sensor {sensor_id} tiene muy pocos datos ({len(X_sensor)} < 50). Saltando entrenamiento.")
            continue

        # 2. Escalar Features (Recomendado)
        logging.info(f"  Escalando {len(X_sensor)} registros para sensor {sensor_id}...")
        try:
            scaler = StandardScaler()
            X_sensor_clean = X_sensor.dropna() # Doble check por NaNs
            if len(X_sensor_clean) < len(X_sensor):
                 logging.warning(f"  Se encontraron {len(X_sensor) - len(X_sensor_clean)} NaNs inesperados. Se eliminarán.")
                 X_sensor = X_sensor_clean
                 if X_sensor.empty: logging.error("  No quedan datos. Saltando."); continue

            X_input = scaler.fit_transform(X_sensor)
            scalers_by_sensor[sensor_id] = scaler
            logging.info("  Features escaladas usando StandardScaler.")
        except ValueError as ve:
             logging.error(f"Error de valor al escalar (ej. varianza cero?) para sensor {sensor_id}: {ve}. Usando datos sin escalar.")
             X_input = X_sensor.values
             scalers_by_sensor[sensor_id] = None
        except Exception as e_scale:
             logging.error(f"Error inesperado al escalar para sensor {sensor_id}: {e_scale}. Usando datos sin escalar.")
             X_input = X_sensor.values
             scalers_by_sensor[sensor_id] = None

        # 3. Instanciar y Entrenar Isolation Forest
        logging.info(f"  Instanciando Isolation Forest (contamination={CONTAMINATION_RATE}, n_estimators={N_ESTIMATORS})...")
        try:
            if 'behaviour' in IsolationForest()._get_param_names():
                 model_sensor = IsolationForest(n_estimators=N_ESTIMATORS, contamination=CONTAMINATION_RATE, random_state=RANDOM_STATE, behaviour='new')
            else:
                 model_sensor = IsolationForest(n_estimators=N_ESTIMATORS, contamination=CONTAMINATION_RATE, random_state=RANDOM_STATE)
            logging.info("  Entrenando modelo...")
            model_sensor.fit(X_input)
            models_by_sensor[sensor_id] = model_sensor
            logging.info(f"  Modelo para sensor {sensor_id} entrenado exitosamente.")
        except Exception as e_train:
            logging.error(f"Error al entrenar Isolation Forest para sensor {sensor_id}: {e_train}", exc_info=True)
            continue

    logging.info("\n--- Entrenamiento por sensor completado ---")

    # --- Guardar Modelos y Scalers ---
    if models_by_sensor:
        logging.info(f"\n--- Guardando {len(models_by_sensor)} Modelos y {len(scalers_by_sensor)} Scalers Entrenados ---")
        try:
            joblib.dump(models_by_sensor, MODEL_SAVE_PATH)
            logging.info(f"Modelos guardados en: {MODEL_SAVE_PATH}")
            joblib.dump(scalers_by_sensor, SCALER_SAVE_PATH)
            logging.info(f"Scalers guardados en: {SCALER_SAVE_PATH}")
        except Exception as e_save_model:
            logging.error(f"Error al guardar modelos/scalers: {e_save_model}", exc_info=True)
    else:
        logging.warning("No se entrenó ningún modelo, no se guardará nada.")

    print("\n" + "="*30 + " FIN FASE 2: ENTRENAMIENTO " + "="*30)
    if models_by_sensor:
        print("\nLos modelos entrenados (uno por sensor) y los scalers han sido guardados.")
        print(f"Puedes encontrarlos en el directorio: '{OUTPUT_MODEL_DIR}'")
        print("El siguiente paso es la Fase 3: Evaluación (cargar modelos/scalers/datos, predecir, visualizar).")
    else:
        print("\nNo se generaron modelos. Revisa los logs para ver por qué se saltaron los sensores.")

# --- Punto de Entrada ---
if __name__ == "__main__":
    logging.info("Iniciando Fase 2: Entrenamiento de Modelos...")
    # Verificar que el archivo de entrada de la Fase 1 exista
    if not os.path.exists(FULL_DATA_FILE):
        logging.error(f"No se encontró el archivo de entrada necesario ({FULL_DATA_FILE}) en '{INPUT_DATA_DIR}'.")
        logging.error("Asegúrate de ejecutar el script de la Fase 1 ('ml_pipeline_phase1.py') primero y que haya guardado 'df_model_with_features.parquet'.")
        sys.exit(1)
    logging.info("Archivo de entrada encontrado. Iniciando entrenamiento...")
    train_anomaly_models() # Llamar a la función principal de entrenamiento