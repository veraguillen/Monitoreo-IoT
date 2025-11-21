import psycopg2
import os
from dotenv import load_dotenv
import sys
import logging
import time # Para la pausa antes de confirmar

# --- Configuración de Logging ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout) # Imprimir logs en la consola
    ]
)

# --- Cargar Configuración y Parámetros de BD ---
try:
    if load_dotenv(override=True):
        logging.info("Variables de entorno cargadas desde archivo .env.")
    else:
        logging.warning("Archivo .env no encontrado o vacío. Se usarán variables de entorno del sistema si existen.")
except Exception as e_dotenv:
    logging.error(f"Error al cargar .env: {e_dotenv}")
    # Considera salir si .env es esencial: sys.exit(1)

db_params = {
    'host': os.getenv('DB_HOST'), 'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME'), 'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'), 'sslmode': os.getenv('DB_SSLMODE', 'require')
}
# --- Verificar variables esenciales ---
required_configs = {'DB_HOST': db_params['host'], 'DB_NAME': db_params['database'], 'DB_USER': db_params['user'], 'DB_PASSWORD': db_params['password']}
missing_configs = [k for k, v in required_configs.items() if v is None]
if missing_configs:
    # --- CORRECCIÓN DE SINTAXIS APLICADA AQUÍ ---
    logging.error(f"ERROR CRÍTICO: Faltan las siguientes variables de entorno obligatorias: {', '.join(missing_configs)}")
    sys.exit(1)

# --- Variable de Conexión ---
conn = None

# --- Consultas SQL ---
sql_find_duplicates = """
    SELECT sensor_id, "timestamp", COUNT(*) as count
    FROM public.readings
    GROUP BY sensor_id, "timestamp"
    HAVING COUNT(*) > 1
    ORDER BY count DESC;
"""

sql_delete_duplicates = """
    DELETE FROM public.readings T1
    WHERE T1.ctid > (SELECT MIN(T2.ctid)
                     FROM public.readings T2
                     WHERE T1.sensor_id = T2.sensor_id
                       AND T1."timestamp" = T2."timestamp");
"""

try:
    # --- Conectar a la Base de Datos ---
    logging.info(f"Conectando a la BD '{db_params['database']}' para limpiar duplicados...")
    conn = psycopg2.connect(**db_params)
    conn.autocommit = False # Manejar transacción manualmente
    logging.info("Conexión exitosa.")
    cur = conn.cursor()

    # --- 1. Verificar Duplicados Antes de Borrar ---
    logging.info("\n--- Verificando duplicados existentes (sensor_id, timestamp) ---")
    try:
        cur.execute(sql_find_duplicates)
        duplicates = cur.fetchall()
        if duplicates:
            logging.warning(f"¡ADVERTENCIA! Se encontraron {len(duplicates)} combinaciones ('sensor_id', 'timestamp') duplicadas.")
            logging.warning("Primeros 10 duplicados encontrados:")
            for row in duplicates[:10]:
                logging.warning(f"  Sensor: {row[0]}, Timestamp: {row[1]}, Count: {row[2]}")

            # --- Confirmación del usuario (MUY RECOMENDADO) ---
            print("\n" + "="*60)
            print("¡¡¡ ATENCIÓN: ESTÁ A PUNTO DE BORRAR DATOS DUPLICADOS !!!")
            print("Se conservará UNA fila por cada combinación ('sensor_id', 'timestamp') duplicada.")
            print("ASEGÚRESE DE TENER UN RESPALDO RECIENTE DE LA TABLA 'readings'.")
            print("="*60 + "\n")
            confirm = input("Escriba 'BORRAR DUPLICADOS' (exactamente) para continuar, o cualquier otra cosa para cancelar: ")

            if confirm.strip() != 'BORRAR DUPLICADOS':
                logging.info("Operación de borrado CANCELADA por el usuario.")
                sys.exit(0) # Salir limpiamente si el usuario cancela

            logging.info("Confirmación recibida. Procediendo con el borrado...")

        else:
            logging.info("No se encontraron duplicados ('sensor_id', 'timestamp'). No se necesita limpieza.")
            # Opcional: Salir aquí si no hay nada que hacer
            # sys.exit(0)
            # Opcional: Intentar añadir la constraint directamente aquí
            # try_add_constraint(cur, conn) # Necesitarías definir esta función
            sys.exit(0) # Salir si no hay duplicados que limpiar

    except (Exception, psycopg2.Error) as e_find:
        logging.error(f"Error al buscar duplicados: {e_find}")
        conn.rollback() # Deshacer transacción si falla la búsqueda
        sys.exit(1)

    # --- 2. Ejecutar el Borrado (solo si se confirmó) ---
    logging.info("\n--- Ejecutando borrado de duplicados (conservando la fila con menor ctid)... ---")
    try:
        start_time = time.time()
        cur.execute(sql_delete_duplicates)
        deleted_count = cur.rowcount # Número de filas eliminadas
        conn.commit() # <<<--- CONFIRMAR EL BORRADO
        end_time = time.time()
        logging.info(f"¡ÉXITO! Comando DELETE ejecutado y confirmado.")
        logging.info(f"  Se eliminaron {deleted_count} filas duplicadas.")
        logging.info(f"  Tiempo de ejecución del borrado: {end_time - start_time:.2f} segundos.")

    except (Exception, psycopg2.Error) as e_delete:
        logging.error(f"ERROR al ejecutar el borrado de duplicados: {e_delete}")
        logging.error("Se realizará ROLLBACK. No se borraron filas en esta ejecución.")
        conn.rollback() # Deshacer si hubo error en el delete
        sys.exit(1)

    # --- 3. Verificar Duplicados Después de Borrar ---
    logging.info("\n--- Verificando si aún quedan duplicados... ---")
    try:
        cur.execute(sql_find_duplicates)
        remaining_duplicates = cur.fetchall()
        if not remaining_duplicates:
            logging.info("¡Verificación exitosa! No quedan duplicados ('sensor_id', 'timestamp').")
            logging.info("Ahora puedes proceder a añadir la restricción UNIQUE con el script 'add_unique_constraint.py' o manualmente.")
        else:
            # Esto sería inesperado si el DELETE funcionó bien
            logging.error(f"¡ERROR INESPERADO! Todavía se encontraron {len(remaining_duplicates)} combinaciones duplicadas después del borrado.")
            logging.error("Revisa la tabla manualmente.")

    except (Exception, psycopg2.Error) as e_verify:
        logging.error(f"Error al verificar después de borrar: {e_verify}")

    # Cerrar cursor al final de las operaciones
    cur.close()

except KeyboardInterrupt:
     logging.warning("\nInterrupción por teclado detectada. Intentando rollback y cierre...")
     if conn: conn.rollback()
except (Exception, psycopg2.Error) as error:
    logging.error(f"\n--- ERROR de Conexión o General ---")
    logging.error(f"Error: {error}", exc_info=False) # Poner exc_info=True para ver el traceback completo
    if conn: conn.rollback() # Asegurar rollback en caso de error general
finally:
    if conn:
        try:
            conn.close()
            logging.info("\nConexión a PostgreSQL cerrada.")
        except Exception as e_close:
            logging.error(f"Error al cerrar la conexión: {e_close}")