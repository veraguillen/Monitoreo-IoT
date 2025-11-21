import psycopg2
import pandas as pd
import os
from dotenv import load_dotenv

# --- Cargar variables desde el archivo .env ---
# override=True es útil si alguna vez definiste variables en la terminal
# y quieres asegurarte de que se usen las del archivo .env
load_dotenv(override=True)

# --- 1. LEER DETALLES DE CONEXIÓN DESDE EL ENTORNO ---
# Lee las variables definidas en tu archivo .env
db_params = {
    'host': os.environ.get('DB_HOST'),
    'port': os.environ.get('DB_PORT', '5432'), # Usa 5432 como puerto por defecto si no se especifica
    'database': os.environ.get('DB_NAME'),
    'user': os.environ.get('DB_USER'),
    'password': os.environ.get('DB_PASSWORD'),
    'sslmode': os.environ.get('DB_SSLMODE') # Importante para conexiones seguras (ej. 'require')
}

# --- Verificación de variables esenciales ---
# Comprueba que las variables más importantes se hayan cargado desde .env
missing_vars = [var for var in ['host', 'database', 'user', 'password', 'sslmode'] if db_params[var] is None]
if missing_vars:
    print(f"ERROR CRÍTICO: Faltan las siguientes variables de entorno obligatorias en el archivo .env: {', '.join(missing_vars)}")
    exit() # Detiene la ejecución si faltan credenciales clave
# ------------------------------------------------

# Lista de tablas que sabemos que existen (basado en tu salida anterior)
# Esto ayuda a validar la entrada del usuario.
tablas_encontradas = [
    'alarm_config', 'alarms', 'alembic_version', 'audit_logs',
    'hourly_averages', 'live_readings', 'readings', 'sensors', 'users'
]

# Inicializar la variable de conexión fuera del bloque try
conn = None

try:
    # --- 2. INTENTAR CONECTAR A LA BASE DE DATOS ---
    print(f"Intentando conectar a la base de datos '{db_params['database']}' en {db_params['host']}...")
    conn = psycopg2.connect(**db_params) # Pasa los parámetros usando el diccionario
    print("¡Conexión a PostgreSQL exitosa!")

    # --- 3. INTERACCIÓN CON EL USUARIO ---
    print("\n--- Tablas disponibles en el esquema 'public' ---")
    for t in tablas_encontradas:
        print(f"- {t}")
    print("-------------------------------------------------")

    # Pedir al usuario que elija una tabla para explorar
    nombre_tabla = input("Introduce el nombre exacto de la tabla que quieres explorar: ").strip() # .strip() quita espacios extra

    # Validar si el nombre introducido está en nuestra lista de tablas conocidas
    if nombre_tabla not in tablas_encontradas:
        print(f"\nError: La tabla '{nombre_tabla}' no es una de las tablas conocidas. Por favor, introduce un nombre exacto de la lista.")
    else:
        # Si la tabla es válida, proceder a explorarla
        print(f"\n--- Explorando la Tabla: {nombre_tabla} ---")

        # --- 3.1 MOSTRAR ESTRUCTURA DE LA TABLA (Columnas y Tipos) ---
        print("\n1. Estructura (Columnas y Tipos de Datos):")
        # Consulta SQL para obtener detalles de las columnas desde information_schema
        sql_estructura = f"""
            SELECT
                column_name,    -- Nombre de la columna
                data_type,      -- Tipo de dato (ej. integer, text, timestamp)
                is_nullable,    -- Si la columna permite valores NULL ('YES' o 'NO')
                column_default  -- Valor por defecto de la columna (si tiene)
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = '{nombre_tabla}'  -- Usa la tabla elegida por el usuario
            ORDER BY ordinal_position; -- Ordena las columnas como aparecen en la tabla
        """
        try:
            # Ejecutar la consulta y cargar en un DataFrame de Pandas
            df_estructura = pd.read_sql_query(sql_estructura, conn)
            # Imprimir el DataFrame con formato de string para mejor visualización
            print(df_estructura.to_string(index=False))
        except (Exception, psycopg2.Error) as e_struct:
            print(f"  Error al obtener la estructura de la tabla '{nombre_tabla}': {e_struct}")


        # --- 3.2 MOSTRAR DATOS DE MUESTRA (Primeras 5 Filas) ---
        print(f"\n2. Datos de Muestra (Primeras 5 filas):")
        # Consulta SQL para seleccionar todas las columnas (*) de las primeras 5 filas
        # Usar comillas dobles alrededor del nombre de la tabla es más seguro en PostgreSQL
        sql_muestra = f'SELECT * FROM public."{nombre_tabla}" LIMIT 5;'
        try:
            # Ejecutar la consulta y cargar en un DataFrame
            df_muestra = pd.read_sql_query(sql_muestra, conn)
            # Verificar si la tabla está vacía antes de imprimir
            if df_muestra.empty:
                print(f"  La tabla '{nombre_tabla}' parece estar vacía o no se encontraron datos en las primeras 5 filas.")
            else:
                # Imprimir el DataFrame con los datos de muestra
                print(df_muestra)
        except (Exception, psycopg2.Error) as e_data:
            print(f"  Error al obtener datos de muestra de la tabla '{nombre_tabla}': {e_data}")

        print(f"\n--- Fin de la exploración de '{nombre_tabla}' ---")

except (Exception, psycopg2.Error) as error:
    # --- 4. MANEJO DE ERRORES GENERALES (Conexión, etc.) ---
    print(f"\n--- ERROR ---")
    print(f"Error durante la operación con la base de datos: {error}")
    print("----------------")

finally:
    # --- 5. CERRAR LA CONEXIÓN (MUY IMPORTANTE) ---
    # Este bloque se ejecuta siempre, haya habido errores o no.
    if conn is not None:
        conn.close()
        print("\nConexión a PostgreSQL cerrada.")