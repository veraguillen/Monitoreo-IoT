# -*- coding: utf-8 -*-
import psycopg2
import pandas as pd
import os
from dotenv import load_dotenv
import sys
from datetime import datetime, timedelta, timezone
import logging
import matplotlib.pyplot as plt
import seaborn as sns
from typing import List, Optional # Para type hints

# --- Configuración de Logging ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
        # Puedes añadir logging.FileHandler('eda_analysis.log', encoding='utf-8')
    ]
)

# --- Cargar variables de entorno ---
try:
    if load_dotenv(override=True):
        logging.info("Variables de entorno cargadas desde archivo .env.")
    else:
        logging.warning("Archivo .env no encontrado. Usando variables del sistema si existen.")
except Exception as e_dotenv:
    logging.error(f"Error al cargar .env: {e_dotenv}")

# --- Constantes y Configuración ---
# Define la lista de sensores específicos a analizar
VALID_SENSOR_IDS = [
    "112598.0.198384", "113104.0.198385", "113105.0.198386", "112599.0.200746",
    "112599.0.198406", "112599.0.198405", "112598.0.198381", "112599.0.199101",
    "112599.0.198398", "112599.0.197737"
]
logging.info(f"Se analizarán los siguientes {len(VALID_SENSOR_IDS)} sensores: {VALID_SENSOR_IDS}")
sensor_ids_tuple = tuple(VALID_SENSOR_IDS) # Para usar en query SQL IN

# --- Parámetros de Configuración Leídos del Entorno ---
DB_HOST = os.getenv('DB_HOST')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')
DB_SSLMODE = os.getenv('DB_SSLMODE', 'require')

# --- Parámetros del EDA ---
MONTHS_HISTORY_TO_LOAD = 6 # Cuántos meses de historial cargar para el análisis

# --- Verificar configuración esencial ---
required_configs = {'DB_HOST': DB_HOST, 'DB_NAME': DB_NAME, 'DB_USER': DB_USER, 'DB_PASSWORD': DB_PASSWORD}
missing_configs = [k for k, v in required_configs.items() if v is None]
if missing_configs:
    logging.error(f"Error: Faltan variables de entorno obligatorias: {', '.join(missing_configs)}")
    sys.exit(1)

# --- Conexión a la Base de Datos (Parámetros) ---
db_params = {'host': DB_HOST, 'port': DB_PORT, 'database': DB_NAME, 'user': DB_USER, 'password': DB_PASSWORD, 'sslmode': DB_SSLMODE}
conn = None

# --- Función Principal del EDA ---
def perform_eda():
    global conn
    df = pd.DataFrame() # Inicializar DataFrame

    # Calcular Rango de Fechas
    end_date_load = datetime.now(timezone.utc)
    start_date_load = end_date_load - timedelta(days=30 * MONTHS_HISTORY_TO_LOAD)
    logging.info(f"Intentando cargar datos desde {start_date_load.date()} hasta {end_date_load.date()}")

    try:
        # --- 1. Conectar y Cargar Datos ---
        logging.info(f"Conectando a la BD '{db_params['database']}'...")
        conn = psycopg2.connect(**db_params)
        logging.info("Conexión exitosa.")

        # Cargar SOLO las columnas necesarias (sensor_id, timestamp, value)
        sql_load_ml = """
            SELECT sensor_id, timestamp, value
            FROM public."readings"
            WHERE sensor_id IN %s
              AND timestamp >= %s
              AND timestamp <= %s -- Añadir límite superior también
            ORDER BY timestamp;
        """
        logging.info("Ejecutando consulta para cargar datos...")
        df = pd.read_sql_query(sql_load_ml, conn, params=(sensor_ids_tuple, start_date_load, end_date_load))
        logging.info(f"Se cargaron {len(df):,} registros.")

    except (Exception, psycopg2.Error) as error:
        logging.error(f"Error durante la conexión o carga de datos: {error}", exc_info=True)
        sys.exit(1) # Salir si no se pueden cargar datos
    finally:
        if conn:
            conn.close()
            logging.info("Conexión a PostgreSQL cerrada.")

    # --- Verificar si se cargaron datos ---
    if df.empty:
        logging.error("No se cargaron datos para el período solicitado. Revisa la BD o el rango de fechas.")
        sys.exit(1)

    print("\n" + "="*30 + " ANÁLISIS INICIAL DE DATOS " + "="*30)

    # --- 2. Limpieza y Preparación Básica ---
    logging.info("\n2. Limpieza y Preparación Básica...")
    try:
        # Convertir timestamp y establecer índice
        if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
            df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce', utc=True)
        df.set_index(pd.DatetimeIndex(df['timestamp']), inplace=True) # Crear índice DatetimeIndex
        df = df.drop(columns=['timestamp']) # Eliminar columna original si se usó para índice
        df.sort_index(inplace=True)
        logging.info("  Índice 'timestamp' (UTC) establecido y DataFrame ordenado.")

        # Convertir value a numérico
        if not pd.api.types.is_numeric_dtype(df['value']):
            df['value'] = pd.to_numeric(df['value'], errors='coerce')
            logging.info("  Columna 'value' convertida a numérico.")

        # Verificar y manejar NaNs post-conversión
        initial_rows = len(df)
        df.dropna(subset=['value'], inplace=True) # Solo eliminar si 'value' es NaN
        if initial_rows > len(df):
            logging.warning(f"  Se eliminaron {initial_rows - len(df)} filas con valores NaN en 'value'.")

        if df.empty:
            logging.error("DataFrame vacío después de limpiar NaNs. No se puede continuar.")
            sys.exit(1)

        logging.info("Limpieza básica completada.")

    except Exception as e_prep:
        logging.error(f"Error durante la preparación del DataFrame: {e_prep}", exc_info=True)
        sys.exit(1)


    # --- 3. Resumen General ---
    print("\n3. Información General Post-Limpieza:")
    df.info()
    print("\n   Primeras 5 filas:")
    print(df.head())
    print("\n   Últimas 5 filas:")
    print(df.tail())


    # --- 4. Análisis Descriptivo ---
    print("\n" + "="*30 + " ESTADÍSTICAS DESCRIPTIVAS " + "="*30)
    print("\n4.A. Estadísticas Generales 'value':")
    print(df['value'].describe().to_string()) # to_string para mejor formato

    print("\n4.B. Estadísticas 'value' POR SENSOR:")
    try:
        stats_by_sensor = df.groupby('sensor_id')['value'].describe()
        print(stats_by_sensor.to_string())
    except Exception as e_stats: logging.error(f"Error calculando stats por sensor: {e_stats}")


    # --- 5. Rango Temporal y Conteo por Sensor ---
    print("\n" + "="*30 + " COBERTURA Y CONTEOS " + "="*30)
    min_ts = df.index.min()
    max_ts = df.index.max()
    time_span_days = (max_ts - min_ts).days
    print(f"\n5.A. Rango de Tiempo Real en Datos:")
    print(f"   - Primera Lectura: {min_ts}")
    print(f"   - Última Lectura:  {max_ts}")
    print(f"   - Cobertura Total: {time_span_days} días aprox.")
    if time_span_days < (30 * MONTHS_HISTORY_TO_LOAD - 45): # Margen más amplio
        logging.warning(f"La cobertura de tiempo ({time_span_days} días) parece significativamente menor a los {MONTHS_HISTORY_TO_LOAD} meses solicitados.")

    print("\n5.B. Conteo de Registros por Sensor:")
    try:
        counts_per_sensor = df['sensor_id'].value_counts().sort_index()
        print(counts_per_sensor)
        sensores_pocos_datos = counts_per_sensor[counts_per_sensor < 100]
        if not sensores_pocos_datos.empty:
            logging.warning(f"\nSensores con MUY POCOS registros (<100): {sensores_pocos_datos.index.tolist()}")
    except Exception as e_count: logging.error(f"Error contando registros por sensor: {e_count}")


    # --- 6. Visualización Detallada ---
    print("\n" + "="*30 + " VISUALIZACIÓN DE DATOS " + "="*30)
    print("\n6.A. Graficando Series de Tiempo POR SENSOR...")
    print("      (Se mostrarán varias ventanas, ciérralas para continuar el script si usas block=True)")
    sensores_a_graficar = df['sensor_id'].unique()
    plt.style.use('seaborn-v0_8-whitegrid') # Estilo de gráfico

    for sensor_id in sensores_a_graficar:
        df_sensor = df[df['sensor_id'] == sensor_id]
        if len(df_sensor) < 2: continue # No se puede graficar si hay menos de 2 puntos

        fig, ax = plt.subplots(figsize=(16, 4)) # Crear figura y ejes
        ax.plot(df_sensor.index, df_sensor['value'], marker='.', linestyle='-', markersize=3, label=f'Sensor {sensor_id}')
        ax.set_title(f'Lecturas vs Tiempo - Sensor: {sensor_id} ({len(df_sensor)} puntos)')
        ax.set_xlabel('Timestamp (UTC)')
        ax.set_ylabel('Value')
        # Rotar etiquetas del eje x para mejor legibilidad
        plt.xticks(rotation=45, ha='right')
        ax.grid(True, which='both', linestyle='--', linewidth=0.5)
        ax.legend()
        fig.tight_layout() # Ajustar layout
        plt.show(block=True) # block=True espera a que cierres la ventana

    print("\n6.B. Graficando Distribución de 'value' POR SENSOR...")
    try:
        # Usar FacetGrid para mostrar histogramas/densidades por sensor
        g = sns.FacetGrid(df, col="sensor_id", col_wrap=5, height=3, aspect=1.2, sharex=False, sharey=False)
        g.map(sns.histplot, "value", kde=True, bins=30) # Ajusta bins si es necesario
        g.fig.suptitle('Distribución de Valores por Sensor', y=1.03) # Título principal
        g.set_axis_labels("Value", "Frecuencia")
        g.set_titles("Sensor: {col_name}")
        plt.tight_layout()
        plt.show() # Espera a cerrar la ventana de distribuciones
    except Exception as e_dist:
        logging.error(f"Error graficando distribuciones: {e_dist}")

    # --- 7. Identificación de Outliers Estadísticos (IQR) ---
    print("\n" + "="*30 + " IDENTIFICACIÓN OUTLIERS (IQR) " + "="*30)
    print("\n7. Identificando Outliers Estadísticos (IQR por Sensor)...")
    df_outliers_list = []
    try:
        for sensor_id in df['sensor_id'].unique():
            df_sensor = df.loc[df['sensor_id'] == sensor_id, 'value'] # Seleccionar solo la columna 'value'
            if len(df_sensor) < 10: continue

            Q1 = df_sensor.quantile(0.25)
            Q3 = df_sensor.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR

            # Identificar índices de outliers para este sensor
            outlier_indices = df_sensor[(df_sensor < lower_bound) | (df_sensor > upper_bound)].index
            if not outlier_indices.empty:
                logging.info(f"Sensor {sensor_id}: {len(outlier_indices)} outliers potenciales por IQR (LB={lower_bound:.2f}, UB={upper_bound:.2f}).")
                # Guardar los datos completos de los outliers
                df_outliers_list.append(df.loc[outlier_indices])

        if df_outliers_list:
            df_all_outliers = pd.concat(df_outliers_list)
            print("\nEjemplos de Outliers Potenciales Identificados por IQR (Primeros 20):")
            print(df_all_outliers[['sensor_id', 'value']].head(20))
            # Opcional: Guardar todos los outliers a un CSV
            # df_all_outliers.to_csv("potential_iqr_outliers.csv")
            # logging.info("Outliers potenciales guardados en 'potential_iqr_outliers.csv'")
        else:
            print("\nNo se identificaron outliers usando el método IQR (k=1.5).")

    except KeyError: logging.error("Error: Columna 'sensor_id' o 'value' no encontrada para análisis IQR.")
    except Exception as e_iqr: logging.error(f"Error durante el análisis IQR: {e_iqr}")


    print("\n" + "="*30 + " FIN DEL ANÁLISIS EXPLORATORIO " + "="*30)
    print("\nRevisa toda la salida y los gráficos generados.")
    print("Presta atención a:")
    print("- La cobertura real de tiempo de tus datos.")
    print("- Sensores con muy pocos datos (podrían necesitar exclusión).")
    print("- Los rangos operativos y distribuciones de cada sensor.")
    print("- Patrones visuales (tendencias, ciclos, ruido) en las series temporales.")
    print("- Puntos que visual y/o estadísticamente parezcan outliers.")
    print("\nEste análisis guía los siguientes pasos: Feature Engineering y Modelado.")

# --- Punto de Entrada ---
if __name__ == "__main__":
    perform_eda()