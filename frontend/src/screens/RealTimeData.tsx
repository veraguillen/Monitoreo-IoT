<<<<<<< HEAD
import React, { useEffect, useState } from 'react';
import { getSensors } from '../api/sensors';
import { Sensor } from '../types/sensor';
=======
import React, { useEffect, useState } from "react";
import { getSensors } from "../api/sensors";
import { Sensor } from "../types/sensor";
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb

const RealTimeData: React.FC = () => {
  const [sensors, setSensors] = useState<Sensor[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSensors = async () => {
    try {
      const response = await getSensors();
      setSensors(response.data);
      setError(null);
    } catch (err) {
<<<<<<< HEAD
      setError('Error al obtener datos de los sensores');
      console.error('Error fetching sensors:', err);
=======
      setError("Error al obtener datos de los sensores");
      console.error("Error fetching sensors:", err);
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSensors();
    // Actualizar datos cada 30 segundos
    const interval = setInterval(fetchSensors, 30000);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="p-6 bg-white rounded-lg shadow">
        <p className="text-center">Cargando datos...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6 bg-white rounded-lg shadow">
        <p className="text-red-500">{error}</p>
      </div>
    );
  }

  return (
    <div className="p-6 bg-white rounded-lg shadow">
      <h2 className="text-xl font-bold mb-4">Datos en Tiempo Real</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {sensors.map((sensor) => (
<<<<<<< HEAD
          <div key={sensor.id} className={`p-4 rounded-lg shadow ${
            sensor.status === 'alerta' ? 'bg-red-50' : 'bg-green-50'
          }`}>
=======
          <div
            key={sensor.id}
            className={`p-4 rounded-lg shadow ${
              sensor.status === "alerta" ? "bg-red-50" : "bg-green-50"
            }`}
          >
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
            <h3 className="font-semibold text-lg">{sensor.name}</h3>
            <div className="mt-2">
              <p className="text-2xl font-bold">
                {sensor.value} {sensor.unit}
              </p>
<<<<<<< HEAD
              <p className={`text-sm ${
                sensor.status === 'alerta' ? 'text-red-600' : 'text-green-600'
              }`}>
=======
              <p
                className={`text-sm ${
                  sensor.status === "alerta" ? "text-red-600" : "text-green-600"
                }`}
              >
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
                Estado: {sensor.status}
              </p>
              <div className="mt-2 text-sm text-gray-600">
                <p>Batería: {sensor.battery}%</p>
                <p>Señal: {sensor.signal}%</p>
<<<<<<< HEAD
                <p>Última actualización: {new Date(sensor.lastUpdate).toLocaleString()}</p>
                <p>Rango: {sensor.minValue} - {sensor.maxValue} {sensor.unit}</p>
=======
                <p>
                  Última actualización de datos en vivo:{" "}
                  {new Date(sensor.lastUpdate).toLocaleString()}
                </p>
                <p>
                  Rango: {sensor.minValue} - {sensor.maxValue} {sensor.unit}
                </p>
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default RealTimeData;
