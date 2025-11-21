import psycopg2
import os
from dotenv import load_dotenv
import sys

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
    print(f"ERROR CRÍTICO: Faltan variables de entorno obligatorias: {', '.join(missing_configs)}")
    sys.exit(1)

# --- Variable de Conexión ---
conn = None

# --- Comando SQL para añadir la restricción ---
# Usamos un nombre común, pero puedes cambiarlo si prefieres
constraint_name = "_sensor_timestamp_uc"
sql_add_constraint = f"""
    ALTER TABLE public.readings
    ADD CONSTRAINT {constraint_name} UNIQUE (sensor_id, timestamp);
"""

try:
    # --- Conectar a la Base de Datos ---
    print(f"Conectando a la BD '{db_params['database']}' para añadir restricción...")
    conn = psycopg2.connect(**db_params)
    # ¡Importante para DDL! Necesitas confirmar los cambios explícitamente.
    # Puedes usar autocommit=True o manejar la transacción manualmente.
    # Usaremos manejo manual aquí.
    conn.autocommit = False
    print("Conexión exitosa.")
    cur = conn.cursor() # Necesitamos un cursor

    # --- Ejecutar el comando ALTER TABLE ---
    print(f"\nIntentando ejecutar: {sql_add_constraint.strip()}")
    try:
        cur.execute(sql_add_constraint)
        conn.commit() # <<<--- CONFIRMAR el cambio en la BD si execute tuvo éxito
        print(f"¡ÉXITO! Comando ALTER TABLE ejecutado y confirmado. Restricción '{constraint_name}' añadida (o ya existía y no dio error grave).")
        print("Ahora puedes ejecutar el script de backfill.")

    except psycopg2.Error as e_alter:
        # Manejar errores específicos que indican que ya existe o hay duplicados
        conn.rollback() # Deshacer la transacción DDL si falló
        # Códigos de error comunes de PostgreSQL:
        # 42P07: duplicate_table (o relation already exists para índices/constraints)
        # 23505: unique_violation (si intentas añadir UNIQUE y YA hay duplicados)
        if e_alter.pgcode == '42P07':
             print(f"INFORMACIÓN: La restricción '{constraint_name}' o una con el mismo propósito probablemente ya existe.")
             print("Puedes proceder con el script de backfill.")
        elif e_alter.pgcode == '23505':
             print(f"ERROR CRÍTICO: No se pudo añadir la restricción porque ya existen datos duplicados en la combinación ('sensor_id', 'timestamp') en la tabla 'readings'.")
             print(f"  Error Detallado: {e_alter.pgerror}")
             print("  Necesitas LIMPIAR los duplicados en la base de datos ANTES de añadir la restricción y ejecutar el backfill.")
             sys.exit(1) # Salir porque no se puede continuar sin limpiar
        else:
             # Otro error de base de datos
             print(f"ERROR al ejecutar ALTER TABLE: {e_alter}")
             print(f"  Código PG: {e_alter.pgcode}, Error PG: {e_alter.pgerror}")
             sys.exit(1) # Salir por error inesperado

    print("-------------------------------------------------")
    cur.close()

except (Exception, psycopg2.Error) as error:
    print(f"\n--- ERROR de Conexión o General ---")
    print(f"Error: {error}")
    print("-------------------------------------")
    if conn: conn.rollback() # Asegurar rollback en caso de error de conexión inicial
finally:
    if conn:
        conn.close()
        print("\nConexión a PostgreSQL cerrada.")