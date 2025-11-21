<<<<<<< HEAD
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet
from io import BytesIO
import logging
import httpx
import matplotlib.pyplot as plt
import numpy as np
from typing import Dict, List
from datetime import datetime
from app.schemas.report import ReportConfig

async def generate_report(report_config: ReportConfig) -> bytes:
    """Genera reporte PDF con gráficos usando datos históricos"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    try:
        # Cabecera del reporte
        story.append(Paragraph("Reporte Analítico de Sensores", styles['Title']))
        story.append(Spacer(1, 12))
        story.append(Paragraph(
            f"Periodo: {report_config.start_date.strftime('%d/%m/%Y')} - {report_config.end_date.strftime('%d/%m/%Y')}",
            styles['Heading3']
        ))
        story.append(Spacer(1, 24))

        sensor_data = {}
        
        async with httpx.AsyncClient(timeout=30) as client:
            # Obtener y procesar datos
            for sensor_id in report_config.sensors:
                try:
                    # Obtener datos históricos
                    response = await client.get(
                        "http://localhost:8000/api/v1/dashboards/historical",
                        params={
                            "sensor_id": sensor_id,
                            "start_date": report_config.start_date.isoformat(),
                            "end_date": report_config.end_date.isoformat()
                        }
                    )
                    response.raise_for_status()
                    
                    data = response.json()
                    if data.get("data") and data["data"]:
                        historical = data["data"][0].get("historicalData", [])
                        values = []
                        for entry in historical:
                            try:
                                # Manejar diferentes formatos numéricos
                                value = entry.get("value")
                                if isinstance(value, str):
                                    value = float(value.replace(',', '.'))
                                else:
                                    value = float(value)
                                values.append(value)
                            except (TypeError, ValueError, KeyError) as e:
                                logging.warning(f"Valor inválido en {sensor_id}: {entry.get('value')}")
                                continue

                        if values:
                            sensor_data[sensor_id] = {
                                "stats": calculate_stats(values),
                                "historical": values,
                                "unit": get_unit(sensor_id)  # Agregar unidad del sensor
                            }
                            logging.info(f"Datos válidos para {sensor_id}: {len(values)} registros")
                        
                except Exception as e:
                    logging.error(f"Error en sensor {sensor_id}: {str(e)}")

        # Filtrar sensores con datos válidos
        valid_sensors = {k: v for k, v in sensor_data.items() 
                        if v.get("historical") and len(v["historical"]) > 0}
        
        if not valid_sensors:
            story.append(Paragraph("No se encontraron datos válidos para generar gráficos", 
                                 styles['Heading3']))
            doc.build(story)
            return buffer.getvalue()

        # Generar gráficos
        story.append(Paragraph("Tendencias de Sensores", styles['Heading2']))
        story += await generate_line_charts(valid_sensors, styles)
         
        story.append(Spacer(1, 24))
        story.append(Paragraph("Estadísticas Comparativas", styles['Heading2']))
        bar_chart = await generate_bar_chart(valid_sensors, styles)
        if bar_chart:
            story.append(bar_chart)

        doc.build(story)
        return buffer.getvalue()
        
    except Exception as e:
        logging.error(f"Error general: {str(e)}")
        raise
    finally:
        buffer.close()

def get_unit(sensor_id: str) -> str:
    """Determina la unidad del sensor basado en su ID"""
    # Mapeo de IDs a unidades
    unit_map = {
        "112599.0.198405": "PSI",  # SUCCIÓN Compresor 1
        "112599.0.197737": "PSI",  # SUCCIÓN Compresor 1
        "112599.0.198406": "AMPS",  # CONSUMO AMPS Compresor 1
        "112599.0.198398": "AMPS",  # CONSUMO AMPS Compresor 1
        "112599.0.200746": "HZ",  # VELOCIDAD Compresor 1
        "112599.0.199101": "HZ",  # VELOCIDAD Compresor 1
        "112598.0.198384": "°C",  # TEMP AIRE Cámara 1
        "112598.0.198381": "°C",  # TEMP AIRE Cámara 1
        "113104.0.198385": "°C",  # TEMP AIRE Cámara 2
        "113105.0.198386": "°C"   # TEMP AIRE Cámara 3
    }
    return unit_map.get(sensor_id, "")

async def generate_line_charts(sensor_data: Dict, styles) -> List:
    """Genera gráficos de líneas para sensores con datos"""
    elements = []
    for sensor_id, data in sensor_data.items():
        if not data.get("historical"):
            continue
        plt.figure(figsize=(8, 4))
        plt.plot(data["historical"], color='#2c7bb6', linewidth=1.5)
        plt.title(f"Tendencia - Sensor {sensor_id}")
        plt.xlabel("Muestras")
        plt.ylabel(f"Valor ({data['unit']})")
        plt.grid(alpha=0.3)
        img_buffer = BytesIO()
        plt.savefig(img_buffer, format='png', bbox_inches='tight')
        plt.close()
        img_buffer.seek(0)
        elements.append(Paragraph(f"Sensor: {sensor_id}", styles['Heading4']))
        elements.append(Image(img_buffer, width=500, height=250))  # Pasar directamente img_buffer
        elements.append(Spacer(1, 15))
    return elements

async def generate_bar_chart(sensor_data: Dict, styles) -> Image:
    """Genera gráfico de barras comparativo"""
    if not sensor_data:
        return None
    
    # Preparar datos estadísticos
    sensors = []
    data = [[], [], []]
    
    for sensor_id, values in sensor_data.items():
        stats = values.get("stats")
        if stats:
            sensors.append(f"{sensor_id[-6:]} ({values['unit']})")  # Incluir unidad en el label
            data[0].append(stats["min"] if stats["min"] is not None else 0)
            data[1].append(stats["max"] if stats["max"] is not None else 0)
            data[2].append(stats["avg"] if stats["avg"] is not None else 0)

    if not sensors:
        return None
    
    # Configurar gráfico
    plt.figure(figsize=(10, 6))
    x = np.arange(len(sensors))
    width = 0.25
    
    plt.bar(x - width, data[0], width, label='Mínimo', color='#1f77b4')
    plt.bar(x, data[1], width, label='Máximo', color='#ff7f0e')
    plt.bar(x + width, data[2], width, label='Promedio', color='#2ca02c')
    
    plt.title('Comparación de Estadísticas')
    plt.xlabel('Sensores')
    plt.ylabel('Valores')
    plt.xticks(x, sensors, rotation=45)
    plt.legend()
    plt.tight_layout()
    
    img_buffer = BytesIO()
    plt.savefig(img_buffer, format='png', dpi=150)
    plt.close()
    img_buffer.seek(0)
    
    return Image(img_buffer, width=500, height=300)  # Pasar directamente img_buffer

def calculate_stats(values: List[float]) -> Dict:
    """Calcula estadísticas con manejo robusto de datos"""
    valid_values = [v for v in values if v is not None]
    if not valid_values:
        return {"min": None, "max": None, "avg": None}
    
    return {
        "min": min(valid_values),
        "max": max(valid_values),
        "avg": sum(valid_values) / len(valid_values)
    }
=======
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from io import BytesIO
import logging
import httpx
from typing import Dict, List
from datetime import datetime
from app.schemas.report import ReportConfig
from app.services.charts import generate_line_charts, generate_bar_chart  
import os
from dotenv import load_dotenv


load_dotenv()

VITE_API_BASE_URL = os.getenv("VITE_API_BASE_URL", "http://localhost:8000/api/v1")

async def generate_report(report_config: ReportConfig) -> bytes:
    """
    Generates a PDF report with sensor charts.
    Heavy dependencies (like Matplotlib and NumPy) are lazy-imported in the helper functions.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    try:
        # Header of the report
        story.append(Paragraph("Reporte Analítico de Sensores", styles['Title']))
        story.append(Spacer(1, 12))
        story.append(Paragraph(
            f"Periodo: {report_config.start_date.strftime('%d/%m/%Y')} - {report_config.end_date.strftime('%d/%m/%Y')}",
            styles['Heading3']
        ))
        story.append(Spacer(1, 24))

        sensor_data: Dict[str, Dict] = {}

        # Get historical data from the API
        async with httpx.AsyncClient(timeout=30) as client:
            for sensor_id in report_config.sensors:
                try:
                    response = await client.get(
                        # "http://localhost:8000/api/v1/dashboards/historical",
                         f"{VITE_API_BASE_URL}/dashboards/historical",
                        params={
                            "sensor_id": sensor_id,
                            "start_date": report_config.start_date.isoformat(),
                            "end_date": report_config.end_date.isoformat()
                        }
                    )
                    response.raise_for_status()
                    data = response.json()
                    if data.get("data") and data["data"]:
                        historical = data["data"][0].get("historicalData", [])
                        values = []
                        for entry in historical:
                            try:
                                value = entry.get("value")
                                if isinstance(value, str):
                                    value = float(value.replace(',', '.'))
                                else:
                                    value = float(value)
                                values.append(value)
                            except (TypeError, ValueError, KeyError):
                                logging.warning(f"Valor inválido en {sensor_id}: {entry.get('value')}")
                                continue

                        if values:
                            # We include the unit by calling our helper function.
                            sensor_data[sensor_id] = {
                                "stats": calculate_stats(values),
                                "historical": values,
                                "unit": get_unit(sensor_id)
                            }
                            logging.info(f"Datos válidos para {sensor_id}: {len(values)} registros")
                except Exception as e:
                    logging.error(f"Error en sensor {sensor_id}: {str(e)}")
        
        # Filter sensors with valid historical data
        valid_sensors = {k: v for k, v in sensor_data.items() if v.get("historical") and len(v["historical"]) > 0}
        if not valid_sensors:
            story.append(Paragraph("No se encontraron datos válidos para generar gráficos", styles['Heading3']))
            doc.build(story)
            return buffer.getvalue()

        # Generate the line charts (using lazy-loaded functions in charts.py)
        story.append(Paragraph("Tendencias de Sensores", styles['Heading2']))
        story += await generate_line_charts(valid_sensors, styles)

        # Generate the comparative bar chart
        story.append(Spacer(1, 24))
        story.append(Paragraph("Estadísticas Comparativas", styles['Heading2']))
        bar_chart = await generate_bar_chart(valid_sensors, styles)
        if bar_chart:
            story.append(bar_chart)

        doc.build(story)
        return buffer.getvalue()

    except Exception as e:
        logging.error(f"Error general: {str(e)}")
        raise
    finally:
        buffer.close()

def calculate_stats(values: List[float]) -> Dict:
    """
    Calculate and return min, max, and average of a list of float values.
    """
    valid_values = [v for v in values if v is not None]
    if not valid_values:
        return {"min": None, "max": None, "avg": None}
    return {
        "min": min(valid_values),
        "max": max(valid_values),
        "avg": sum(valid_values) / len(valid_values)
    }

def get_unit(sensor_id: str) -> str:
    """
    Determine the measurement unit for a sensor based on its ID.
    """
    unit_map = {
        "112599.0.198405": "PSI",  # SUCCIÓN Compresor 1
        "112599.0.197737": "PSI",
        "112599.0.198406": "AMPS",  # CONSUMO AMPS Compresor 1
        "112599.0.198398": "AMPS",
        "112599.0.200746": "HZ",    # VELOCIDAD Compresor 1
        "112599.0.199101": "HZ",
        "112598.0.198384": "°C",    # TEMP AIRE Cámara 1
        "112598.0.198381": "°C",
        "113104.0.198385": "°C",    # TEMP AIRE Cámara 2
        "113105.0.198386": "°C"     # TEMP AIRE Cámara 3
    }
    return unit_map.get(sensor_id, "")


# from reportlab.lib.pagesizes import letter
# from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
# from reportlab.lib.styles import getSampleStyleSheet
# from io import BytesIO
# import logging
# import httpx
# import matplotlib.pyplot as plt
# import numpy as np
# from typing import Dict, List
# from datetime import datetime
# from app.schemas.report import ReportConfig

# async def generate_report(report_config: ReportConfig) -> bytes:
#     """Genera reporte PDF con gráficos usando datos históricos"""
#     buffer = BytesIO()
#     doc = SimpleDocTemplate(buffer, pagesize=letter)
#     styles = getSampleStyleSheet()
#     story = []

#     try:
#         # Cabecera del reporte
#         story.append(Paragraph("Reporte Analítico de Sensores", styles['Title']))
#         story.append(Spacer(1, 12))
#         story.append(Paragraph(
#             f"Periodo: {report_config.start_date.strftime('%d/%m/%Y')} - {report_config.end_date.strftime('%d/%m/%Y')}",
#             styles['Heading3']
#         ))
#         story.append(Spacer(1, 24))

#         sensor_data = {}
        
#         async with httpx.AsyncClient(timeout=30) as client:
#             # Obtener y procesar datos
#             for sensor_id in report_config.sensors:
#                 try:
#                     # Obtener datos históricos
#                     response = await client.get(
#                         "http://localhost:8000/api/v1/dashboards/historical",
#                         params={
#                             "sensor_id": sensor_id,
#                             "start_date": report_config.start_date.isoformat(),
#                             "end_date": report_config.end_date.isoformat()
#                         }
#                     )
#                     response.raise_for_status()
                    
#                     data = response.json()
#                     if data.get("data") and data["data"]:
#                         historical = data["data"][0].get("historicalData", [])
#                         values = []
#                         for entry in historical:
#                             try:
#                                 # Manejar diferentes formatos numéricos
#                                 value = entry.get("value")
#                                 if isinstance(value, str):
#                                     value = float(value.replace(',', '.'))
#                                 else:
#                                     value = float(value)
#                                 values.append(value)
#                             except (TypeError, ValueError, KeyError) as e:
#                                 logging.warning(f"Valor inválido en {sensor_id}: {entry.get('value')}")
#                                 continue

#                         if values:
#                             sensor_data[sensor_id] = {
#                                 "stats": calculate_stats(values),
#                                 "historical": values,
#                                 "unit": get_unit(sensor_id)  # Agregar unidad del sensor
#                             }
#                             logging.info(f"Datos válidos para {sensor_id}: {len(values)} registros")
                        
#                 except Exception as e:
#                     logging.error(f"Error en sensor {sensor_id}: {str(e)}")

#         # Filtrar sensores con datos válidos
#         valid_sensors = {k: v for k, v in sensor_data.items() 
#                         if v.get("historical") and len(v["historical"]) > 0}
        
#         if not valid_sensors:
#             story.append(Paragraph("No se encontraron datos válidos para generar gráficos", 
#                                  styles['Heading3']))
#             doc.build(story)
#             return buffer.getvalue()

#         # Generar gráficos
#         story.append(Paragraph("Tendencias de Sensores", styles['Heading2']))
#         story += await generate_line_charts(valid_sensors, styles)
         
#         story.append(Spacer(1, 24))
#         story.append(Paragraph("Estadísticas Comparativas", styles['Heading2']))
#         bar_chart = await generate_bar_chart(valid_sensors, styles)
#         if bar_chart:
#             story.append(bar_chart)

#         doc.build(story)
#         return buffer.getvalue()
        
#     except Exception as e:
#         logging.error(f"Error general: {str(e)}")
#         raise
#     finally:
#         buffer.close()

# def get_unit(sensor_id: str) -> str:
#     """Determina la unidad del sensor basado en su ID"""
#     # Mapeo de IDs a unidades
#     unit_map = {
#         "112599.0.198405": "PSI",  # SUCCIÓN Compresor 1
#         "112599.0.197737": "PSI",  # SUCCIÓN Compresor 1
#         "112599.0.198406": "AMPS",  # CONSUMO AMPS Compresor 1
#         "112599.0.198398": "AMPS",  # CONSUMO AMPS Compresor 1
#         "112599.0.200746": "HZ",  # VELOCIDAD Compresor 1
#         "112599.0.199101": "HZ",  # VELOCIDAD Compresor 1
#         "112598.0.198384": "°C",  # TEMP AIRE Cámara 1
#         "112598.0.198381": "°C",  # TEMP AIRE Cámara 1
#         "113104.0.198385": "°C",  # TEMP AIRE Cámara 2
#         "113105.0.198386": "°C"   # TEMP AIRE Cámara 3
#     }
#     return unit_map.get(sensor_id, "")

# async def generate_line_charts(sensor_data: Dict, styles) -> List:
#     """Genera gráficos de líneas para sensores con datos"""
#     elements = []
#     for sensor_id, data in sensor_data.items():
#         if not data.get("historical"):
#             continue
#         plt.figure(figsize=(8, 4))
#         plt.plot(data["historical"], color='#2c7bb6', linewidth=1.5)
#         plt.title(f"Tendencia - Sensor {sensor_id}")
#         plt.xlabel("Muestras")
#         plt.ylabel(f"Valor ({data['unit']})")
#         plt.grid(alpha=0.3)
#         img_buffer = BytesIO()
#         plt.savefig(img_buffer, format='png', bbox_inches='tight')
#         plt.close()
#         img_buffer.seek(0)
#         elements.append(Paragraph(f"Sensor: {sensor_id}", styles['Heading4']))
#         elements.append(Image(img_buffer, width=500, height=250))  # Pasar directamente img_buffer
#         elements.append(Spacer(1, 15))
#     return elements

# async def generate_bar_chart(sensor_data: Dict, styles) -> Image:
#     """Genera gráfico de barras comparativo"""
#     if not sensor_data:
#         return None
    
#     # Preparar datos estadísticos
#     sensors = []
#     data = [[], [], []]
    
#     for sensor_id, values in sensor_data.items():
#         stats = values.get("stats")
#         if stats:
#             sensors.append(f"{sensor_id[-6:]} ({values['unit']})")  # Incluir unidad en el label
#             data[0].append(stats["min"] if stats["min"] is not None else 0)
#             data[1].append(stats["max"] if stats["max"] is not None else 0)
#             data[2].append(stats["avg"] if stats["avg"] is not None else 0)

#     if not sensors:
#         return None
    
#     # Configurar gráfico
#     plt.figure(figsize=(10, 6))
#     x = np.arange(len(sensors))
#     width = 0.25
    
#     plt.bar(x - width, data[0], width, label='Mínimo', color='#1f77b4')
#     plt.bar(x, data[1], width, label='Máximo', color='#ff7f0e')
#     plt.bar(x + width, data[2], width, label='Promedio', color='#2ca02c')
    
#     plt.title('Comparación de Estadísticas')
#     plt.xlabel('Sensores')
#     plt.ylabel('Valores')
#     plt.xticks(x, sensors, rotation=45)
#     plt.legend()
#     plt.tight_layout()
    
#     img_buffer = BytesIO()
#     plt.savefig(img_buffer, format='png', dpi=150)
#     plt.close()
#     img_buffer.seek(0)
    
#     return Image(img_buffer, width=500, height=300)  # Pasar directamente img_buffer

# def calculate_stats(values: List[float]) -> Dict:
#     """Calcula estadísticas con manejo robusto de datos"""
#     valid_values = [v for v in values if v is not None]
#     if not valid_values:
#         return {"min": None, "max": None, "avg": None}
    
#     return {
#         "min": min(valid_values),
#         "max": max(valid_values),
#         "avg": sum(valid_values) / len(valid_values)
#     }
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
