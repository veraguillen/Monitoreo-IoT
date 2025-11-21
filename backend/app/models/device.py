from typing import Dict, List

class DeviceParameter:
    def __init__(self, sensor_id: str, name: str, device_name: str, unit: str, point_type: str):
        self.sensor_id = sensor_id
        self.name = name
        self.device_name = device_name
        self.unit = unit
        self.point_type = point_type

    def to_dict(self, value: float = None, historical_data: List[Dict] = None, error_code: str = None) -> Dict:
        import random
        min_value = 0.0
        max_value = 100.0 if self.unit == "PSI" else 50.0 if self.unit in ["°C", "°F"] else 100.0
        latest_value = historical_data[-1]["value"] if historical_data and value is None else value
        status = "normal" if latest_value is not None and min_value <= float(latest_value) <= max_value else "error" if error_code else "unknown"
        return {
            "sensor_id": self.sensor_id,
            "name": self.name,
            "value": latest_value if latest_value is not None else "N/A",
            "status": status,
            "unit": self.unit,
            "minValue": min_value,
            "maxValue": max_value,
            "historicalData": historical_data or [],
            "battery": random.randint(0, 100),  # Simulado, no provisto por API
            "signal": random.randint(0, 5)      # Simulado, no provisto por API
        }