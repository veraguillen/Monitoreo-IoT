import React, { useState, useEffect } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { RefreshCw, ThermometerSun } from 'lucide-react';

type StatusType = "normal" | "warning" | "critical";

interface DataPoint {
  time: string;
  temp: number;
  minTemp: number;
  maxTemp: number;
  status: StatusType;
  name: string;
}

interface HistoricalDataPoint {
  time: string;
  [key: string]: number | string | Date; // Dynamic keys for multiple sensors
  date: Date;
}

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{
    value: number;
    dataKey: string;
    name: string;
    payload: HistoricalDataPoint;
  }>;
  label?: string;
}

const TemperatureChart: React.FC = () => {
  const [sensorsData, setSensorsData] = useState<DataPoint[]>([]);
  const [historicalData, setHistoricalData] = useState<HistoricalDataPoint[]>(
    []
  );
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefetching, setIsRefetching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchTemperatureData = async () => {
    // Si ya hay datos cargados, marcar como refetching en lugar de loading
    if (sensorsData.length > 0) {
      setIsRefetching(true);
    } else {
      setIsLoading(true);
    }
    
    setError(null);
    try {
      const response = await fetch(
        import.meta.env["VITE_API_BASE_URL"] + "/dashboards/temperature"
      );
      
      if (!response.ok) {
        throw new Error(`Error de servidor: ${response.status}`);
      }
      
      const data = await response.json();

      if (data && data.dashboards && data.dashboards.length > 0) {
        const parameters = data.dashboards[0].parameters;
        const now = new Date();

        const newSensorsData = parameters.map((sensor: any) => ({
          time: sensor.lastUpdate,
          temp: sensor.value,
          minTemp: sensor.minValue,
          maxTemp: sensor.maxValue,
          status: sensor.status as StatusType,
          name: sensor.name.split(" - ")[0],
        }));

        const historicalMap: { [key: string]: HistoricalDataPoint } = {};
        parameters.forEach((sensor: any) => {
          sensor.historicalData.forEach(
            (entry: { time: string; value: number }) => {
              const time = new Date(entry.time).toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit",
              });
              if (!historicalMap[time]) {
                historicalMap[time] = { time, date: new Date(entry.time) };
              }
              historicalMap[time][sensor.name.split(" - ")[0]] = entry.value;
            }
          );
        });

        // Ordena  por fecha de forma ascendente
        const newHistoricalData = Object.values(historicalMap).sort((a, b) => {
          return (a.date as Date).getTime() - (b.date as Date).getTime();
        });

        setSensorsData(newSensorsData);
        setHistoricalData(newHistoricalData);
        setLastUpdated(now.toLocaleString());
      } else {
        setError("No hay datos disponibles");
      }
    } catch (error) {
      console.error("Error fetching temperature data:", error);
      setError(error instanceof Error ? error.message : "Error desconocido");
    } finally {
      setIsLoading(false);
      setIsRefetching(false);
    }
  };

  useEffect(() => {
    fetchTemperatureData();
    
    // Configurar actualización automática cada 5 minutos
    const intervalId = setInterval(() => {
      fetchTemperatureData();
    }, 5 * 60 * 1000);
    
    // Limpiar intervalo al desmontar el componente
    return () => clearInterval(intervalId);
  }, []);

  const getStatusColor = (temp: number, maxTemp: number): string => {
    if (temp >= maxTemp) return "#EF4444"; // Red for critical (progress bar)
    if (temp >= maxTemp - 2) return "#D97706"; // Amber for warning (aligns with CAMARA_3)
    return "#4F46E5"; // Indigo as default (aligns with CAMARA_1)
  };

  const getCardStyles = (
    name: string
  ): { bg: string; textLight: string; textDark: string } => {
    switch (name) {
      case "CAMARA_1":
        return {
          bg: "bg-indigo-50",
          textLight: "text-indigo-600",
          textDark: "text-indigo-700",
        }; // #4F46E5
      case "CAMARA_2":
        return {
          bg: "bg-cyan-50",
          textLight: "text-cyan-600",
          textDark: "text-cyan-700",
        }; // #06B6D4
      case "CAMARA_3":
        return {
          bg: "bg-amber-50",
          textLight: "text-amber-600",
          textDark: "text-amber-700",
        }; // #D97706
      default:
        return {
          bg: "bg-gray-50",
          textLight: "text-gray-600",
          textDark: "text-gray-700",
        };
    }
  };

  const formatTemperature = (value: any): string => {
    if (value === null || value === undefined || isNaN(Number(value))) {
      return "N/A"; 
    }
    return `${Number(value).toFixed(1)}°C`;
  };

  const CustomTooltip: React.FC<CustomTooltipProps> = ({
    active,
    payload,
    label,
  }) => {
    if (!active || !payload || payload.length === 0) {
      return null;
    }

    return (
      <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
        <p className="text-gray-600 font-medium">{`Hora: ${label || ""}`}</p>
        {payload.map((entry, index) => (
          <p key={index} className="text-indigo-600 font-bold">
            {`${entry.name}: ${formatTemperature(entry.value)}`}
          </p>
        ))}
      </div>
    );
  };

  const getStatusBadgeClass = (status: StatusType): string => {
    const baseClasses =
      "inline-block px-3 py-1 rounded-full text-sm font-medium border ";
    switch (status) {
      case "critical":
        return baseClasses + "bg-red-100 text-red-800 border-red-200";
      case "warning":
        return baseClasses + "bg-amber-100 text-amber-800 border-amber-200";
      default:
        return baseClasses + "bg-green-100 text-green-800 border-green-200";
    }
  };

  // Valores fijos para las tarjetas y líneas del gráfico
  const FIXED_MIN_TEMP = -25;
  const FIXED_MAX_TEMP = -5;

  return (
    <div className="w-full bg-white rounded-lg shadow-lg">
      <div className="p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-xl font-bold text-gray-800">
              Tendencia de Temperatura
            </h2>
            <p className="text-sm text-gray-500 mt-1">Monitoreo en tiempo real</p>
            {lastUpdated && (
              <p className="text-sm text-gray-500 mt-1">
                Última actualización: {lastUpdated}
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
            <ThermometerSun className="h-5 w-5 text-red-500" />
            <p className="text-red-700">{error}</p>
          </div>
        )}

        {isLoading && !sensorsData.length ? (
          <div className="flex justify-center items-center py-32">
            <div className="flex flex-col items-center space-y-4">
            <RefreshCw className="h-12 w-12 text-blue-500 animate-spin" />
              <p className="text-gray-500 font-medium">Cargando datos de temperatura...</p>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {sensorsData.length > 0 && (
              <div className="grid grid-cols-1 md:grid-cols-1 lg:grid-cols-5 gap-5">
                {sensorsData.map((sensor, index) => {
                  const { bg, textLight, textDark } = getCardStyles(sensor.name);
                  return (
                    <div key={index} className={`p-4 rounded-lg ${bg}`}>
                      <p className={`text-sm font-medium ${textLight}`}>
                        {sensor.name}
                      </p>
                      <p className={`text-2xl font-bold ${textDark}`}>
                        {formatTemperature(sensor.temp)}
                      </p>
                      <span className={getStatusBadgeClass(sensor.status)}>
                        {sensor.status.toUpperCase()}
                      </span>
                    </div>
                  );
                })}
                <div className="bg-green-50 p-4 rounded-lg">
                  <p className="text-sm text-green-600 font-medium">
                    Mínima Permitida
                  </p>
                  <p className="text-2xl font-bold text-green-700">
                    {formatTemperature(FIXED_MIN_TEMP)}
                  </p>
                </div>
                <div className="bg-red-50 p-4 rounded-lg">
                  <p className="text-sm text-red-600 font-medium">
                    Máxima Permitida
                  </p>
                  <p className="text-2xl font-bold text-red-700">
                    {formatTemperature(FIXED_MAX_TEMP)}
                  </p>
                </div>
              </div>
            )}

            {historicalData.length > 0 && (
              <div className="bg-white p-4 rounded-lg border border-gray-200">
                <div className="h-96 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={historicalData}
                      margin={{ top: 10, right: 30, left: 10, bottom: 10 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                      <XAxis
                        dataKey="time"
                        stroke="#6B7280"
                        tick={{ fill: "#6B7280", fontSize: 12 }}
                      />
                      <YAxis
                        stroke="#6B7280"
                        tick={{ fill: "#6B7280", fontSize: 12 }}
                        domain={[FIXED_MIN_TEMP, FIXED_MAX_TEMP]} // -20 a 5
                        tickFormatter={formatTemperature}
                        ticks={[-30, -25, -20, -15, -10, -5, 0, 5, 10]}
                        interval={0}
                      />
                      <Tooltip content={<CustomTooltip />} />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="CAMARA_1"
                        name="CAMARA_1"
                        stroke="#4F46E5" // Indigo
                        strokeWidth={2}
                        dot={{ r: 3, fill: "#4F46E5" }}
                        activeDot={{ r: 5 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="CAMARA_2"
                        name="CAMARA_2"
                        stroke="#06B6D4" // Cyan
                        strokeWidth={2}
                        dot={{ r: 3, fill: "#06B6D4" }}
                        activeDot={{ r: 5 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="CAMARA_3"
                        name="CAMARA_3"
                        stroke="#D97706" // Amber
                        strokeWidth={2}
                        dot={{ r: 3, fill: "#D97706" }}
                        activeDot={{ r: 5 }}
                      />
                      <Line
                        type="monotone"
                        dataKey={() => FIXED_MAX_TEMP} // -5°C
                        name="Límite Máximo"
                        stroke="#EF4444" // Rojo
                        strokeWidth={3}
                        strokeDasharray="5 5"
                        dot={false}
                        activeDot={false}
                      />
                      <Line
                        type="monotone"
                        dataKey={() => FIXED_MIN_TEMP} // -25°C
                        name="Límite Mínimo"
                        stroke="#10B981" // Verde
                        strokeWidth={3}
                        strokeDasharray="5 5"
                        dot={false}
                        activeDot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {sensorsData.length > 0 && (
              <div className="mt-4">
                <div className="flex justify-between text-sm text-gray-600 mb-1">
                  <span>{formatTemperature(FIXED_MIN_TEMP)}</span>
                  <span>{formatTemperature(FIXED_MAX_TEMP)}</span>
                </div>
                <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                  <div
                    className="h-full transition-all duration-300"
                    style={{
                      width: `${
                        sensorsData[0]?.temp !== undefined
                          ? ((sensorsData[0].temp - FIXED_MIN_TEMP) /
                              (FIXED_MAX_TEMP - FIXED_MIN_TEMP)) *
                            100
                          : 0
                      }%`,
                      backgroundColor:
                        sensorsData[0]?.temp !== undefined
                          ? getStatusColor(sensorsData[0].temp, FIXED_MAX_TEMP)
                          : "#E5E7EB",
                    }}
                  />
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default TemperatureChart;