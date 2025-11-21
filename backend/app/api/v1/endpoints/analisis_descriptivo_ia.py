from fastapi import APIRouter, HTTPException, Query, Depends, Path
from httpx import AsyncClient, Timeout, ReadTimeout, HTTPStatusError
from cachetools import TTLCache
import asyncio
import os
from dotenv import load_dotenv
import logging
import json
import re
from typing import Optional, Dict, Any, List, Union
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import func, and_
from datetime import datetime

from ....models.sensor import Sensor
from ....models.reading import Reading
from ....models.alarm_config import AlarmConfig
from ....db.session import get_db

logger = logging.getLogger(__name__)
logger.info("Cargando el módulo analisis_descriptivo_ia...")

load_dotenv(override=True)

OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
if not OPENROUTER_API_KEY:
    logger.error("CRÍTICO: La variable de entorno OPENROUTER_API_KEY no está configurada.")

OPENROUTER_API_TIMEOUT_SECONDS = float(os.getenv('OPENROUTER_API_TIMEOUT', '45.0'))
OPENROUTER_MODEL = os.getenv('OPENROUTER_MODEL', 'meta-llama/llama-3.2-11b-vision-instruct:free')
OPENROUTER_SITE_URL = os.getenv('SITE_URL', 'http://localhost')
OPENROUTER_SITE_NAME = os.getenv('SITE_NAME', 'Monitorización de Sensores')
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
INTERNAL_API_BASE_URL = os.getenv('INTERNAL_API_BASE_URL', 'http://localhost:8000')

router = APIRouter(tags=["Análisis Descriptivo con IA"])

explanation_cache = TTLCache(maxsize=200, ttl=3600)
explanation_cache.clear()
logger.info("Caché de explicaciones limpiada al iniciar el módulo.")

openrouter_client_timeout = Timeout(OPENROUTER_API_TIMEOUT_SECONDS, connect=5.0)
openrouter_client = AsyncClient(timeout=openrouter_client_timeout)
internal_client_timeout = Timeout(10.0, connect=3.0)
internal_client = AsyncClient(timeout=internal_client_timeout)
logger.info(f"Clientes HTTP creados: OpenRouter (timeout={OPENROUTER_API_TIMEOUT_SECONDS}s), Interno (timeout=10s)")

VALID_DATA_SOURCE_KEYS: Dict[str, Optional[str]] = {
    "sensors_list": "/api/v1/sensors/",
    "readings_list": "/api/v1/readings/",
    "alarms_config_list": "/api/v1/alarms",
    "alarm_events_list": "/api/v1/alarm_events",
    "dashboard_summary": "/api/v1/dashboards/",
    "dashboard_stats": "/api/v1/dashboards/stats",
    "dashboard_temperature_details": None,
    "dashboard_historical_data": "/api/v1/dashboards/historical",
    "dashboard_live_data": "/api/v1/dashboards/live-data"
}
logger.info(f"Claves de fuente de datos configuradas: {list(VALID_DATA_SOURCE_KEYS.keys())}")

STATUS_NORMAL = "Normal"
STATUS_FUERA_RANGO = "Fuera de Rango"
STATUS_CERCA_LIMITE = "Cerca del Límite"
STATUS_SIN_DATOS = "Sin Datos Recientes"
STATUS_ERROR = "Error"
STATUS_SIN_RANGO = "Sin Rango Definido"
STATUS_INDETERMINADO = "Indeterminado"

async def fetch_source_data(data_key: str, query_params: Optional[Dict[str, Any]] = None, db: Session = Depends(get_db)) -> Dict[str, Any]:
    if data_key not in VALID_DATA_SOURCE_KEYS:
        logger.warning(f"Clave de fuente de datos no válida solicitada: '{data_key}'")
        raise HTTPException(status_code=400, detail=f"Invalid data source key: {data_key}")

    if data_key == "dashboard_temperature_details":
        logger.info(f"Obteniendo detalles de temperatura (con umbrales) desde BD para '{data_key}'")
        sensor_details_list = []
        try:
            latest_reading_sq = (
                db.query(
                    Reading.sensor_id,
                    Reading.value,
                    Reading.timestamp,
                    func.row_number().over(
                        partition_by=Reading.sensor_id,
                        order_by=Reading.timestamp.desc()
                    ).label('rn')
                )
                .subquery('latest_reading_sq')
            )

            results = (
                db.query(
                    Sensor.id,
                    Sensor.name,
                    AlarmConfig.min_threshold,
                    AlarmConfig.max_threshold,
                    latest_reading_sq.c.value,
                    latest_reading_sq.c.timestamp
                )
                .outerjoin(AlarmConfig, and_(Sensor.id == AlarmConfig.sensor_id, AlarmConfig.is_active == True))
                .outerjoin(latest_reading_sq, and_(Sensor.id == latest_reading_sq.c.sensor_id, latest_reading_sq.c.rn == 1))
                .filter(Sensor.active == True)
                .limit(150)
                .all()
            )

            if not results:
                logger.warning("No se encontraron sensores activos o datos para construir detalles de temperatura.")
                return {"sensor_temperature_details": [], "message": "No active sensors or data found."}

            logger.info(f"Procesando detalles para {len(results)} sensores activos.")
            for row in results:
                sensor_id, sensor_name, min_t, max_t, current_value, timestamp = row
                sensor_info = {
                    "id": sensor_id,
                    "name": sensor_name or f"ID: {sensor_id}",
                    "current_value": current_value,
                    "timestamp": timestamp.isoformat() if timestamp else None,
                    "min_threshold": min_t,
                    "max_threshold": max_t
                }
                sensor_details_list.append(sensor_info)

            return {"sensor_temperature_details": sensor_details_list}

        except SQLAlchemyError as e:
            logger.error(f"Error de BD al consultar detalles de temperatura: {str(e)}", exc_info=True)
            return {"sensor_temperature_details": [], "error": "Error al consultar detalles de los sensores."}
        except Exception as e:
            logger.error(f"Error inesperado al consultar detalles de temperatura: {str(e)}", exc_info=True)
            return {"sensor_temperature_details": [], "error": "Error inesperado al procesar datos de sensores."}

    else:
        relative_path = VALID_DATA_SOURCE_KEYS[data_key]
        if not relative_path:
            logger.error(f"Ruta relativa no definida para data_key '{data_key}'")
            raise HTTPException(status_code=500, detail=f"Internal configuration error for data source key: {data_key}")

        full_url = f"{INTERNAL_API_BASE_URL}{relative_path}"
        logger.info(f"Iniciando solicitud interna a: {full_url} con params: {query_params}")

        try:
            response = await internal_client.get(full_url, params=query_params)
            logger.info(f"Respuesta interna recibida de {full_url}. Status: {response.status_code}")
            response.raise_for_status()
            data = response.json()
            return data
        except ReadTimeout:
            logger.error(f"Timeout al obtener datos internos de {full_url}")
            raise HTTPException(status_code=504, detail=f"Gateway Timeout: Internal API {relative_path} did not respond.")
        except HTTPStatusError as e:
            error_text = e.response.text[:200] if hasattr(e.response, 'text') else "No details"
            logger.error(f"Error HTTP {e.response.status_code} de API interna {full_url}: {error_text}")
            if e.response.status_code == 404:
                raise HTTPException(status_code=503, detail=f"Internal API {relative_path} not available.")
            raise HTTPException(status_code=e.response.status_code, detail=f"Error {e.response.status_code} from internal API {relative_path}")
        except Exception as e:
            logger.error(f"Error inesperado obteniendo datos internos de {full_url}: {str(e)}", exc_info=True)
            raise HTTPException(status_code=502, detail=f"Unexpected error fetching data from internal API {relative_path}.")

def is_valid_explanation(text: str) -> bool:
    if not re.match(r'^[\w\s.,:;¡¿áéíóúÁÉÍÓÚñÑ°%()-]+$', text):
        return False
    forbidden_terms = ['farmacéutica', 'pharmawatch', 'gmp', 'farmacéutico', 'pharma', 'instalaciones industriales']
    for term in forbidden_terms:
        if term.lower() in text.lower():
            logger.warning(f"Respuesta rechazada por contener término no permitido: {term}")
            return False
    if not re.search(r'[A-ZÁÉÍÓÚÑ].*[.!?]', text):
        logger.warning("Respuesta rechazada por falta de oración completa")
        return False
    return True

async def generate_ai_explanation(prompt: str, model: str = OPENROUTER_MODEL) -> str:
    if not OPENROUTER_API_KEY:
        logger.critical("OPENROUTER_API_KEY no configurada.")
        raise HTTPException(status_code=500, detail="AI service API key not configured.")

    cache_key = (prompt, model)
    if cache_key in explanation_cache:
        cached_response = explanation_cache[cache_key]
        logger.info(f"Respuesta IA obtenida del caché (key_hash: {hash(cache_key)})")
        if is_valid_explanation(cached_response):
            return cached_response
        else:
            logger.warning(f"Respuesta cacheada inválida, eliminando: {cached_response[:200]}...")
            del explanation_cache[cache_key]

    logger.info(f"Llamando a OpenRouter. Modelo: {model}. Prompt (primeros 150 chars): {prompt[:150]}...")
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": str(OPENROUTER_SITE_URL),
        "X-Title": OPENROUTER_SITE_NAME,
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 500
    }

    try:
        logger.debug(f"Enviando POST a {OPENROUTER_API_URL}. Payload: {json.dumps(payload)}")
        response = await openrouter_client.post(OPENROUTER_API_URL, json=payload, headers=headers)
        logger.info(f"Respuesta de {OPENROUTER_API_URL}. Status: {response.status_code}. Body(preview): {response.text[:200]}...")
        response.raise_for_status()

        response_data = response.json()
        if not isinstance(response_data.get("choices"), list) or not response_data["choices"]:
            logger.error(f"Respuesta inválida de OpenRouter: 'choices' no es lista o está vacía. Data: {response_data}")
            raise HTTPException(status_code=502, detail="Invalid AI service response (choices).")

        first_choice = response_data["choices"][0]
        if not isinstance(first_choice.get("message"), dict) or first_choice["message"].get("content") is None:
            logger.error(f"Respuesta inválida de OpenRouter: 'message' o 'content' inválido. Choice: {first_choice}")
            raise HTTPException(status_code=502, detail="Invalid AI service response (message/content).")

        result_content = first_choice["message"]["content"].strip()
        if not is_valid_explanation(result_content):
            logger.warning(f"Respuesta inválida de IA: {result_content[:200]}...")
            logger.error(f"La IA generó una explicación no válida: '{result_content}'. Se devolverá un mensaje genérico.")
            return "Se produjo un error al generar la explicación. Por favor, intente de nuevo más tarde."
        
        explanation_cache[cache_key] = result_content
        logger.info(f"Respuesta IA recibida y cacheada (key_hash: {hash(cache_key)})")
        return result_content

    except ReadTimeout:
        logger.warning(f"Timeout llamando a OpenRouter ({OPENROUTER_API_TIMEOUT_SECONDS}s).")
        raise HTTPException(status_code=504, detail="Gateway Timeout: AI service did not respond.")
    except HTTPStatusError as e:
        status_code = e.response.status_code
        error_text = e.response.text[:500]
        logger.warning(f"Error HTTP {status_code} de OpenRouter: {error_text}")
        detail_msg = f"Error {status_code} from AI service."
        if status_code == 401: detail_msg = "AI service authentication failed."
        elif status_code == 429: detail_msg = "AI service rate limit exceeded."
        elif status_code == 400: detail_msg = f"AI service bad request (400): {error_text[:100]}"
        raise HTTPException(status_code=502, detail=detail_msg)
    except json.JSONDecodeError as e:
        response_text_preview = response.text[:500] if hasattr(response, 'text') else "No response text available"
        logger.error(f"Error decodificando JSON de OpenRouter: {e}. Response: {response_text_preview}")
        raise HTTPException(status_code=502, detail="Failed to decode AI service response.")
    except Exception as e:
        logger.error(f"Error inesperado en llamada a OpenRouter: {str(e)}", exc_info=True)
        raise HTTPException(status_code=503, detail="Unexpected error communicating with AI service.")

def create_ai_prompt(data_source_key: str, source_data: Dict[str, Any]) -> str:
    base_prompt_intro = """Eres un asistente IA experto en análisis de datos provenientes de la lectura de sensores. Tu objetivo es proporcionar resúmenes claros y concisos sobre el estado de estos sensores y sus mediciones. Responde únicamente en español, de forma profesional, como un especialista que explica a un equipo operativo. Evita términos técnicos complejos, contenido irrelevante o en otros idiomas. No menciones ninguna industria específica (por ejemplo, no uses términos como 'farmacéutica', 'PharmaWatch', 'GMP', 'farmacéutico', 'pharma', o 'instalaciones industriales'). En su lugar, enfócate en 'los datos de los sensores', 'las lecturas de los sensores', 'el sistema de monitorización de sensores' o frases similares. Céntrate en describir el estado actual, desviaciones y recomendaciones prácticas en 3-4 frases. Asegúrate de que el texto sea gramaticalmente correcto y coherente."""

    if data_source_key == "dashboard_temperature_details":
        sensor_details = source_data.get('sensor_temperature_details', [])
        error = source_data.get('error')

        if error:
            return f"""{base_prompt_intro}
Tarea: Informar sobre un problema al obtener datos de temperatura de los sensores.
Resumen: No se pudieron obtener los datos de temperatura debido a un error. Verifica la conexión y el estado de los sensores."""

        if not sensor_details:
            return f"""{base_prompt_intro}
Tarea: Informar que no hay datos de temperatura disponibles de los sensores.
Resumen: No hay datos recientes de temperatura para los sensores activos. Revisa el estado y la configuración de los sensores."""

        datos_con_contexto = []
        sensores_fuera_rango = []
        sensores_cerca_limite = []
        sensores_sin_lectura = []
        sensores_sin_rango_definido = []
        count_normal = 0
        count_total = len(sensor_details)

        for detail in sensor_details:
            name = detail.get('name', f"ID: {detail.get('id', 'Desconocido')}")
            value = detail.get('current_value')
            min_t = detail.get('min_threshold')
            max_t = detail.get('max_threshold')
            timestamp_str = detail.get('timestamp', 'N/A')

            timestamp_fmt = "N/A"
            if timestamp_str and timestamp_str != 'N/A':
                try:
                    dt_obj = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00')).astimezone(None)
                    timestamp_fmt = dt_obj.strftime('%d-%b %H:%M')
                except (ValueError, TypeError): timestamp_fmt = timestamp_str

            status = STATUS_INDETERMINADO
            rango_str = "No definido"
            valor_str = f"{value:.1f}°C" if isinstance(value, (int, float)) else "Sin lectura"

            if value is None:
                status = STATUS_SIN_DATOS
                sensores_sin_lectura.append(name)
            elif isinstance(min_t, (int, float)) and isinstance(max_t, (int, float)) and isinstance(value, (int, float)):
                rango_str = f"{min_t:.1f}°C - {max_t:.1f}°C"
                margen = max(0.5, (max_t - min_t) * 0.05) if (max_t > min_t) else 0.5

                if not (min_t <= value <= max_t):
                    status = STATUS_FUERA_RANGO
                    sensores_fuera_rango.append(f"{name} ({valor_str}, rango: {rango_str})")
                elif (min_t < value <= min_t + margen) or (max_t - margen <= value < max_t):
                    status = STATUS_CERCA_LIMITE
                    sensores_cerca_limite.append(f"{name} ({valor_str}, rango: {rango_str})")
                else:
                    status = STATUS_NORMAL
                    count_normal += 1
            else:
                status = STATUS_SIN_RANGO
                sensores_sin_rango_definido.append(name)

            datos_con_contexto.append(
                f"- Sensor: {name} | Valor: {valor_str} | Rango: {rango_str} | Estado: {status} | Últ. Lectura: {timestamp_fmt}"
            )

        datos_formateados = "\n".join(datos_con_contexto)

        prompt = f"""{base_prompt_intro}

Tarea: Analiza el estado actual de las lecturas de temperatura de {count_total} sensores y compáralas con sus rangos operativos.
Datos Recientes de Sensores:
{datos_formateados}

Resumen (3-4 frases concisas):
1. Describe el estado general de las lecturas de temperatura (e.g., "Lecturas de temperatura mayormente estables", "Varias lecturas de temperatura con desviaciones").
2. Menciona específicamente los grupos de sensores con problemas (fuera de rango, cerca del límite, sin lectura reciente, sin rango definido), indicando cuántos hay en cada grupo si es relevante.
3. Indica si se necesita acción y sobre qué grupos (e.g., "Es crucial revisar los sensores fuera de rango.", "Verificar los sensores sin datos recientes.").
Responde únicamente en español, en un tono claro y profesional, enfocándote en los datos de los sensores.
Ejemplo: "Las lecturas de temperatura son en general estables, con {count_normal} de {count_total} sensores operando dentro de sus rangos normales. Sin embargo, {len(sensores_fuera_rango)} {'sensor' if len(sensores_fuera_rango) == 1 else 'sensores'} están fuera de rango, y {len(sensores_sin_lectura)} no reportan datos recientes. Es prioritario investigar los sensores fuera de rango y aquellos sin lecturas." """
        return prompt

    elif data_source_key == "alarms_config_list":
        if isinstance(source_data, list):
            num_configs = len(source_data)
            active_configs = sum(1 for cfg in source_data if cfg.get('is_active') is True)
            triggered_configs = sum(1 for cfg in source_data if cfg.get('triggered') is True)
            configs_por_severidad = {}
            for cfg in source_data:
                severity = cfg.get('severity', 'Desconocida')
                configs_por_severidad[severity] = configs_por_severidad.get(severity, 0) + 1
            severidad_str = ", ".join([f"{k}: {v}" for k, v in configs_por_severidad.items()]) if configs_por_severidad else "No disponible"
        elif isinstance(source_data, dict) and 'items' in source_data and isinstance(source_data['items'], list):
            configs_list = source_data['items']
            num_configs = source_data.get('total', len(configs_list))
            active_configs = sum(1 for cfg in configs_list if cfg.get('is_active') is True)
            triggered_configs = sum(1 for cfg in configs_list if cfg.get('triggered') is True)
            severidad_str = "(Detalle por severidad no disponible en este resumen)"
        else:
            num_configs, active_configs, triggered_configs, severidad_str = 'N/A', 'N/A', 'N/A', 'N/A'
            logger.warning(f"Estructura de datos inesperada para alarms_config_list: {type(source_data)}")

        return f"""{base_prompt_intro}
Tarea: Resume el estado de las configuraciones de alarmas del sistema de monitorización de sensores en 2-3 frases.
Datos de Configuración de Alarmas: Total: {num_configs}, Activas: {active_configs}, Disparadas Actualmente: {triggered_configs}, Distribución por Severidad: {severidad_str}.
Responde únicamente en español, en un tono claro y profesional, enfocándote en los datos de los sensores.
Ejemplo: "El sistema de monitorización cuenta con {num_configs} alarmas configuradas, de las cuales {active_configs} están activas. Actualmente, {triggered_configs} alarmas se encuentran disparadas y requieren atención inmediata." """

    elif data_source_key == "dashboard_live_data":
        temp = source_data.get('current_temperature', 'N/A')
        pressure = source_data.get('current_pressure', 'N/A')
        avg_temp = source_data.get('avg_temperature', 'N/A')
        humidity = source_data.get('current_humidity', 'N/A')
        return f"""{base_prompt_intro}
Tarea: Resume las lecturas actuales de los sensores ambientales en 1-2 frases.
Datos de Sensores Ambientales: Temperatura Actual: {temp}°C, Presión Actual: {pressure} hPa, Humedad Actual: {humidity}%, Temperatura Promedio (reciente): {avg_temp}°C.
Responde únicamente en español, en un tono claro y profesional, enfocándote en los datos de los sensores.
Ejemplo: "Las lecturas actuales de los sensores indican una temperatura de {temp}°C y una humedad del {humidity}%. La presión se mantiene en {pressure} hPa." """

    elif data_source_key == "sensors_list":
        if isinstance(source_data, list):
            num_sensors = len(source_data)
            active_sensors = sum(1 for s in source_data if s.get('active') is True)
            inactive_sensors = num_sensors - active_sensors
        elif isinstance(source_data, dict) and 'items' in source_data and isinstance(source_data['items'], list):
            sensor_list = source_data['items']
            num_sensors = source_data.get('total', len(sensor_list))
            active_sensors = sum(1 for s in sensor_list if s.get('active') is True)
            inactive_sensors = num_sensors - active_sensors
        else:
            num_sensors, active_sensors, inactive_sensors = 'N/A', 'N/A', 'N/A'
            logger.warning(f"Estructura de datos inesperada para sensors_list: {type(source_data)}")

        return f"""{base_prompt_intro}
Tarea: Resume el estado de la red de sensores del sistema de monitorización en 1-2 frases.
Datos de la Red de Sensores: Total de Sensores: {num_sensors}, Sensores Activos: {active_sensors}, Sensores Inactivos: {inactive_sensors}.
Responde únicamente en español, en un tono claro y profesional, enfocándote en los datos de los sensores.
Ejemplo: "El sistema de monitorización reporta {active_sensors} de un total de {num_sensors} sensores activos. Se deben revisar los {inactive_sensors} sensores que se encuentran inactivos." """

    else:
        pretty_data_summary = json.dumps(source_data, indent=2, ensure_ascii=False, default=str)
        if len(pretty_data_summary) > 1000:
            pretty_data_summary = pretty_data_summary[:1000] + "\n... (datos truncados)"
        logger.warning(f"Usando prompt genérico para fuente de datos: {data_source_key}")
        return f"""{base_prompt_intro}
Tarea: Realiza un resumen conciso de los siguientes datos de sensores en 1-2 frases claras.
Datos de Sensores:
{pretty_data_summary}
Responde únicamente en español, en un tono claro y profesional, enfocándote en los datos de los sensores.
Ejemplo: "Los datos de los sensores indican un funcionamiento general estable, sin desviaciones críticas observadas en la información más reciente." """

@router.get(
    "/single/{data_source_key}",
    summary="Obtener Explicación IA para Fuente de Datos Única",
    description="Obtiene datos de la fuente especificada, genera un prompt y consulta a la IA para una explicación."
)
async def get_single_ai_explanation(
    data_source_key: str = Path(..., description="Clave identificadora de la fuente de datos (ej. 'dashboard_temperature_details')."),
    fields: Optional[str] = Query(None, description="Campos específicos a incluir (si aplica)."),
    sensor_id: Optional[str] = Query(None, description="ID del sensor específico a filtrar (si aplica)."),
    limit: Optional[int] = Query(None, description="Limitar número de registros (si aplica)."),
    include_prompt: bool = Query(False, description="Incluir el prompt enviado a la IA en la respuesta (para depuración)."),
    db: Session = Depends(get_db)
):
    logger.info(f"Solicitud explicación single: data_key='{data_source_key}', include_prompt={include_prompt}, params={ {'fields': fields, 'sensor_id': sensor_id, 'limit': limit} }")

    if data_source_key not in VALID_DATA_SOURCE_KEYS:
        logger.warning(f"Intento de acceso a data_source_key no válido: {data_source_key}")
        raise HTTPException(status_code=404, detail=f"Data source key '{data_source_key}' not found.")

    source_api_query_params: Dict[str, Any] = {k: v for k, v in [("fields", fields), ("sensor_id", sensor_id), ("limit", limit)] if v is not None}

    logger.debug(f"Iniciando fetch_source_data para {data_source_key}")
    source_data = await fetch_source_data(data_source_key, query_params=source_api_query_params, db=db)
    logger.debug(f"Datos obtenidos para {data_source_key} (preview): {str(source_data)[:500]}...")

    logger.debug(f"Iniciando create_ai_prompt para {data_source_key}")
    ai_prompt = create_ai_prompt(data_source_key, source_data)
    logger.info(f"Prompt generado para {data_source_key}. Longitud: {len(ai_prompt)} caracteres.")

    explanation: str
    from_cache: bool = False
    prompt_sent_to_ai = None

    prompt_sent_to_ai = ai_prompt
    logger.info(f"Iniciando generate_ai_explanation para {data_source_key}")
    try:
        explanation = await generate_ai_explanation(prompt=prompt_sent_to_ai, model=OPENROUTER_MODEL)
        if (prompt_sent_to_ai, OPENROUTER_MODEL) in explanation_cache and explanation_cache[(prompt_sent_to_ai, OPENROUTER_MODEL)] == explanation:
             from_cache = True
        else:
             from_cache = False
    except HTTPException as ai_exc:
        logger.error(f"Error de IA para {data_source_key}: {ai_exc.detail} (Status: {ai_exc.status_code})")
        raise ai_exc
    except Exception as gen_exc:
        logger.error(f"Error inesperado post-prompt para {data_source_key}: {gen_exc}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal error processing AI explanation.")

    response_payload: Dict[str, Any] = {
        "explanation": explanation,
        "data_source_key": data_source_key,
        "retrieved_from_cache": from_cache,
    }
    if include_prompt and prompt_sent_to_ai:
        response_payload["prompt_preview"] = prompt_sent_to_ai[:500] + ("..." if len(prompt_sent_to_ai) > 500 else "")

    logger.info(f"Explicación generada por IA para '{data_source_key}' enviada (cache={from_cache}).")
    return response_payload

@router.get(
    "/batch/dashboard-overview",
    summary="Obtener Múltiples Explicaciones IA para Overview del Dashboard",
    description="Ejecuta varias llamadas a IA en paralelo para generar un resumen completo del estado del dashboard."
)
async def get_dashboard_overview_explanations_batch(
    include_prompts: bool = Query(False, description="Incluir los prompts enviados a la IA en la respuesta (para depuración)."),
    db: Session = Depends(get_db)
):
    logger.info("Solicitud recibida para generar overview del dashboard en batch.")

    tasks_to_run_definitions: List[tuple[str, str, Optional[Dict[str, Any]]]] = [
        ("live_conditions", "dashboard_live_data", None),
        ("temperature_summary", "dashboard_temperature_details", None),
        ("historical_trends_short", "dashboard_historical_data", {"limit": 5}),
        ("system_alarms_status", "alarms_config_list", None),
        ("sensor_network_health", "sensors_list", None)
    ]

    async def execute_explanation_task(name_in_response: str, data_key: str, params: Optional[Dict[str, Any]]):
        task_logger = logging.getLogger(f"{__name__}.batch.{name_in_response}")
        task_logger.info(f"Iniciando sub-tarea (data_key: {data_key})")
        result = {
            "explanation": None, "status": "pending", "from_cache": False,
            "error_detail": None, "error_code": None
        }
        if include_prompts:
            result["prompt_preview"] = None

        prompt_used_in_task = None
        try:
            source_data = await fetch_source_data(data_key, query_params=params, db=db)
            task_logger.debug("Datos obtenidos.")
            ai_prompt = create_ai_prompt(data_key, source_data)
            task_logger.debug("Prompt generado.")
            prompt_used_in_task = ai_prompt

            result["explanation"] = await generate_ai_explanation(prompt=prompt_used_in_task, model=OPENROUTER_MODEL)
            
            if (prompt_used_in_task, OPENROUTER_MODEL) in explanation_cache and explanation_cache[(prompt_used_in_task, OPENROUTER_MODEL)] == result["explanation"]:
                result["from_cache"] = True
            else:
                result["from_cache"] = False

            result["status"] = "success"
            task_logger.info(f"Explicación IA obtenida (cached={result['from_cache']}).")

        except HTTPException as http_exc:
            task_logger.warning(f"Error HTTP en sub-tarea: {http_exc.detail} (Status: {http_exc.status_code})")
            result["status"] = STATUS_ERROR
            result["explanation"] = f"No se pudo generar la explicación para '{name_in_response}' debido a un error."
            result["error_detail"] = http_exc.detail
            result["error_code"] = http_exc.status_code
        except Exception as exc:
            task_logger.error(f"Error inesperado en sub-tarea: {exc}", exc_info=True)
            result["status"] = STATUS_ERROR
            result["explanation"] = f"Error interno al procesar '{name_in_response}'."
            result["error_detail"] = "Internal server error during sub-task."
            result["error_code"] = 500
        
        if include_prompts and prompt_used_in_task:
            result["prompt_preview"] = prompt_used_in_task[:300] + ("..." if len(prompt_used_in_task) > 300 else "")

        return name_in_response, result

    logger.info(f"Iniciando ejecución de {len(tasks_to_run_definitions)} sub-tareas en batch")
    
    pending_tasks = [
        execute_explanation_task(name, d_key, q_params)
        for name, d_key, q_params in tasks_to_run_definitions
    ]
    task_results_list = await asyncio.gather(*pending_tasks, return_exceptions=False)
    
    batch_response = {name: result_data for name, result_data in task_results_list}
    logger.info("Respuesta de explicaciones en batch generada.")
    return batch_response

@router.post(
    "/clear-cache",
    summary="Limpiar la Caché de Explicaciones",
    description="Elimina todas las entradas en la caché de explicaciones para forzar la generación de nuevas respuestas."
)
async def clear_explanation_cache():
    logger.info("Solicitud recibida para limpiar la caché de explicaciones.")
    try:
        cache_size_before = len(explanation_cache)
        explanation_cache.clear()
        logger.info(f"Caché de explicaciones limpiada exitosamente. Se eliminaron {cache_size_before} entradas.")
        return {"message": "Caché de explicaciones limpiada exitosamente."}
    except Exception as e:
        logger.error(f"Error al limpiar la caché: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Error al limpiar la caché de explicaciones.")