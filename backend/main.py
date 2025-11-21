import os
import logging
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.core.config import Settings
from app.api.v1.api import api_router
from app.db.base_class import Base
from app.db.session import engine
from app.scheduler import start_scheduler
import app.models.sensor
import app.models.reading
import app.models.user
from app.api.v1.endpoints import sensors

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="PharmaWatch")


origins = [
    "https://pharma-watch.vercel.app",
    "http://localhost:3000",
    "http://localhost:8000",
    "http://localhost:8080",
]

# Agregar el origin de la variable de entorno VITE_API_BASE_URL si existe
env_origin = os.getenv("VITE_API_BASE_URL")
if env_origin:
    origins.append(env_origin)
    logger.info(f"Agregado origin desde VITE_API_BASE_URL: {env_origin}")

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600
)
logger.info(f"CORS configurado para orígenes: {origins}")

# Registrar Routers API
app.include_router(api_router, prefix="/api/v1")
# app.include_router(sensors.router, prefix="/api/v1/sensors", tags=["sensors"])  <--- ELIMINA ESTA LINEA
@app.get("/ping")
async def ping():
    return {"message": "pong"}

# Agrega el exception handler para RequestValidationError
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=jsonable_encoder({"detail": exc.errors()}),
    )

@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"Incoming request: {request.method} {request.url}")
    response = await call_next(request)
    return response

@app.on_event("startup")
async def startup_event():
    logger.info("Evento startup: Iniciando aplicación...")
    logger.info("Intentando iniciar el scheduler en segundo plano...")
    try:
        start_scheduler()
        logger.info("Scheduler iniciado con éxito.")
    except Exception as e:
        logger.error(f"Fallo crítico al iniciar el scheduler durante startup: {e}", exc_info=True)
    logger.info("Evento startup completado.")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Evento shutdown: Deteniendo aplicación...")
    logger.info("Intentando detener el scheduler...")
    try:
        stop_scheduler()
        logger.info("Scheduler detenido con éxito.")
    except Exception as e:
        print("Error creating tables:", e)

    start_scheduler()