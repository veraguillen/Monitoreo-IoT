# app/api/v1/api.py
from fastapi import APIRouter
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

logger.info("Starting to import endpoints...")
from app.api.v1.endpoints import dashboards
from app.api.v1.endpoints import sensors, readings, alarms, reports, auth, users, anomalies
from app.api.v1.endpoints import analisis_descriptivo_ia
logger.info("All endpoints imported successfully")

api_router = APIRouter()

logger.info("Including routers...")
api_router.include_router(sensors.router, prefix="", tags=["sensors"])
api_router.include_router(readings.router, prefix="/readings", tags=["readings"])
api_router.include_router(alarms.router, prefix="/alarms", tags=["alarms"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(dashboards.router, prefix="/dashboards", tags=["dashboards"])
api_router.include_router(anomalies.router, prefix="/anomalies", tags=["anomalies"])
api_router.include_router(analisis_descriptivo_ia.router, prefix="/explanation", tags=["explanation"])
logger.info("All routers included successfully")