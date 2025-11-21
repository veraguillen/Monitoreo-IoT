from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from app.core.config import settings

# Convierte la URL a string
SQLALCHEMY_DATABASE_URI = str(settings.SQLALCHEMY_DATABASE_URI)

# Configura el motor de la base de datos
engine = create_engine(
    SQLALCHEMY_DATABASE_URI,
    echo=True,
    pool_size=10,          # Número de conexiones iniciales
    max_overflow=20,       # Número máximo de conexiones adicionales
    pool_timeout=30,       # Tiempo de espera para obtener una conexión
    pool_recycle=1800,     # Tiempo de vida de la conexión
)

# Configura la fábrica de sesiones
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Declara la base para los modelos
Base = declarative_base()

# Función para obtener una sesión de la base de datos (estilo FastAPI)
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as e:
        db.rollback()
        raise e
    finally:
        db.close()



"""
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from contextlib import contextmanager
from app.core.config import settings

# Convierte la URL a string
SQLALCHEMY_DATABASE_URI = str(settings.SQLALCHEMY_DATABASE_URI)

# Configura el motor de la base de datos
engine = create_engine(
    SQLALCHEMY_DATABASE_URI,
    echo=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
)

# Configura la fábrica de sesiones
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Declara la base para los modelos
Base = declarative_base()

# Función para obtener una sesión de la base de datos
@contextmanager
def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as e:
        db.rollback()  # Deshacer cambios en caso de error
        raise e
    finally:
        db.close()
        """