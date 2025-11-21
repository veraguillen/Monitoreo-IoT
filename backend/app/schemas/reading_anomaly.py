from pydantic import BaseModel, Field, ConfigDict # Importar ConfigDict
from datetime import datetime
from typing import Optional, List

class ReadingAnomalyBase(BaseModel):
    reading_id: str = Field(..., description="El ID original (string) de la lectura anómala")
    # Usamos alias para que el JSON externo use 'model_version' pero nuestro código 'anomaly_model_version'
    anomaly_model_version: Optional[str] = Field(None, alias="model_version", description="Versión del modelo/configuración usado")
    anomaly_score: float = Field(..., description="Puntuación de anomalía (más negativa es más anómala)")

class ReadingAnomalyCreate(ReadingAnomalyBase):
    pass

class ReadingAnomaly(ReadingAnomalyBase):
    id: int = Field(..., description="ID único del registro de detección de anomalía")
    prediction_timestamp: datetime
    reading_timestamp: Optional[datetime] = Field(None, description="Timestamp de la lectura original")
    reading_value: Optional[float] = Field(None, description="Valor de la lectura original")
    sensor_name: Optional[str] = Field(None, description="Nombre del sensor asociado")
  

    # Configuración Pydantic para modo ORM (from_attributes) y manejo de alias
    model_config = ConfigDict(
         from_attributes = True, # Habilita mapeo desde atributos de objeto SQLAlchemy
         populate_by_name = True # Permite usar el alias ('model_version') al validar/crear desde JSON
    )


# Usado por endpoints que devuelven múltiples anomalías (con paginación)
class ReadingAnomalyList(BaseModel):
    anomalies: List[ReadingAnomaly] = Field(..., description="Lista de anomalías detectadas")
    total: int = Field(..., description="Número total de anomalías encontradas (considerando filtros)")

