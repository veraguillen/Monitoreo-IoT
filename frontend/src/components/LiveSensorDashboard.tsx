import { FC } from "react";
import { useQuery } from "@tanstack/react-query";
import apiClient from "../api/apiClient";
import { AlertTriangle, Battery, Signal } from "lucide-react";

// Definición de interfaces directamente en el archivo
interface LiveSensor {
  sensor_id: string;
  name: string;
  value: number;
  status: "normal" | "warning" | "critical" | "unknown";
  battery: number;
  signal: number;
  lastUpdate: string;
  minValue: number;
  maxValue: number;
  unit: string;
  age_seconds: number;
}

interface DashboardResponse {
  dashboards: {
    id: string;
    name: string;
    parameters: LiveSensor[];
  }[];
}

const fetchLiveSensors = async (): Promise<LiveSensor[]> => {
  try {
    const response = await apiClient.get<DashboardResponse>("/dashboards/live");
    const dashboards = response.data.dashboards;

    if (!dashboards || dashboards.length === 0 || !dashboards[0]?.parameters) {
      return [];
    }

    return dashboards[0].parameters || [];
  } catch (error: any) {
    console.error("Error fetching live sensors:", error);
    throw new Error(
      error.response?.data?.detail || "Failed to fetch live sensor data"
    );
  }
};

const LiveSensorDashboard: FC = () => {
  const {
    data: sensors,
    isLoading,
    error,
  } = useQuery({
    queryKey: ["liveSensors"],
    queryFn: fetchLiveSensors,
    refetchInterval: 15 * 60 * 1000, // 15 minutos
    staleTime: 14 * 60 * 1000, // 14 minutos para considerar datos "frescos"
    retry: 2,
    retryDelay: 1000,
  });

  const sensorsToDisplay = sensors || [];

  const getStatusColor = (status: LiveSensor["status"]): string => {
    switch (status) {
      case "critical":
        return "text-red-500";
      case "warning":
        return "text-yellow-500";
      default:
        return "text-green-500";
    }
  };

  const getBatteryColor = (level: number): string => {
    if (level > 70) return "text-green-500";
    if (level > 30) return "text-yellow-500";
    return "text-red-500";
  };

  const getSignalColor = (level: number): string => {
    if (level > 70) return "text-green-500";
    if (level > 30) return "text-yellow-500";
    return "text-red-500";
  };

  const formatAge = (ageSeconds: number): string => {
    if (ageSeconds < 60) return `${ageSeconds}s`;
    const minutes = Math.floor(ageSeconds / 60);
    return `${minutes}m`;
  };

  const renderSensorCard = (sensor: LiveSensor) => (
    <div
      key={sensor.sensor_id}
      className="p-4 border border-gray-200 rounded-lg bg-white shadow-sm"
    >
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-lg font-semibold text-gray-800">{sensor.name}</h3>
        <AlertTriangle className={`h-5 w-5 ${getStatusColor(sensor.status)}`} />
      </div>
      <div className="text-2xl font-bold">
        {sensor.value.toFixed(1)}
        {sensor.unit}
      </div>
      <div className="text-sm text-gray-500">
        Antigüedad: {formatAge(sensor.age_seconds)}
      </div>
      <div className="flex justify-between mt-2 text-sm">
        <div>
          <Battery className={`h-4 w-4 ${getBatteryColor(sensor.battery)}`} />
          <span className="ml-1">{sensor.battery.toFixed(1)}%</span>
        </div>
        <div>
          <Signal className={`h-4 w-4 ${getSignalColor(sensor.signal)}`} />
          <span className="ml-1">{sensor.signal.toFixed(1)}%</span>
        </div>
      </div>
    </div>
  );

  if (isLoading) {
    return <div className="p-6">Cargando datos en vivo...</div>;
  }

  if (error) {
    return (
      <div className="p-6 text-red-500">
        Error: {error instanceof Error ? error.message : "Unknown error"}
      </div>
    );
  }

  return (
    <div className="container mx-auto p-6">
      <h2 className="text-2xl font-bold text-gray-800 mb-4">
        Dashboard en Vivo
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {sensorsToDisplay.length > 0 ? (
          sensorsToDisplay.map(renderSensorCard)
        ) : (
          <p className="text-gray-500">No hay datos en vivo disponibles</p>
        )}
      </div>
      <div className="mt-4 text-xs text-gray-500">
        Actualiza automáticamente cada 15 minutos
      </div>
    </div>
  );
};

export default LiveSensorDashboard;

import { FC } from "react";
import { useQuery } from "@tanstack/react-query";
import apiClient from "../api/apiClient";
import { AlertTriangle, Battery, Signal } from "lucide-react";

// Definición de interfaces directamente en el archivo
interface LiveSensor {
  sensor_id: string;
  name: string;
  value: number;
  status: "normal" | "warning" | "critical" | "unknown";
  battery: number;
  signal: number;
  lastUpdate: string;
  minValue: number;
  maxValue: number;
  unit: string;
  age_seconds: number;
}

interface DashboardResponse {
  dashboards: {
    id: string;
    name: string;
    parameters: LiveSensor[];
  }[];
}

const fetchLiveSensors = async (): Promise<LiveSensor[]> => {
    try {
      const response = await apiClient.get<DashboardResponse>("/dashboards/live");
      const dashboards = response.data.dashboards;
  
      if (!dashboards || dashboards.length === 0 || !dashboards[0]?.parameters) {
         return [];
      }
      
      return dashboards[0].parameters || [];
    } catch (error: any) {
      console.error("Error fetching live sensors:", error);
      throw new Error(
        error.response?.data?.detail || "Failed to fetch live sensor data"
      );
    }
  };

const LiveSensorDashboard: FC = () => {
  const { data: sensors, isLoading, error } = useQuery({
    queryKey: ["liveSensors"],
    queryFn: fetchLiveSensors,
    refetchInterval: 15 * 60 * 1000, // 15 minutos
    staleTime: 14 * 60 * 1000, // 14 minutos para considerar datos "frescos"
    retry: 2,
    retryDelay: 1000,
  });

  const sensorsToDisplay = sensors || [];

  const getStatusColor = (status: LiveSensor["status"]): string => {
    switch (status) {
      case "critical":
        return "text-red-500";
      case "warning":
        return "text-yellow-500";
      default:
        return "text-green-500";
    }
  };

  const getBatteryColor = (level: number): string => {
    if (level > 70) return "text-green-500";
    if (level > 30) return "text-yellow-500";
    return "text-red-500";
  };

  const getSignalColor = (level: number): string => {
    if (level > 70) return "text-green-500";
    if (level > 30) return "text-yellow-500";
    return "text-red-500";
  };

  const formatAge = (ageSeconds: number): string => {
    if (ageSeconds < 60) return `${ageSeconds}s`;
    const minutes = Math.floor(ageSeconds / 60);
    return `${minutes}m`;
  };

  const renderSensorCard = (sensor: LiveSensor) => (
    <div
      key={sensor.sensor_id}
      className="p-4 border border-gray-200 rounded-lg bg-white shadow-sm"
    >
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-lg font-semibold text-gray-800">{sensor.name}</h3>
        <AlertTriangle className={`h-5 w-5 ${getStatusColor(sensor.status)}`} />
      </div>
      <div className="text-2xl font-bold">
        {sensor.value.toFixed(1)}
        {sensor.unit}
      </div>
      <div className="text-sm text-gray-500">
        Antigüedad: {formatAge(sensor.age_seconds)}
      </div>
      <div className="flex justify-between mt-2 text-sm">
        <div>
          <Battery className={`h-4 w-4 ${getBatteryColor(sensor.battery)}`} />
          <span className="ml-1">{sensor.battery.toFixed(1)}%</span>
        </div>
        <div>
          <Signal className={`h-4 w-4 ${getSignalColor(sensor.signal)}`} />
          <span className="ml-1">{sensor.signal.toFixed(1)}%</span>
        </div>
      </div>
    </div>
  );

  if (isLoading) {
    return <div className="p-6">Cargando datos en vivo...</div>;
  }

  if (error) {
    return (
      <div className="p-6 text-red-500">
        Error: {error instanceof Error ? error.message : "Unknown error"}
      </div>
    );
  }

  return (
    <div className="container mx-auto p-6">
      <h2 className="text-2xl font-bold text-gray-800 mb-4">
        Dashboard en Vivo
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {sensorsToDisplay.length > 0 ? (
          sensorsToDisplay.map(renderSensorCard)
        ) : (
          <p className="text-gray-500">No hay datos en vivo disponibles</p>
        )}
      </div>
      <div className="mt-4 text-xs text-gray-500">
        Actualiza automáticamente cada 15 minutos
      </div>
    </div>
  );
};

export default LiveSensorDashboard;