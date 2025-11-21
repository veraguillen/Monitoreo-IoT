import psycopg2
import pandas as pd # Lo usamos para mostrar el schema fácilmente
import os
from dotenv import load_dotenv
import sys
from typing import Optional # Para type hints

# --- Cargar Configuración y Parámetros de BD (Reutiliza tu lógica) ---
load_dotenv(override=True)
db_params = {
    'host': os.getenv('DB_HOST'), 'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME'), 'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'), 'sslmode': os.getenv('DB_SSLMODE', 'require')
}
# --- Verificar variables esenciales (como en scripts anteriores) ---
required_configs = {'DB_HOST': db_params['host'], 'DB_NAME': db_params['database'], 'DB_USER': db_params['user'], 'DB_PASSWORD': db_params['password']}
missing_configs = [k for k, v in required_configs.items() if v is None]
if missing_configs:
    print(f"ERROR CRÍTICO: Faltan variables de entorno obligatorias: {', '.join(missing_configs)}")
    sys.exit(1)

# --- Variables Globales ---
conn = None
constraint_exists = False
constraint_name_found: Optional[str] = None

try:
    # --- Conectar a la Base de Datos ---
    print("Conectando a la BD para verificar estructura y restricción...")
    conn = psycopg2.connect(**db_params)
    print("Conexión exitosa.")
    cur = conn.cursor() # Necesitamos un cursor

    # --- 1. Verificar Esquema de la Tabla (Opcional pero útil) ---
    sql_schema = """
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'readings'
        ORDER BY ordinal_position;
    """
    print("\n--- Esquema Actual de la Tabla 'readings' ---")
    try:
        df_schema = pd.read_sql_query(sql_schema, conn)
        print(df_schema.to_string(index=False))
    except Exception as e_schema:
        print(f"No se pudo obtener el esquema: {e_schema}")
    print("------------------------------------------")

    # --- 2. Verificar la Restricción UNIQUE en (sensor_id, timestamp) ---
    # Consulta SQL usando information_schema
    sql_check_constraint = """
        SELECT
            tc.constraint_name
        FROM
            information_schema.table_constraints AS tc
        JOIN
            information_schema.key_column_usage AS kcu
            ON tc.constraint_name = kcu.constraint_name
            AND tc.table_schema = kcu.table_schema
            AND tc.table_name = kcu.table_name
        WHERE
            tc.constraint_type = 'UNIQUE'
            AND tc.table_schema = 'public'       -- Esquema
            AND tc.table_name = 'readings'       -- Tabla
            AND kcu.column_name IN ('sensor_id', 'timestamp') -- Columnas que deben estar
        GROUP BY
            tc.constraint_name, tc.table_name  -- Agrupar por nombre de constraint y tabla
        HAVING
            -- Asegura que AMBAS columnas estén presentes y NINGUNA OTRA en esta constraint
            COUNT(kcu.column_name) = 2
            AND ARRAY_AGG(kcu.column_name::text ORDER BY kcu.ordinal_position)::text[] = ARRAY['sensor_id', 'timestamp']::text[];
            -- Compara el array agregado de nombres de columna (ordenado) con el array esperado
            -- ::text[] es un cast explícito a array de texto para la comparación
    """
    print("\n--- Verificando Restricción UNIQUE en ('sensor_id', 'timestamp') ---")
    try:
        cur.execute(sql_check_constraint)
        result = cur.fetchone() # Intentar obtener una fila

        if result:
            constraint_exists = True
            constraint_name_found = result[0] # Guardar el nombre encontrado
            print(f"¡ÉXITO! Se encontró la restricción UNIQUE: '{constraint_name_found}'")
        else:
            constraint_exists = False
            print("¡ADVERTENCIA! No se encontró una restricción UNIQUE específica en ('sensor_id', 'timestamp').")
            print("  -> El backfill con 'ON CONFLICT (sensor_id, timestamp)' fallará o no evitará duplicados.")
            print("  -> Necesitas ejecutar en tu BD:")
            print("     ALTER TABLE public.readings ADD CONSTRAINT _sensor_timestamp_uc UNIQUE (sensor_id, timestamp);")

    except (Exception, psycopg2.Error) as e_constraint:
        print(f"Error al ejecutar la consulta para verificar la restricción: {e_constraint}")
        print("  -> No se pudo confirmar la existencia de la restricción.")

    print("--------------------------------------------------------------------")
    cur.close() # Cerrar el cursor

except (Exception, psycopg2.Error) as error:
    print(f"\n--- ERROR de Conexión o General ---")
    print(f"Error: {error}")
    print("-------------------------------------")
finally:
    if conn:
        conn.close()
        print("\nConexión a PostgreSQL cerrada.")

# --- Resultado Final ---
print("\n--- Verificación Completada ---")
if constraint_exists:
    print(f"Resultado: La restricción UNIQUE ('sensor_id', 'timestamp') llamada '{constraint_name_found}' EXISTE.")
    print("Puedes proceder con el script de backfill que usa ON CONFLICT (sensor_id, timestamp).")
else:
    print("Resultado: La restricción UNIQUE ('sensor_id', 'timestamp') NO EXISTE o no pudo ser verificada.")
    print("¡NO ejecutes el script de backfill hasta que añadas la restricción en la base de datos!")
    # sys.exit(1) # Descomenta esta línea si quieres que el script falle si no existe la restricción