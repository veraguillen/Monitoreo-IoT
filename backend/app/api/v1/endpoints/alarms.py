from fastapi import APIRouter, HTTPException, Response, status, Depends
from fastapi.responses import JSONResponse
from app.core.security import get_user_id
from app.db.session import get_db
from sqlalchemy.orm import Session
from app.schemas.alarm import AlarmCreate
from app.services.dashboard_services import DashboardService
import logging
from app.services.audit_service import AuditService

# Configuración del logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Creación de un APIRouter
router = APIRouter()
logging.info("APIRouter inicializado.")

@router.get("")
async def alarms_dashboard(db: Session = Depends(get_db)):
    """
    Endpoint para obtener el dashboard de alarmas.
    """
    logging.info("Recibida petición GET en /alarms")
    try:
        #Llama al servicio para obtener el dashboard de alarmas
        service = DashboardService(db)
        data, status_code = await service.get_alarms()  # Asegúrate de que get_alarms sea async

        # Comprueba si hubo un error al obtener el dashboard de alarmas
        if status_code != 200:
            logging.warning(f"Error al obtener alarms dashboard: código de estado {status_code}")
            raise HTTPException(status_code=status_code, detail="Error obteniendo el dashboard de alarmas")

        # Si todo está bien, devuelve los datos
        logging.info("Alarms dashboard obtenido exitosamente.")
        return JSONResponse(content=data, status_code=status_code)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener alarms dashboard.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error inesperado al obtener el dashboard de alarmas"
        )

@router.post("")
async def create_alarm(alarm_create: AlarmCreate, 
db: Session = Depends(get_db),
current_user_id: int = Depends(get_user_id)
):
    """
    Endpoint para crear una nueva alarma.
    """
    logging.info("Recibida petición POST en /alarms")
    logging.debug(f"Payload recibido: {alarm_create}")
    try:
       
        # Busca el usuario por su ID para audit
        user = await AuditService.get_user_by_id(db, current_user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        
        # Crea una instancia del servicio DashboardService
        service = DashboardService(db)
        # Llama al método create_alarm del servicio
        data, status_code = await service.create_alarm(alarm_create)  # Asegúrate de que create_alarm sea async

        # Comprueba si hubo un error al crear la alarma
        if status_code != 200:
            logging.warning(f"Error al crear alarma: código de estado {status_code}")
            detail = data.get("detail", "Error desconocido al crear la alarma")
            raise HTTPException(status_code=status_code, detail=detail)

        # Registrar evento de creación de alarma
        AuditService.log_event(
            db=db,
            user_id=user.id,
            event_type="ALARM_CREATION",
            details={"alarm-severity": alarm_create.severity,
            "alarm-id": alarm_create.id,
            "alarm-sensor-id": alarm_create.sensor_id,
            "alarm-system-id": alarm_create.system_id,
            "alarm-min-threshold": alarm_create.min_threshold,
            "alarm-max-threshold": alarm_create.max_threshold,
            "alarm-is-active": alarm_create.is_active,
            "alarm-alarm-class": alarm_create.alarm_class,
            "alarm-notification-emails": ", ".join(alarm_create.notification_emails),
            "alarm-notification-phones": ", ".join(alarm_create.notification_phones)
            }
        )

        # Si todo está bien, devuelve los datos
        logging.info("Alarma creada exitosamente.")
        return JSONResponse(content=data, status_code=status.HTTP_201_CREATED)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al crear la alarma.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error inesperado al crear la alarma"
        )