# -*- coding: utf-8 -*-
import psycopg2
import pandas as pd
import os
from dotenv import load_dotenv
import sys
from datetime import datetime, timedelta, timezone
import logging
from typing import List, Tuple, Optional, Dict # Para type hints
import gc # Para liberar memoria explícitamente

# --- Configuración de Logging ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

# --- Cargar variables de entorno ---
try:
    if load_dotenv(override=True):
        logging.info("Variables de entorno cargadas desde archivo .env.")
    else:
        logging.warning("Archivo .env no encontrado o vacío. Se usarán variables de entorno del sistema si existen.")
except Exception as e_dotenv:
    logging.error(f"Error al cargar .env: {e_dotenv}")

# --- Constantes y Configuración ---
# Lista completa de sensores para referencia inicial (si es necesario)
ALL_VALID_SENSOR_IDS = [
    "112598.0.198384", "113104.0.198385", "113105.0.198386", "112599.0.200746",
    "112599.0.198406", "112599.0.198405", "112598.0.198381", "112599.0.199101",
    "112599.0.198398", "112599.0.197737"
]
# Convertir a tupla para consulta SQL
sensor_ids_tuple = tuple(ALL_VALID_SENSOR_IDS)

# --- Parámetros de Configuración Leídos del Entorno ---
DB_HOST = os.getenv('DB_HOST')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')
DB_SSLMODE = os.getenv('DB_SSLMODE', 'require')

# --- Parámetros para Carga de Datos ---
# Usaremos las fechas reales encontradas en el EDA para asegurar cargar ese rango
DATA_START_DATE = "2025-03-11 00:00:00+00" # Inicio del período con datos
DATA_END_DATE = "2025-04-30 00:00:00+00"   # Fin del período + 1 día (para incluir todo el 29)

# --- Parámetros para Feature Engineering ---
LAG_FEATURES = [1, 3, 6] # Periodos de lag a calcular
ROLLING_WINDOWS = [6, 12] # Tamaños de ventana móvil a calcular (Nº de lecturas)
MIN_RECORDS_PER_SENSOR = 200 # Umbral para excluir sensores

# --- Verificar configuración esencial ---
required_configs = {'DB_HOST': DB_HOST, 'DB_NAME': DB_NAME, 'DB_USER': DB_USER, 'DB_PASSWORD': DB_PASSWORD}
missing_configs = [k for k, v in required_configs.items() if v is None]
if missing_configs:
    logging.error(f"ERROR CRÍTICO: Faltan variables de entorno obligatorias: {', '.join(missing_configs)}")
    sys.exit(1)

# --- Conexión a la Base de Datos (Parámetros) ---
db_params = {'host': DB_HOST, 'port': DB_PORT, 'database': DB_NAME, 'user': DB_USER, 'password': DB_PASSWORD, 'sslmode': DB_SSLMODE}
conn = None
df = pd.DataFrame() # Inicializar DataFrame

# --- FASE 1 - PASO 1: Carga de Datos ---
logging.info(f"--- Fase 1: Iniciando Carga y Preprocesamiento ---")
try:
    logging.info(f"Conectando a la BD '{db_params['database']}'...")
    conn = psycopg2.connect(**db_params)
    logging.info("Conexión exitosa.")

    # Cargar SOLO las columnas necesarias y el período con datos reales
    sql_load_ml = """
        SELECT sensor_id, timestamp, value
        FROM public."readings"
        WHERE sensor_id IN %s
          AND timestamp >= %s
          AND timestamp < %s -- Usar '<' para el final
        ORDER BY sensor_id, timestamp; -- Ordenar aquí es crucial para FE agrupada
    """
    logging.info(f"Ejecutando consulta para cargar datos desde {DATA_START_DATE} hasta {DATA_END_DATE}...")
    df = pd.read_sql_query(sql_load_ml, conn, params=(sensor_ids_tuple, DATA_START_DATE, DATA_END_DATE))
    logging.info(f"Se cargaron {len(df):,} registros iniciales.")

except (Exception, psycopg2.Error) as error:
    logging.error(f"Error durante la conexión o carga de datos: {error}", exc_info=True)
    sys.exit(1)
finally:
    if conn:
        conn.close()
        logging.info("Conexión a PostgreSQL cerrada.")

# Verificar si se cargaron datos
if df.empty:
    logging.error("No se cargaron datos para el período solicitado.")
    sys.exit(1)

# --- FASE 1 - PASO 2: Limpieza ---
logging.info("\n--- Fase 1: Limpieza y Preparación Básica ---")
try:
    initial_rows = len(df)
    logging.info(f"Filas antes de limpieza: {initial_rows}")

    # Convertir timestamp a datetime (asegurarse antes de ponerlo en índice)
    if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce', utc=True)
    df.dropna(subset=['timestamp'], inplace=True) # Eliminar filas si timestamp es inválido

    # Convertir value a numérico
    if not pd.api.types.is_numeric_dtype(df['value']):
        df['value'] = pd.to_numeric(df['value'], errors='coerce')
    df.dropna(subset=['value'], inplace=True) # Eliminar filas si value no es numérico
    logging.info(f"Tipos convertidos. Filas después de dropna inicial: {len(df)}")

    if df.empty:
        logging.error("DataFrame vacío después de limpiar NaNs en timestamp/value.")
        sys.exit(1)

    # --- Establecer timestamp como índice ---
    df.set_index(pd.DatetimeIndex(df['timestamp']), inplace=True)

    # --- *** CORRECCIÓN: Renombrar el índice *** ---
    df.index.name = 'timestamp_idx'
    logging.info("Índice establecido como 'timestamp' y renombrado a 'timestamp_idx'. Columna 'timestamp' original conservada.")
    # ---------------------------------------------

    logging.info("Limpieza básica completada.")

except Exception as e_prep:
    logging.error(f"Error durante la preparación del DataFrame: {e_prep}", exc_info=True)
    sys.exit(1)

# Mostrar información después de limpieza básica
print("\nInformación del DataFrame tras limpieza básica:")
df.info() # Ahora debería mostrar la columna 'timestamp' y el índice 'timestamp_idx'
print("\nPrimeras filas tras limpieza:")
print(df.head())


# --- FASE 1 - PASO 3: Filtrado de Sensores ---
logging.info("\n--- Fase 1: Filtrado de Sensores con Pocos Datos ---")
sensor_counts = df['sensor_id'].value_counts()
logging.info("Conteo de registros por sensor:")
print(sensor_counts)

sensors_to_exclude = sensor_counts[sensor_counts < MIN_RECORDS_PER_SENSOR].index.tolist()
if sensors_to_exclude:
    logging.warning(f"Excluyendo {len(sensors_to_exclude)} sensores con menos de {MIN_RECORDS_PER_SENSOR} registros: {sensors_to_exclude}")
    df_model = df[~df['sensor_id'].isin(sensors_to_exclude)].copy()
    logging.info(f"DataFrame 'df_model' creado con {len(df_model):,} filas de {df_model['sensor_id'].nunique()} sensores.")
else:
    logging.info(f"Todos los sensores tienen >= {MIN_RECORDS_PER_SENSOR} registros. Usando todos los datos.")
    df_model = df.copy()

# Liberar memoria del DataFrame original si ya no se necesita
del df
gc.collect()

if df_model.empty:
    logging.error("DataFrame vacío después de filtrar sensores. No hay suficientes datos para modelar.")
    sys.exit(1)


# --- FASE 1 - PASO 4: Feature Engineering (¡Agrupado!) ---
logging.info("\n--- Fase 1: Ingeniería de Características (Agrupada por Sensor) ---")
try:
    # --- *** CORRECCIÓN: Ordenar por sensor_id y el índice renombrado *** ---
    logging.info("Ordenando datos por sensor_id y luego por índice (timestamp_idx)...")
    df_model.sort_values(by=['sensor_id', 'timestamp_idx'], inplace=True)
    # --------------------------------------------------------------------

    # --- Características de Tiempo (calculadas desde el índice) ---
    logging.info("Creando características de tiempo...")
    df_model['hour'] = df_model.index.hour
    df_model['dayofweek'] = df_model.index.dayofweek

    # --- Características de Lag ---
    logging.info(f"Creando características de lag: {LAG_FEATURES}...")
    for lag in LAG_FEATURES:
        feature_name = f'value_lag{lag}_sens'
        # shift opera sobre el índice ordenado dentro del grupo
        df_model[feature_name] = df_model.groupby('sensor_id')['value'].shift(lag)
        logging.debug(f"  -> {feature_name} creada.")

    # --- Características de Ventana Móvil ---
    logging.info(f"Creando características de ventana móvil: {ROLLING_WINDOWS}...")
    for window in ROLLING_WINDOWS:
        mean_feature_name = f'value_roll_mean{window}_sens'
        std_feature_name = f'value_roll_std{window}_sens'
        # rolling opera sobre el índice ordenado dentro del grupo
        df_model[mean_feature_name] = df_model.groupby('sensor_id')['value'].rolling(window=window, closed='left').mean().reset_index(level=0, drop=True)
        df_model[std_feature_name] = df_model.groupby('sensor_id')['value'].rolling(window=window, closed='left').std().reset_index(level=0, drop=True)
        # Rellenar NaNs iniciales en std dev con 0
        df_model[std_feature_name] = df_model[std_feature_name].fillna(0)
        logging.debug(f"  -> {mean_feature_name} y {std_feature_name} creadas.")

    # --- Característica de Diferencia ---
    logging.info("Creando característica de diferencia (lag 1)...")
    # diff opera sobre el índice ordenado dentro del grupo
    df_model['value_diff1_sens'] = df_model.groupby('sensor_id')['value'].diff()
    # Rellenar el primer NaN de diff de cada grupo con 0
    df_model['value_diff1_sens'] = df_model['value_diff1_sens'].fillna(0)
    logging.debug("  -> value_diff1_sens creada y NaNs iniciales rellenados.")

    # --- Reordenar por índice (bueno para visualización y algunos modelos) ---
    logging.info("Reordenando DataFrame final por índice (timestamp_idx)...")
    df_model.sort_index(inplace=True)

    # --- Manejo Final de NaNs ---
    initial_rows_fe = len(df_model)
    logging.info(f"Filas antes de eliminar NaNs de features: {initial_rows_fe}")
    # Eliminar filas donde CUALQUIERA de las nuevas features sea NaN
    df_model.dropna(inplace=True)
    final_rows = len(df_model)
    logging.info(f"Filas después de eliminar NaNs de features: {final_rows} (Se eliminaron {initial_rows_fe - final_rows})")

    if df_model.empty:
        logging.error("DataFrame vacío después de crear características y eliminar NaNs.")
        sys.exit(1)

    logging.info("Ingeniería de características completada.")

except Exception as e_fe:
    logging.error(f"Error durante la ingeniería de características: {e_fe}", exc_info=True)
    sys.exit(1)

# --- FASE 1 - PASO 5: Selección de Features ---
logging.info("\n--- Fase 1: Selección de Features para el Modelo ---")
# Define aquí las columnas que usarás como entrada para tu modelo
features = [
    'value',
    'hour',
    'dayofweek',
    'value_lag1_sens',
    f'value_roll_mean{ROLLING_WINDOWS[0]}_sens', # Usa la primera ventana definida
    f'value_roll_std{ROLLING_WINDOWS[0]}_sens',  # Usa la primera ventana definida
    'value_diff1_sens'
]
# Asegúrate de que 'timestamp' y 'timestamp_idx' NO estén en esta lista

logging.info(f"Features seleccionadas para el modelo: {features}")

# Verificar que todas las features seleccionadas existen en el DataFrame final
missing_model_features = [f for f in features if f not in df_model.columns]
if missing_model_features:
    logging.error(f"ERROR: Las siguientes features seleccionadas NO existen en df_model: {missing_model_features}")
    sys.exit(1)

# Crear el DataFrame final 'X' que se usará para entrenar
X_train_ready = df_model[features].copy()

# Opcional: Guardar información adicional si la necesitas junto con X
# Por ejemplo, el sensor_id y el timestamp original (columna)
# Podrías crear otro DataFrame o añadirlo temporalmente si es necesario
# y = df_model['value'] # Ejemplo si fuera supervisado
info_cols = df_model[['sensor_id', 'timestamp']].copy() # Conservar columnas originales

logging.info(f"DataFrame X_train_ready creado con {X_train_ready.shape[0]} filas y {X_train_ready.shape[1]} columnas (features).")
print("\nPrimeras filas del DataFrame listo para entrenar (X_train_ready):")
print(X_train_ready.head())
print("\nInformación del DataFrame listo para entrenar:")
X_train_ready.info()

print("\n" + "="*30 + " FIN FASE 1: PREPROCESAMIENTO Y FEATURE ENGINEERING " + "="*30)
print("\nEl DataFrame 'X_train_ready' contiene las features listas para el modelo.")
print("El DataFrame 'df_model' contiene los datos originales filtrados + todas las features creadas + columna 'timestamp'.")
print("El DataFrame 'info_cols' contiene 'sensor_id' y 'timestamp' originales para referencia.")
print("\nEl siguiente paso es la Fase 2: Modelado (entrenar Isolation Forest u otro).")

# --- Opcional: Guardar los DataFrames procesados ---
output_file_features = "X_train_ready.parquet"
output_file_full = "df_model_with_features.parquet"
try:
   X_train_ready.reset_index().to_parquet(output_file_features, index=False)
   df_model.reset_index().to_parquet(output_file_full, index=False) # Guardar df_model completo
   logging.info(f"DataFrames procesados guardados en: {output_file_features}, {output_file_full}")
except Exception as e_save:
   logging.error(f"Error al guardar DataFrames procesados: {e_save}")

# --- FIN DEL SCRIPT DE FASE 1 ---