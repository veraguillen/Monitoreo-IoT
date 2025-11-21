import psycopg2
import pandas as pd
import os
from dotenv import load_dotenv
import sys
from datetime import datetime, timedelta, timezone
import logging
import matplotlib.pyplot as plt
import seaborn as sns

# --- Configuración de Logging ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- Cargar Configuración y Parámetros de BD ---
load_dotenv(override=True)
db_params = {
    'host': os.getenv('DB_HOST'), 'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME'), 'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'), 'sslmode': os.getenv('DB_SSLMODE', 'require')
}
# Verificar variables esenciales...
required_configs = {'DB_HOST': db_params['host'], 'DB_NAME': db_params['database'], 'DB_USER': db_params['user'], 'DB_PASSWORD': db_params['password']}
missing_configs = [k for k, v in required_configs.items() if v is None]
if missing_configs:
    logging.error(f"ERROR CRÍTICO: Faltan variables de entorno: {', '.join(missing_configs)}")
    sys.exit(1)

# --- Sensores de Interés ---
VALID_SENSOR_IDS = [
    "112598.0.198384", "113104.0.198385", "113105.0.198386", "112599.0.200746",
    "112599.0.198406", "112599.0.198405", "112598.0.198381", "112599.0.199101",
    "112599.0.198398", "112599.0.197737"
]
sensor_ids_tuple = tuple(VALID_SENSOR_IDS)

# --- Calcular Rango de Fechas (últimos 6 meses) ---
months_history = 6
end_date_load = datetime.now(timezone.utc)
start_date_load = end_date_load - timedelta(days=30 * months_history)
logging.info(f"Cargando datos desde {start_date_load.date()} hasta {end_date_load.date()}")

# --- Conectar y Cargar Datos ---
conn = None
df = pd.DataFrame() # Inicializar DataFrame vacío

try:
    logging.info(f"Conectando a la BD '{db_params['database']}'...")
    conn = psycopg2.connect(**db_params)
    logging.info("Conexión exitosa.")

    # Cargar SOLO las columnas necesarias para ML y el período deseado
    sql_load_ml = """
        SELECT sensor_id, timestamp, value
        FROM public."readings"
        WHERE sensor_id IN %s
          AND timestamp >= %s
        ORDER BY timestamp; -- Ordenar por tiempo globalmente aquí
    """
    logging.info("Ejecutando consulta para cargar datos de ML...")
    df = pd.read_sql_query(sql_load_ml, conn, params=(sensor_ids_tuple, start_date_load))
    logging.info(f"Se cargaron {len(df):,} registros.")

except (Exception, psycopg2.Error) as error:
    logging.error(f"Error durante la conexión o carga de datos: {error}", exc_info=True)
    # df seguirá vacío si hubo error
finally:
    if conn:
        conn.close()
        logging.info("Conexión a PostgreSQL cerrada.")

# --- Verificar si se cargaron datos ---
if df.empty:
    logging.error("No se cargaron datos. Revisa la conexión, la consulta SQL o si la tabla está vacía en el rango solicitado.")
    sys.exit(1)

# --- INICIO: Exploración y Verificación de Datos ---

print("\n" + "="*30 + " ANÁLISIS INICIAL DE DATOS " + "="*30)

# --- 1. Inspección Básica (Forma, Tipos, Nulos) ---
print("\n1. Información General y Tipos de Datos:")
df.info()

print("\nPrimeras 5 filas:")
print(df.head())

print("\nÚltimas 5 filas:")
print(df.tail())

print("\nConteo de Valores Nulos por Columna:")
print(df.isnull().sum())

# --- Limpieza Básica Obligatoria ---
print("\nRealizando limpieza básica...")
# Convertir timestamp a datetime (si read_sql_query no lo hizo automáticamente)
if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce', utc=True)
    logging.info("Columna 'timestamp' convertida a datetime.")
# Convertir value a numérico (si no lo es)
if not pd.api.types.is_numeric_dtype(df['value']):
    df['value'] = pd.to_numeric(df['value'], errors='coerce')
    logging.info("Columna 'value' convertida a numérico.")

# Comprobar nulos OTRA VEZ después de la conversión (errors='coerce' crea NaNs)
print("\nNulos DESPUÉS de conversión de tipos:")
nulls_after_conversion = df.isnull().sum()
print(nulls_after_conversion)
if nulls_after_conversion['timestamp'] > 0 or nulls_after_conversion['value'] > 0:
    logging.warning("Se encontraron NaNs después de convertir tipos (posibles datos corruptos).")
    # Decisión: Eliminar filas con NaNs en columnas críticas
    df.dropna(subset=['timestamp', 'value'], inplace=True)
    logging.info(f"Filas con NaNs en 'timestamp' o 'value' eliminadas. Filas restantes: {len(df)}")

# --- Establecer índice de tiempo y ordenar ---
try:
    df.set_index('timestamp', inplace=True)
    df.sort_index(inplace=True)
    logging.info("Índice 'timestamp' establecido y DataFrame ordenado.")
except Exception as e_index:
    logging.error(f"Error al establecer índice de tiempo: {e_index}")
    sys.exit(1)


# --- 2. Análisis Descriptivo (Estadísticas) ---
print("\n" + "="*30 + " ESTADÍSTICAS DESCRIPTIVAS " + "="*30)
print("\n2.A. Estadísticas Generales para 'value' (Todos los sensores):")
print(df['value'].describe())

print("\n2.B. Estadísticas para 'value' POR SENSOR:")
# Usar try-except por si algún sensor quedó sin datos después de limpiar NaNs
try:
    stats_by_sensor = df.groupby('sensor_id')['value'].describe()
    print(stats_by_sensor.to_string()) # .to_string() para ver todas las columnas/filas
except KeyError:
    print("Error: Columna 'sensor_id' no encontrada después del preprocesamiento.")
except Exception as e_stats:
    print(f"Error al calcular estadísticas por sensor: {e_stats}")

# --- 3. Verificación del Rango Temporal ---
print("\n" + "="*30 + " RANGO TEMPORAL " + "="*30)
if not df.empty:
    min_ts = df.index.min()
    max_ts = df.index.max()
    print(f"\n3. Rango de Tiempo de los Datos Cargados:")
    print(f"   - Primera Lectura: {min_ts}")
    print(f"   - Última Lectura:  {max_ts}")
    time_span_days = (max_ts - min_ts).days
    print(f"   - Cobertura Total: {time_span_days} días aprox.")
    if time_span_days < (30 * months_history - 30): # Dar margen de un mes
        logging.warning(f"La cobertura de tiempo ({time_span_days} días) parece menor a los {months_history} meses solicitados.")
else:
    print("\n3. No se pueden verificar fechas (DataFrame vacío).")


# --- 4. Análisis de Sensores ---
print("\n" + "="*30 + " ANÁLISIS POR SENSOR " + "="*30)
print("\n4.A. Número de Sensores Únicos Cargados:")
# Usar try-except por si 'sensor_id' no existe
try:
    num_sensores = df['sensor_id'].nunique()
    print(f"   {num_sensores} sensores únicos encontrados.")
    if num_sensores != len(VALID_SENSOR_IDS):
        logging.warning(f"Se esperaban {len(VALID_SENSOR_IDS)} sensores pero se encontraron {num_sensores}.")
except KeyError:
    print("Error: Columna 'sensor_id' no encontrada.")

print("\n4.B. Conteo de Registros por Sensor:")
try:
    counts_per_sensor = df['sensor_id'].value_counts().sort_index()
    print(counts_per_sensor)
    # Identificar sensores con muy pocos datos (ej. menos de 100)
    sensores_pocos_datos = counts_per_sensor[counts_per_sensor < 100]
    if not sensores_pocos_datos.empty:
        logging.warning(f"\nSensores con MUY POCOS registros (<100) en el período cargado:")
        print(sensores_pocos_datos)
        logging.warning("  -> Considera excluirlos del entrenamiento o investiga por qué tienen pocos datos.")
except KeyError:
    print("Error: Columna 'sensor_id' no encontrada.")


# --- 5. Visualización (EDA Clave) ---
print("\n" + "="*30 + " VISUALIZACIÓN DE DATOS " + "="*30)
print("\n5.A. Graficando Series de Tiempo POR SENSOR (puede generar varias ventanas)...")
try:
    sensores_a_graficar = df['sensor_id'].unique()
    print(f"  Generando gráficos para {len(sensores_a_graficar)} sensores...")
    for sensor_id in sensores_a_graficar:
        df_sensor = df[df['sensor_id'] == sensor_id]
        if df_sensor.empty: continue

        plt.figure(figsize=(15, 4)) # Tamaño ajustado para muchas gráficas
        plt.plot(df_sensor.index, df_sensor['value'], marker='.', linestyle='-', markersize=2, label=f'Sensor {sensor_id}')
        plt.title(f'Lecturas vs Tiempo - Sensor: {sensor_id}')
        plt.xlabel('Timestamp')
        plt.ylabel('Value')
        plt.grid(True)
        plt.legend()
        plt.tight_layout()
        plt.show(block=False) # block=False intenta no esperar a que cierres cada ventana
        plt.pause(0.5) # Pequeña pausa para que las ventanas se muestren

    print("\n  (Puede que necesites cerrar las ventanas de gráficos manualmente)")
    # Esperar a que se cierren todas (o añadir un input si son demasiadas)
    # plt.show() # Llama a show() al final para mantenerlas abiertas si block=False no funciona bien

except KeyError:
     print("Error: Columna 'sensor_id' no encontrada para graficar.")
except Exception as e_plot:
    logging.error(f"Error durante la generación de gráficos: {e_plot}")

print("\n" + "="*30 + " FIN DEL ANÁLISIS INICIAL " + "="*30)
print("\nRevisa la salida y los gráficos:")
print("- ¿Los tipos de datos son correctos?")
print("- ¿Hay valores nulos inesperados?")
print("- ¿El rango de valores ('min', 'max', 'std') para cada sensor tiene sentido?")
print("- ¿La cobertura de tiempo es la esperada?")
print("- ¿Todos los sensores tienen suficientes datos?")
print("- En los gráficos por sensor: ¿ves patrones claros, estacionalidad, tendencias, outliers obvios?")
print("\nSi los datos parecen correctos y los entiendes, el siguiente paso es la Ingeniería de Características.")