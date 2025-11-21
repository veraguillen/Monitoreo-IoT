from fastapi import APIRouter, HTTPException, Response, status, Depends
from fastapi.responses import JSONResponse
from app.db.session import get_db
from sqlalchemy.orm import Session
import logging

from app.services.dashboard_services import DashboardService  
from app.core.security import get_current_user
from app.models.user import User

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

router = APIRouter()
logging.info("APIRouter inicializado.")

@router.get("/")
async def dashboards(db: Session = Depends(get_db)):
    logging.info("Recibida petición GET en /api/v1/dashboards/")
    try:
        service = DashboardService(db)
        data, status_code = await service.get_dashboards()  
        if status_code != 200:
            logging.warning(f"Error al obtener dashboards: código de estado {status_code}")
            raise HTTPException(status_code=status_code, detail="Error obtaining dashboards")
        logging.info("Dashboards obtenidos exitosamente.")
        return JSONResponse(content=data)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener dashboards.")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error inesperado al obtener dashboards")

@router.get("/stats")
async def database_statistics(db: Session = Depends(get_db)):
    logging.info("Recibida petición GET en /stats")
    try:
        service = DashboardService(db)
        data, status_code = await service.get_database_statistics() 
        if status_code != 200:
            logging.warning(f"Error al obtener estadísticas de la base de datos: código de estado {status_code}")
            raise HTTPException(status_code=status_code, detail=data["detail"])
        logging.info("Estadísticas de la base de datos obtenidas exitosamente.")
        return JSONResponse(content=data)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener estadísticas de la base de datos.")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error inesperado al obtener estadísticas de la base de datos")

@router.get("/temperature")
async def temperature_dashboard(db: Session = Depends(get_db)):
    logging.info("Recibida petición GET en /temperature")
    try:
        service = DashboardService(db)
        data, status_code = await service.get_temperature_dashboard()

        if status_code != 200:
            logging.warning(f"Error al obtener dashboard de temperatura: código de estado {status_code}")
            
            detail = data.get("detail", "Error desconocido al obtener el dashboard") if isinstance(data, dict) else "Error desconocido al obtener el dashboard"
            raise HTTPException(status_code=status_code, detail=detail)

        logging.info("Dashboard de temperatura obtenido exitosamente.")
        return JSONResponse(content=data)

    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener dashboard de temperatura.")
        raise HTTPException(status_code=500, detail=f"Error inesperado: {str(e)}")

@router.get("/historical")
async def historical_dashboards(
    sensor_id: str = None,
    start_date: str = None,
    end_date: str = None,
    db: Session = Depends(get_db)
):
    logging.info("Recibida petición GET en /historical")
    try:
        service = DashboardService(db)
        data, status_code = await service.get_historical_dashboards(sensor_id, start_date, end_date)  
        if status_code != 200:
            logging.warning(f"Error al obtener dashboards históricos: código de estado {status_code}")
            raise HTTPException(status_code=status_code, detail=data["detail"])
        logging.info("Dashboards históricos obtenidos exitosamente.")
        return JSONResponse(content=data)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener dashboards históricos.")
        raise HTTPException(status_code=500, detail="Error inesperado al obtener dashboards históricos")

@router.get("/live-data")
async def live_data_dashboard(db: Session = Depends(get_db)):
    """
    Endpoint para obtener datos en vivo para el dashboard.
    """
    logging.info("Recibida petición GET en /live-data")
    try:
        service = DashboardService(db)
        data, status_code = await service.get_live_data_dashboard()  
        if status_code != 200:
            logging.warning(f"Error al obtener datos en vivo: código de estado {status_code}")
            raise HTTPException(status_code=status_code, detail="Error obtaining live data")
        logging.info("Datos en vivo obtenidos exitosamente.")
        return JSONResponse(content=data)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener datos en vivo.")
        raise HTTPException(status_code=500, detail="Error inesperado al obtener datos en vivo")
from fastapi import APIRouter, HTTPException, Response, status, Depends
from fastapi.responses import JSONResponse
from app.db.session import get_db
from sqlalchemy.orm import Session
import logging

from app.services.dashboard_services import DashboardService  # Importa el DashboardService
# from app.services.dashboards_sensores import get_dashboards, get_temperature_dashboard, get_live_dashboards, get_historical_dashboards, get_database_statistics  # Elimina estas importaciones
from app.core.security import get_current_user
from app.models.user import User
from app.services.audit_service import AuditService

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

router = APIRouter()
logging.info("APIRouter inicializado.")

@router.get("/")
async def dashboards(db: Session = Depends(get_db)):
    logging.info("Recibida petición GET en /api/v1/dashboards/")
    try:
        service = DashboardService(db)
        data, status_code = await service.get_dashboards()  # Llama al método del servicio
        if status_code != 200:
            logging.warning(f"Error al obtener dashboards: código de estado {status_code}")
            raise HTTPException(status_code=status_code, detail="Error obtaining dashboards")
        logging.info("Dashboards obtenidos exitosamente.")
        return JSONResponse(content=data)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener dashboards.")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error inesperado al obtener dashboards")

@router.get("/stats")
async def database_statistics(db: Session = Depends(get_db)):
    logging.info("Recibida petición GET en /stats")
    try:
        service = DashboardService(db)
        data, status_code = await service.get_database_statistics()  # Llama al método del servicio
        if status_code != 200:
            logging.warning(f"Error al obtener estadísticas de la base de datos: código de estado {status_code}")
            raise HTTPException(status_code=status_code, detail=data["detail"])
        logging.info("Estadísticas de la base de datos obtenidas exitosamente.")
        return JSONResponse(content=data)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener estadísticas de la base de datos.")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error inesperado al obtener estadísticas de la base de datos")

@router.get("/temperature")
async def temperature_dashboard(db: Session = Depends(get_db)):
    logging.info("Recibida petición GET en /temperature")
    try:
        service = DashboardService(db)
        data, status_code = await service.get_temperature_dashboard()

        if status_code != 200:
            logging.warning(f"Error al obtener dashboard de temperatura: código de estado {status_code}")
            # Verificar si data es un diccionario y tiene "detail"
            detail = data.get("detail", "Error desconocido al obtener el dashboard") if isinstance(data, dict) else "Error desconocido al obtener el dashboard"
            raise HTTPException(status_code=status_code, detail=detail)

        logging.info("Dashboard de temperatura obtenido exitosamente.")
        return JSONResponse(content=data)

    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener dashboard de temperatura.")
        raise HTTPException(status_code=500, detail=f"Error inesperado: {str(e)}")

@router.get("/historical")
async def historical_dashboards(
    sensor_id: str = None,
    start_date: str = None,
    end_date: str = None,
    id: int = None,
    db: Session = Depends(get_db)
):
    logging.info("Recibida petición GET en /historical")
    try:
        #buscamos usuario 
        user = await AuditService.get_user_by_id(db, id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        service = DashboardService(db)
        data, status_code = await service.get_historical_dashboards(sensor_id, start_date, end_date)  # Llama al método del servicio
        if status_code != 200:
            logging.warning(f"Error al obtener dashboards históricos: código de estado {status_code}")
            raise HTTPException(status_code=status_code, detail=data["detail"])
        logging.info("Dashboards históricos obtenidos exitosamente.")

        logging.info("Inicia save de audit de busqueda de dashboards históricos.")
        # Registrar evento de las busqueda
        AuditService.log_event(
            db=db,
            user_id=user.id,
            event_type="HISTORICAL_FIND",
            details={
                "sensor_id": sensor_id,
                "start_date": start_date,
                "end_date": end_date
            }
        )
        logging.info("Audit de busqueda de dashboards históricos guardado exitosamente.")

        return JSONResponse(content=data)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener dashboards históricos.")
        raise HTTPException(status_code=500, detail="Error inesperado al obtener dashboards históricos")

@router.get("/live-data")
async def live_data_dashboard(db: Session = Depends(get_db)):
    """
    Endpoint para obtener datos en vivo para el dashboard.
    """
    logging.info("Recibida petición GET en /live-data")
    try:
        service = DashboardService(db)
        data, status_code = await service.get_live_data_dashboard()  # Llama al método del servicio
        if status_code != 200:
            logging.warning(f"Error al obtener datos en vivo: código de estado {status_code}")
            raise HTTPException(status_code=status_code, detail="Error obtaining live data")
        logging.info("Datos en vivo obtenidos exitosamente.")
        return JSONResponse(content=data)
    except HTTPException as e:
        raise e
    except Exception as e:
        logging.exception("Error inesperado al obtener datos en vivo.")
        raise HTTPException(status_code=500, detail="Error inesperado al obtener datos en vivo")