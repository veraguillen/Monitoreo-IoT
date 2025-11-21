import { FC, useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import apiClient from "../api/apiClient";
import { AlertTriangle, Battery, RefreshCw, Signal, ThermometerSun } from "lucide-react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface Sensor {
  sensor_id: string;
  name: string;
  value: number;
  unit: string;
  minValue: number;
  maxValue: number;
  status: "normal" | "warning" | "critical";
  battery: number;
  signal: number;
  lastUpdate: string;
  historicalData: Array<{
    time: string;
    value: number;
    status: "normal" | "warning" | "critical";
  }>;
}

const fetchSensors = async (): Promise<Sensor[]> => {
  const response = await apiClient.get<Sensor[]>(
    import.meta.env["VITE_API_BASE_URL"] + "/sensors"
  );

  if (!Array.isArray(response.data)) {
    throw new Error("Formato de respuesta inválido");
  }

  return response.data.map((sensor) => ({
    ...sensor,
    historicalData: sensor.historicalData.map((point) => ({
      ...point,
      time: new Date(point.time).toISOString(),
    })),
  }));
};

const SensorPanel: FC = () => {
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  const {
    data: sensors = [],
    isLoading,
    error,
    isRefetching,
    dataUpdatedAt,
  } = useQuery<Sensor[]>({
    queryKey: ["sensors"],
    queryFn: fetchSensors,
    refetchOnWindowFocus: false,
    enabled: true,
    refetchInterval: 5 * 60 * 1000, // Actualización automática cada 5 minutos
  });

  // Actualizar el estado lastUpdated cuando los datos se actualicen
  useEffect(() => {
    if (dataUpdatedAt) {
      const now = new Date(dataUpdatedAt);
      setLastUpdated(now.toLocaleString("es-ES"));
    }
  }, [dataUpdatedAt]);

  // Funciones de utilidad
  const getStatusColor = (status: Sensor["status"]): string => {
    switch (status) {
      case "critical":
        return "#ef4444";
      case "warning":
        return "#f59e0b";
      default:
        return "#10b981";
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

  const calculateProgressWidth = (
    value: number,
    min: number,
    max: number
  ): string => {
    const percentage = ((value - min) / (max - min)) * 100;
    return `${Math.min(Math.max(percentage, 0), 100)}%`;
  };

  const formatChartDate = (dateString: string) => {
    return new Date(dateString).toLocaleTimeString("es-ES", {
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  // Eliminado formatFullDateTime ya que usaremos directamente lastUpdated

  const CustomTooltip = ({ active, payload }: any) => {
    if (!active || !payload || !payload.length) return null;

    const data = payload[0].payload;
    return (
      <div className="bg-white p-3 rounded-lg shadow-md border border-gray-200">
        <p className="font-semibold text-sm">
          {data.value.toFixed(1)} {payload[0].unit || ""}
        </p>
        <p className="text-xs text-gray-500">
          {new Date(data.time).toLocaleDateString("es-ES", {
            day: "2-digit",
            month: "short",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
          })}
        </p>
      </div>
    );
  };

  const renderSensorCard = (sensor: Sensor) => (
    <div
      key={sensor.sensor_id}
      className="p-4 border border-gray-200 rounded-lg hover:border-blue-500 transition-colors duration-200 bg-white"
    >
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center space-x-2">
          <h3 className="text-lg font-semibold text-gray-800">{sensor.name}</h3>
          <AlertTriangle
            className={`h-5 w-5 ${sensor.status !== "normal" ? "visible" : "invisible"} ${getStatusColor(sensor.status)}`}
          />
        </div>
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-1">
            <Battery className={`h-5 w-5 ${getBatteryColor(sensor.battery)}`} />
            <span className="text-sm text-gray-600">
              {Math.round(sensor.battery)}%
            </span>
          </div>
          <div className="flex items-center space-x-1">
            <Signal className={`h-5 w-5 ${getSignalColor(sensor.signal)}`} />
            <span className="text-sm text-gray-600">
              {Math.round(sensor.signal)}%
            </span>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between mt-4">
        <div className="space-y-1">
          <p className="text-3xl font-bold text-gray-900">
            {sensor.value.toFixed(1)}
            <span className="text-lg text-gray-500 ml-1">{sensor.unit}</span>
          </p>
          <p className="text-sm text-gray-500">
            Rango: {sensor.minValue} - {sensor.maxValue} {sensor.unit}
          </p>
        </div>
        <div className="text-right">
          <p className={`text-sm font-medium ${getStatusColor(sensor.status)}`}>
            {sensor.status.toUpperCase()}
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Última actualización:{" "}
            {new Date(sensor.lastUpdate).toLocaleString("es-ES", {
              day: "2-digit",
              month: "short",
              year: "numeric",
              hour: "2-digit",
              minute: "2-digit",
            })}
          </p>
        </div>
      </div>

      <div className="mt-4 h-2 bg-gray-200 rounded-full overflow-hidden">
        <div
          className={`h-full ${getStatusColor(
            sensor.status
          )} transition-all duration-300`}
          style={{
            width: calculateProgressWidth(
              sensor.value,
              sensor.minValue,
              sensor.maxValue
            ),
          }}
        />
      </div>

      <div className="mt-4 text-sm text-gray-600">
        <p>Actualización automática cada 5 minutos</p>
      </div>

      <div className="mt-4" style={{ width: "100%", height: 200 }}>
        <ResponsiveContainer width="100%" height="100%">
        <LineChart data={[...sensor.historicalData].reverse()}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
            <XAxis
              dataKey="time"
              tickFormatter={formatChartDate}
              stroke="#6B7280"
              tick={{ fontSize: 12 }}
              angle={-45}
              textAnchor="end"
            />
            <YAxis
              stroke="#6B7280"
              tick={{ fontSize: 12 }}
              tickFormatter={(value) => `${value}${sensor.unit}`}
            />
            <Tooltip content={<CustomTooltip />} />
            <Line
              type="monotone"
              dataKey="value"
              stroke={getStatusColor(sensor.status)}
              strokeWidth={2}
              dot={{ r: 3 }}
              activeDot={{ r: 5 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );

  return (
    <div className="w-full bg-white rounded-lg shadow-lg">
      <div className="p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-xl font-bold text-gray-800">Sensores Activos</h2>
            <p className="text-sm text-gray-500 mt-1">
              Monitoreo en tiempo real
            </p>
            {lastUpdated && (
              <p className="text-sm text-gray-500 mt-1">
                Última actualización de datos en: {lastUpdated}
              </p>
            )}
            <p className="text-sm text-gray-500 mt-1">
              Actualización automática cada 5 minutos
            </p>
          </div>
          <div className="flex items-center space-x-4">
            <ThermometerSun className="h-8 w-8 text-blue-500" />
            {isRefetching && (
              <RefreshCw className="h-6 w-6 text-blue-500 animate-spin" />
            )}
          </div>
        </div>

        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg flex items-center gap-3">
            <AlertTriangle className="h-5 w-5 text-red-500" />
            <p className="text-red-700">{error.message}</p>
          </div>
        )}

        {isLoading && !sensors.length ? (
          <div className="flex justify-center items-center py-32">
            <div className="flex flex-col items-center space-y-4">
            <RefreshCw className="h-12 w-12 text-blue-500 animate-spin" />
              <p className="text-gray-500 font-medium">Cargando sensores...</p>
            </div>
          </div>
        ) : (
          <div className="grid gap-6 grid-cols-1 md:grid-cols-2 lg:grid-cols-3">
            {sensors.length > 0 ? (
              sensors.map(renderSensorCard)
            ) : (
              <div className="col-span-full text-center py-4">
                <p className="text-gray-500">
                  No hay datos de sensores disponibles
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default SensorPanel;