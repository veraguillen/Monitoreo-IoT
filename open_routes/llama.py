import requests
import json
from datetime import datetime

# Configuración de OpenRouter
OPENROUTER_API_KEY = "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"  # Reemplaza con tu clave
SITE_URL = "http://localhost"  # Opcional: URL de tu sitio
SITE_NAME = "Sensor Dashboard"  # Opcional: Nombre de tu sitio

def generate_text_with_openrouter(prompt):
    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "HTTP-Referer": SITE_URL,
                "X-Title": SITE_NAME,
                "Content-Type": "application/json"
            },
            data=json.dumps({
                "model": "meta-llama/llama-3.2-11b-vision-instruct:free",
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            })
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except requests.RequestException as e:
        print(f"Error al consultar OpenRouter: {e}")
        return "No se pudo generar la explicación."

# Ejemplo: Generar texto para datos en vivo
live_summary = {
    "current_temperature": 25.5,
    "current_pressure": 1013.5,
    "avg_temperature": 25.3
}

prompt = f"""
Eres un asistente que explica datos de sensores a usuarios no técnicos. Dados los siguientes datos en vivo de los últimos minutos:
- Temperatura actual: {live_summary['current_temperature']}°C
- Presión actual: {live_summary['current_pressure']} hPa
- Temperatura promedio: {live_summary['avg_temperature']}°C
Genera una explicación breve y clara en español para mostrar en un dashboard.
"""

live_text = generate_text_with_openrouter(prompt)
print(f"Texto generado: {live_text}")