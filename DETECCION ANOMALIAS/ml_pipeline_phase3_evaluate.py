# -*- coding: utf-8 -*-
# --- Archivo: ml_pipeline_phase3_evaluate.py ---
# Fase 3: Carga datos procesados, modelos/scalers entrenados,
#         realiza predicciones y visualiza resultados.

import pandas as pd
import os
import logging
import sys
from sklearn.ensemble import IsolationForest # Necesario para cargar el modelo
from sklearn.preprocessing import StandardScaler # Necesario para cargar el scaler
import joblib # Para cargar modelos y scalers
import matplotlib.pyplot as plt
import seaborn as sns # Para estilo de gráficos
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
FULL_DATA_FILE = os.path.join(INPUT_DATA_DIR, "df_model_with_features.parquet")

INPUT_MODEL_DIR = "trained_models"
MODEL_LOAD_PATH = os.path.join(INPUT_MODEL_DIR, "anomaly_models_by_sensor.joblib")
SCALER_LOAD_PATH = os.path.join(INPUT_MODEL_DIR, "scalers_by_sensor.joblib")

# --- Lista de Features Usadas en Entrenamiento (¡DEBE COINCIDIR CON FASE 2!) ---
FEATURES_TO_USE = [
    'value', 'hour', 'dayofweek', 'value_lag1_sens', 'value_lag3_sens',
    'value_lag6_sens', 'value_roll_mean6_sens', 'value_roll_std6_sens',
    'value_roll_mean12_sens', 'value_roll_std12_sens', 'value_diff1_sens'
]

# --- Hiperparámetros USADOS en Entrenamiento (Para Título del Gráfico) ---
# Copia aquí el valor que usaste en Fase 2 para mostrarlo en el gráfico
CONTAMINATION_USED_FOR_TRAINING = 0.02

# --- Función Principal de Evaluación ---
def evaluate_anomaly_models():
    """
    Carga datos, modelos y scalers. Realiza predicciones y genera
    visualizaciones para evaluar la detección de anomalías.
    """
    # --- Cargar Datos Procesados Completos ---
    logging.info(f"--- Fase 3: Cargando Datos Procesados Completos ---")
    try:
        # ... (Código de carga y verificación de archivos como antes) ...
        if not os.path.exists(FULL_DATA_FILE):
             logging.error(f"Error: No se encontró '{FULL_DATA_FILE}'")
             sys.exit(1)
        logging.info(f"Cargando datos desde: {FULL_DATA_FILE}")
        df_processed = pd.read_parquet(FULL_DATA_FILE)
        logging.info(f"Cargados {len(df_processed)} registros.")

        # Reconstruir Índice y verificar columnas (como antes)
        if 'timestamp_idx' in df_processed.columns:
            df_processed['timestamp_idx'] = pd.to_datetime(df_processed['timestamp_idx'])
            df_processed.set_index('timestamp_idx', inplace=True)
            logging.info("Índice 'timestamp_idx' recreado.")
        elif 'timestamp' in df_processed.columns:
            logging.warning("Usando 'timestamp' como índice.")
            df_processed['timestamp'] = pd.to_datetime(df_processed['timestamp'])
            df_processed.set_index('timestamp', inplace=True)
            df_processed.index.name = 'timestamp_idx'
        else:
             logging.error("No se pudo establecer índice de tiempo."); sys.exit(1)

        required_cols = ['sensor_id'] + FEATURES_TO_USE
        missing_cols = [col for col in required_cols if col not in df_processed.columns]
        if missing_cols:
             logging.error(f"ERROR: Faltan columnas: {missing_cols}"); sys.exit(1)
        logging.info("Columnas requeridas verificadas.")

    except Exception as e_load:
        logging.error(f"Error crítico al cargar datos: {e_load}", exc_info=True)
        sys.exit(1)

    # --- Cargar Modelos y Scalers Entrenados ---
    logging.info("\n--- Cargando Modelos y Scalers Entrenados ---")
    try:
        # ... (Código de carga de modelos y scalers como antes) ...
        if not os.path.exists(MODEL_LOAD_PATH) or not os.path.exists(SCALER_LOAD_PATH):
             logging.error(f"Error: No se encontraron archivos .joblib")
             sys.exit(1)
        models_by_sensor: Dict[str, IsolationForest] = joblib.load(MODEL_LOAD_PATH)
        scalers_by_sensor: Dict[str, Optional[StandardScaler]] = joblib.load(SCALER_LOAD_PATH)
        logging.info(f"Cargados {len(models_by_sensor)} modelos y {len(scalers_by_sensor)} scalers.")

    except Exception as e_load_model:
        logging.error(f"Error al cargar modelos o scalers: {e_load_model}", exc_info=True)
        sys.exit(1)

    # --- Realizar Predicciones por Sensor ---
    logging.info("\n--- Realizando Predicciones por Sensor ---")
    # Crear columnas de resultados en el DF principal si no existen
    if 'anomaly_score' not in df_processed.columns: df_processed['anomaly_score'] = pd.NA
    if 'anomaly_pred' not in df_processed.columns: df_processed['anomaly_pred'] = pd.NA # Usamos _pred para diferenciar de columna 'anomaly' de IF

    sensors_in_data = df_processed['sensor_id'].unique()

    for sensor_id in sensors_in_data:
        logging.info(f"--- Prediciendo para Sensor: {sensor_id} ---")

        if sensor_id not in models_by_sensor:
            logging.warning(f"No se encontró modelo entrenado para sensor {sensor_id}. Saltando.")
            continue

        # Filtrar datos y seleccionar features
        df_sensor_data = df_processed.loc[df_processed['sensor_id'] == sensor_id].copy() # Usar .copy()
        if df_sensor_data.empty: continue

        X_sensor = df_sensor_data[FEATURES_TO_USE]

        # Manejar NaNs ANTES de escalar/predecir en esta copia
        valid_indices = X_sensor.dropna().index
        if len(valid_indices) < len(X_sensor):
             nan_rows_count = len(X_sensor) - len(valid_indices)
             logging.warning(f"Se encontraron y eliminarán {nan_rows_count} filas con NaNs en features para sensor {sensor_id} antes de predecir.")
             if valid_indices.empty:
                 logging.error(f"No quedan datos válidos para sensor {sensor_id}. Saltando.")
                 continue
             # Seleccionar solo las filas válidas para escalar/predecir
             X_sensor = X_sensor.loc[valid_indices]
        # else: # No es necesario si no hubo NaNs
             # valid_indices = X_sensor.index # Todos los índices son válidos si no hubo NaNs

        if X_sensor.empty: continue # Doble chequeo

        # Escalar datos
        scaler = scalers_by_sensor.get(sensor_id)
        if scaler is not None:
            try:
                logging.info(f"  Escalando {len(X_sensor)} registros...")
                X_input = scaler.transform(X_sensor)
            except Exception as e_scale_pred:
                 logging.error(f"Error al escalar para predicción en {sensor_id}: {e_scale_pred}. Usando datos sin escalar.")
                 X_input = X_sensor.values
        else:
            logging.warning(f"  No se encontró scaler para {sensor_id}. Usando datos sin escalar.")
            X_input = X_sensor.values

        # Predecir
        try:
            model = models_by_sensor[sensor_id]
            logging.info("  Realizando predicciones...")
            scores = model.decision_function(X_input)
            predictions = model.predict(X_input)

            # --- *** CORRECCIÓN AQUÍ: Asignar a df_sensor_data primero *** ---
            # Crear DataFrame temporal para resultados con el índice correcto (valid_indices)
            df_results_temp = pd.DataFrame({
                'anomaly_score': scores,
                'anomaly_pred': predictions
            }, index=valid_indices)

            # Usar update para pasar los resultados al DataFrame principal (df_processed)
            # update alinea por índice, por lo que solo actualizará las filas correctas
            df_processed.update(df_results_temp)
            logging.info(f"  Predicciones actualizadas en DataFrame principal para {len(valid_indices)} puntos.")
            # ---------------------------------------------------------------

        except Exception as e_pred:
            logging.error(f"Error durante la predicción para sensor {sensor_id}: {e_pred}", exc_info=True)


    # --- Post-Procesamiento y Resumen ---
    logging.info("\n--- Procesamiento Final y Resumen de Predicciones ---")
    # Crear etiqueta legible (manejar posibles pd.NA que quedaron si un sensor no fue procesado)
    df_processed['anomaly_label'] = df_processed['anomaly_pred'].map({1.0: 'Normal', -1.0: 'Anomaly'}).fillna('No Predicción')

    print("\nResumen de Predicciones Generales:")
    print(df_processed['anomaly_label'].value_counts())

    print("\nResumen de Anomalías Detectadas por Sensor:")
    try:
        # Filtrar primero los sensores que SÍ tuvieron predicciones (no son 'No Predicción')
        df_con_prediccion = df_processed[df_processed['anomaly_label'] != 'No Predicción']
        anomalies_per_sensor = df_con_prediccion[df_con_prediccion['anomaly_pred'] == -1]['sensor_id'].value_counts().sort_index()
        if not anomalies_per_sensor.empty:
            print(anomalies_per_sensor)
            total_per_sensor = df_con_prediccion['sensor_id'].value_counts().sort_index()
            print("\nPorcentaje de Anomalías por Sensor (de los modelados):")
            # Asegurar alineación y evitar división por cero
            percentage_df = pd.DataFrame({'anomalies': anomalies_per_sensor, 'total': total_per_sensor}).fillna(0)
            percentage_df['percentage'] = (percentage_df['anomalies'] / percentage_df['total'] * 100).round(2)
            print(percentage_df['percentage'].astype(str) + '%')
        else:
             print("No se detectaron anomalías con la configuración actual.")
    except KeyError:
         logging.error("Columna 'sensor_id' no encontrada para resumen por sensor.")


    # --- Visualización de Resultados ---
    logging.info("\n--- Generando Gráficos de Evaluación por Sensor ---")
    plt.style.use('seaborn-v0_8-whitegrid')

    sensors_to_plot = df_processed['sensor_id'].unique()
    logging.info(f"Generando gráficos para {len(sensors_to_plot)} sensores (incluye no modelados)...")

    for sensor_id in sensors_to_plot:
        df_sensor_plot = df_processed[df_processed['sensor_id'] == sensor_id]
        if df_sensor_plot.empty: continue

        # Separar por etiqueta de predicción
        anomalies = df_sensor_plot[df_sensor_plot['anomaly_label'] == 'Anomaly']
        normals = df_sensor_plot[df_sensor_plot['anomaly_label'] == 'Normal']
        no_prediction = df_sensor_plot[df_sensor_plot['anomaly_label'] == 'No Predicción']

        fig, ax = plt.subplots(figsize=(18, 5))

        # Graficar puntos normales
        if not normals.empty:
             ax.plot(normals.index, normals['value'], marker='.', linestyle='-', markersize=3, label='Normal', color='cornflowerblue', zorder=1)

        # Graficar puntos sin predicción (si existen, ej. sensores excluidos o con error)
        if not no_prediction.empty:
             ax.scatter(no_prediction.index, no_prediction['value'], color='grey', s=15, label='No Predicción', zorder=2, alpha=0.5)

        # Graficar anomalías resaltadas
        if not anomalies.empty:
            ax.scatter(anomalies.index, anomalies['value'], color='red', s=40, label=f'Anomalía ({len(anomalies)})', zorder=5, alpha=0.8)

        # --- *** CORRECCIÓN AQUÍ: Usar valor numérico en f-string *** ---
        ax.set_title(f'Detección de Anomalías - Sensor: {sensor_id} (Contamination ~{CONTAMINATION_USED_FOR_TRAINING*100:.1f}%)')
        # --------------------------------------------------------------
        ax.set_xlabel('Timestamp (UTC)')
        ax.set_ylabel('Value')
        plt.xticks(rotation=30, ha='right')
        ax.grid(True, which='both', linestyle='--', linewidth=0.5)
        # Solo mostrar leyenda si hay algo que etiquetar
        if not normals.empty or not anomalies.empty or not no_prediction.empty:
            ax.legend()
        fig.tight_layout()
        plt.show(block=True) # Esperar a cerrar cada gráfico

    logging.info("--- Visualización completada ---")

    # ... (Opcional: Guardar DataFrame con Predicciones) ...

    print("\n" + "="*30 + " FIN FASE 3: EVALUACIÓN " + "="*30)
    print("\nRevisa los gráficos generados para cada sensor:")
    # ... (Mensajes de interpretación y próximos pasos como antes) ...

# --- Punto de Entrada ---
if __name__ == "__main__":
    logging.info("Iniciando Fase 3: Evaluación de Modelos...")
    evaluate_anomaly_models()