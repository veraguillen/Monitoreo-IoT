from io import BytesIO
from reportlab.platypus import Image, Paragraph, Spacer
import logging
from typing import Dict, List

async def generate_line_charts(sensor_data: Dict, styles) -> List:
    """
    Generates line charts for each sensor's historical data.
    Lazy-loads Matplotlib to avoid increasing the bundle size if not needed.
    """
    # Lazy import for heavy libraries
    import matplotlib.pyplot as plt
    from io import BytesIO
    from reportlab.platypus import Image, Paragraph, Spacer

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
        elements.append(Image(img_buffer, width=500, height=250))
        elements.append(Spacer(1, 15))

    return elements

async def generate_bar_chart(sensor_data: Dict, styles) -> Image:
    """
    Generates a comparative bar chart for sensor statistics (min, max, average).
    Lazy-loads NumPy and Matplotlib.
    """
    # Lazy imports for heavy libraries
    import matplotlib.pyplot as plt
    import numpy as np
    from io import BytesIO
    from reportlab.platypus import Image

    sensors = []
    stats_data = [[], [], []]  # Index 0: min, 1: max, 2: avg

    for sensor_id, values in sensor_data.items():
        stats = values.get("stats")
        if stats:
            sensors.append(f"{sensor_id[-6:]} ({values['unit']})")
            stats_data[0].append(stats["min"] if stats["min"] is not None else 0)
            stats_data[1].append(stats["max"] if stats["max"] is not None else 0)
            stats_data[2].append(stats["avg"] if stats["avg"] is not None else 0)

    if not sensors:
        return None

    plt.figure(figsize=(10, 6))
    x = np.arange(len(sensors))
    width = 0.25

    plt.bar(x - width, stats_data[0], width, label='Mínimo', color='#1f77b4')
    plt.bar(x, stats_data[1], width, label='Máximo', color='#ff7f0e')
    plt.bar(x + width, stats_data[2], width, label='Promedio', color='#2ca02c')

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

    return Image(img_buffer, width=500, height=300)
