# --- Archivo: create_anomaly_table.py ---
# Script para crear manualmente la tabla 'reading_anomalies'

import psycopg2
import os
from dotenv import load_dotenv
import sys
import logging

# --- Configuración de Logging ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- Cargar Configuración y Parámetros de BD ---
load_dotenv(override=True)
db_params = {
    'host': os.getenv('DB_HOST'), 'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME'), 'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'), 'sslmode': os.getenv('DB_SSLMODE', 'require')
}
# --- Verificar variables esenciales ---
required_configs = {'DB_HOST': db_params['host'], 'DB_NAME': db_params['database'], 'DB_USER': db_params['user'], 'DB_PASSWORD': db_params['password']}
missing_configs = [k for k, v in required_configs.items() if v is None]
if missing_configs:
    logging.error(f"ERROR CRÍTICO: Faltan variables de entorno obligatorias: {', '.join(missing_configs)}")
    sys.exit(1)

# --- Variable de Conexión ---
conn = None

# --- Comando SQL para CREAR la tabla ---
# Asegúrate de que el tipo de 'reading_id' coincida con 'public.readings.id' (VARCHAR según tu schema)
# y que el nombre de la tabla referenciada ('public.readings') y columna ('id') sean correctos.
sql_create_table = """
CREATE TABLE IF NOT EXISTS public.reading_anomalies (
    id SERIAL PRIMARY KEY,
    reading_id VARCHAR NOT NULL UNIQUE REFERENCES public.readings(id) ON DELETE CASCADE,
    prediction_timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    model_version VARCHAR(50),
    anomaly_score FLOAT NOT NULL
);
"""

# --- Comandos SQL para añadir Índices (si la tabla se acaba de crear) ---
# Usamos CREATE INDEX IF NOT EXISTS para evitar errores si ya existen
sql_create_indices = """
CREATE INDEX IF NOT EXISTS ix_reading_anomalies_id ON public.reading_anomalies (id);
CREATE INDEX IF NOT EXISTS ix_reading_anomalies_reading_id ON public.reading_anomalies (reading_id);
CREATE INDEX IF NOT EXISTS ix_reading_anomalies_prediction_timestamp ON public.reading_anomalies (prediction_timestamp);
"""

# --- Comando SQL para añadir Comentario (si la tabla se acaba de crear) ---
sql_add_comment = """
COMMENT ON TABLE public.reading_anomalies IS 'Stores detected anomalies for readings, linking back to the original reading';
"""

try:
    # --- Conectar a la Base de Datos ---
    logging.info(f"Conectando a la BD '{db_params['database']}' para crear tabla 'reading_anomalies'...")
    conn = psycopg2.connect(**db_params)
    conn.autocommit = False # Manejar transacción manualmente
    logging.info("Conexión exitosa.")
    cur = conn.cursor()

    # --- Ejecutar el comando CREATE TABLE ---
    logging.info("\nIntentando ejecutar CREATE TABLE IF NOT EXISTS...")
    try:
        cur.execute(sql_create_table)
        # No podemos saber fácilmente si se creó o ya existía con IF NOT EXISTS,
        # pero si no hay error, podemos continuar.
        logging.info("Comando CREATE TABLE ejecutado (o la tabla ya existía).")

        # --- Ejecutar comandos para ÍNDICES y COMENTARIO ---
        # Estos también se ejecutarán sin error si ya existen gracias a IF NOT EXISTS
        logging.info("Intentando crear índices (IF NOT EXISTS)...")
        cur.execute(sql_create_indices)
        logging.info("Comandos CREATE INDEX ejecutados.")

        logging.info("Intentando añadir comentario a la tabla...")
        cur.execute(sql_add_comment)
        logging.info("Comando COMMENT ON TABLE ejecutado.")

        # --- Confirmar todos los cambios ---
        conn.commit()
        logging.info("¡ÉXITO! Tabla 'reading_anomalies' asegurada/creada con índices y comentario.")
        logging.info("Puedes continuar con la configuración del scheduler y la aplicación.")

    except psycopg2.Error as e_create:
        # Si ocurre un error aquí, es probable que sea más grave que "ya existe"
        conn.rollback() # Deshacer transacción si falló
        logging.error(f"ERROR al ejecutar comandos DDL para 'reading_anomalies': {e_create}")
        logging.error(f"  Código PG: {e_create.pgcode}, Error PG: {e_create.pgerror}")
        # Salir si no se pudo crear/asegurar la tabla
        sys.exit(1)

    cur.close()

except (Exception, psycopg2.Error) as error:
    logging.error(f"\n--- ERROR de Conexión o General ---")
    logging.error(f"Error: {error}")
    if conn: conn.rollback() # Asegurar rollback
finally:
    if conn:
        try:
            conn.close()
            logging.info("\nConexión a PostgreSQL cerrada.")
        except Exception as e_close:
            logging.error(f"Error al cerrar conexión: {e_close}")