<<<<<<< HEAD
# app/scheduler.py
import logging
import sys 
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.base import JobLookupError 
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING: 
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__) 

# --- Importaciones Críticas ---
try:
    from app.db.session import SessionLocal 
    db_session_imported = True
except ImportError as e_imp_db:
    msg = f"Error crítico: No se pudo importar SessionLocal desde app.db.session: {e_imp_db}. El scheduler no puede funcionar."
    logger.critical(msg)

    raise RuntimeError(msg) from e_imp_db

try:
    from app.services.sensors_service import ArgosSystem 
except ImportError as e_imp_argos:
    logger.error(f"No se pudo importar ArgosSystem. Las tareas que lo usan fallarán: {e_imp_argos}")
    
    class ArgosSystem:
        def __init__(self, db: Optional['Session'] = None): # Añadir db si es necesario
            logger.warning("Usando ArgosSystem placeholder debido a error de importación.")
        def update_live_data(self):
            logger.error("Método update_live_data llamado en ArgosSystem placeholder.")
        def calculate_hourly_averages(self):
            logger.error("Método calculate_hourly_averages llamado en ArgosSystem placeholder.")

try:
    # Tarea de detección de anomalías
    from app.services.anomaly_detection_task import check_recent_readings_for_anomalies
    anomaly_task_imported = True
except ImportError as e_imp_anomaly:
    logger.error(f"Error al importar check_recent_readings_for_anomalies: {e_imp_anomaly}. El job de anomalías no se añadirá.")
    anomaly_task_imported = False
    # Placeholder si es necesario para que el código no falle al referenciarlo
    def check_recent_readings_for_anomalies():
        logger.error("Función check_recent_readings_for_anomalies placeholder llamada.")


scheduler = BackgroundScheduler(daemon=True, timezone="UTC") # daemon=True es útil para que no bloquee la salida

# --- IDs únicos para CADA job ---
ANOMALY_JOB_ID = "anomaly_detection_job"
LIVE_DATA_JOB_ID = "update_live_data_job"
HOURLY_AVG_JOB_ID = "calculate_hourly_averages_job"

# --- Funciones de Job ---
def update_live_data_job():
    """Tarea para actualizar datos en vivo."""
    job_logger = logging.getLogger(f"{__name__}.{LIVE_DATA_JOB_ID}")
    db: Optional['Session'] = None
    try:
        db = SessionLocal()
        job_logger.info("Ejecutando job...")
        system = ArgosSystem(db=db) # Pasar la sesión de BD
        system.update_live_data()
        job_logger.info("Job completado.")
    except Exception as e:
        job_logger.error(f"Error en job: {str(e)}", exc_info=True)
    finally:
        if db:
            db.close()
            job_logger.debug("Sesión de BD cerrada.")

def calculate_hourly_averages_job():
    """Tarea para calcular promedios horarios."""
    job_logger = logging.getLogger(f"{__name__}.{HOURLY_AVG_JOB_ID}")
    db: Optional['Session'] = None
    try:
        db = SessionLocal()
        job_logger.info("Ejecutando job...")
        system = ArgosSystem(db=db) # Pasar la sesión de BD
        if hasattr(system, 'calculate_hourly_averages'):
            system.calculate_hourly_averages()
            job_logger.info("Job completado.")
        else:
            job_logger.error("El método 'calculate_hourly_averages' no existe en ArgosSystem (posiblemente usando placeholder).")
    except Exception as e:
        job_logger.error(f"Error en job: {str(e)}", exc_info=True)
    finally:
        if db:
            db.close()
            job_logger.debug("Sesión de BD cerrada.")

# --- Función Principal para Iniciar/Configurar ---
def start_scheduler():
    """Añade TODOS los jobs necesarios y arranca el scheduler."""
    global scheduler 

    if not db_session_imported:
        logger.error("No se puede iniciar el scheduler porque SessionLocal no se importó correctamente.")
        return

    if not scheduler.running:
        logger.info("Iniciando APScheduler...")
        try:
            live_data_interval_minutes = 5
            logger.info(f"Añadiendo job '{LIVE_DATA_JOB_ID}' cada {live_data_interval_minutes} minutos.")
            scheduler.add_job(
                func=update_live_data_job,
                trigger=IntervalTrigger(minutes=live_data_interval_minutes),
                id=LIVE_DATA_JOB_ID,
                name="Update Live Sensor Data",
                replace_existing=True,
                max_instances=3 
            )

            logger.info(f"Añadiendo job '{HOURLY_AVG_JOB_ID}' diariamente a las 00:05 UTC.")
            scheduler.add_job(
                func=calculate_hourly_averages_job,
                trigger=CronTrigger(hour=0, minute=5, timezone="UTC"), 
                id=HOURLY_AVG_JOB_ID,
                name="Calculate Hourly Averages",
                replace_existing=True,
                max_instances=1
            )

            if anomaly_task_imported:
                anomaly_interval_minutes = 6
                logger.info(f"Añadiendo job '{ANOMALY_JOB_ID}' cada {anomaly_interval_minutes} minutos.")
                scheduler.add_job(
                    check_recent_readings_for_anomalies, 
                    trigger=IntervalTrigger(minutes=anomaly_interval_minutes),
                    id=ANOMALY_JOB_ID,
                    name="Check Readings for Anomalies",
                    replace_existing=True,
                    max_instances=1,
                    misfire_grace_time=120
                )
            else:
                logger.warning(f"No se pudo añadir job '{ANOMALY_JOB_ID}' porque la tarea no se importó correctamente.")

            scheduler.start()
            logger.info("APScheduler iniciado con jobs configurados.")

        except Exception as e_sched_start:
            logger.error(f"Error al iniciar APScheduler o añadir jobs: {e_sched_start}", exc_info=True)
           
            if scheduler.running:
                scheduler.shutdown(wait=False)
    else:
        logger.info("APScheduler ya está corriendo.")

def stop_scheduler():
    """Detiene el scheduler limpiamente."""
    global scheduler
    if scheduler.running:
        try:
            logger.info("Intentando detener APScheduler...")
            scheduler.shutdown() 
            logger.info("APScheduler detenido.")
        except Exception as e_shutdown:
            logger.error(f"Error al detener APScheduler: {e_shutdown}", exc_info=True)
    else:
        logger.info("APScheduler no estaba corriendo.")



=======
# scheduler.py (versión corregida)
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from app.db.session import get_db
from app.services.sensors_service import ArgosSystem

logger = logging.getLogger(__name__)


def update_live_data_job():
    db = None
    try:
        db = next(get_db())
        system = ArgosSystem(db=db)
        system.update_live_data()  # Ahora llama al método corregido
    except Exception as e:
        logging.error(f"Error al actualizar datos en vivo: {str(e)}")
        if db:
            db.rollback()
    finally:
        if db:
            db.close()

def start_scheduler():
    scheduler = BackgroundScheduler()

    # Configurar jobs con manejo adecuado de sesiones
    scheduler.add_job(
        func=update_live_data_job,
        trigger='interval',
        minutes=5,
        max_instances=3  # Prevenir ejecuciones paralelas excesivas
    )

    # Programar cálculo de promedios horarios
    scheduler.add_job(
        func=lambda: calculate_hourly_averages_job(),
        trigger='cron',
        hour=0,
        minute=5  # Ejecutar a las 00:05 para evitar colisiones
    )

    scheduler.start()

def calculate_hourly_averages_job():
    try:
        with get_db() as db:
            system = ArgosSystem(db=db)
            system.calculate_hourly_averages()
    except Exception as e:
        logger.error(f"Error en cálculo de promedios: {str(e)}")


# import logging
# from datetime import datetime
# from apscheduler.schedulers.background import BackgroundScheduler
# from app.db.session import get_db
# from app.services.sensors_service import ArgosSystem

# logger = logging.getLogger(__name__)


# def update_live_data_job():
#     try:
#         with get_db() as db:
#             system = ArgosSystem(db=db)
#             system.update_live_data()
#     except Exception as e:
#         logger.error(f"Error al actualizar datos en vivo: {str(e)}")

# def start_scheduler():
#     scheduler = BackgroundScheduler()

#     # Configurar jobs con manejo adecuado de sesiones
#     scheduler.add_job(
#         func=update_live_data_job,
#         trigger='interval',
#         minutes=30,
#         max_instances=3  # Prevenir ejecuciones paralelas excesivas
#     )

#     # Programar cálculo de promedios horarios
#     scheduler.add_job(
#         func=lambda: calculate_hourly_averages_job(),
#         trigger='cron',
#         hour=0,
#         minute=5  # Ejecutar a las 00:05 para evitar colisiones
#     )

#     scheduler.start()

# def calculate_hourly_averages_job():
#     try:
#         with get_db() as db:
#             system = ArgosSystem(db=db)
#             system.calculate_hourly_averages()
#     except Exception as e:
#         logger.error(f"Error en cálculo de promedios: {str(e)}")
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
