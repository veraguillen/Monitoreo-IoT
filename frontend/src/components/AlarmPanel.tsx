"use client"

import { type FC, useState, useEffect, useRef } from "react"
import { AlertTriangle, Bell, AlertCircle, Thermometer, RefreshCw } from "lucide-react"
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from "recharts"

interface HistoricalPoint {
  time: string
  value: number
}

interface Parameter {
  sensor_id: string
  name: string
  value: number
  status: string
  battery: number
  signal: number
  lastUpdate: string
  minValue: number
  maxValue: number
  unit: string
  historicalData: HistoricalPoint[]
}

interface DashboardResponse {
  dashboards: {
    id: string
    name: string
    parameters: Parameter[]
  }[]
}

interface AlarmApi {
  id: string
  sensor_id: string
  severity: string
  status: string
  value: string
}

// Modificar la interfaz SensorDataPoint para incluir una propiedad date
interface SensorDataPoint {
  time: string
  date: Date // Añadir esta propiedad para almacenar el objeto Date completo
  [sensor: string]: number | string | Date
}

interface Alarma {
  id: string
  tipo: "temperatura" | "variacion"
  mensaje: string
  tiempo: string
  severidad: "alta" | "media"
}

const AlarmPanel: FC = () => {
  const [sensorData, setSensorData] = useState<SensorDataPoint[]>([])
  const [alarmas, setAlarmas] = useState<Alarma[]>([])
  const [isLoading, setIsLoading] = useState<boolean>(true)
  const [lastUpdated, setLastUpdated] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  
  const sensorIdToName = useRef<Record<string, string>>({})
  const sensorIdToColor = useRef<Record<string, string>>({})
  const refreshIntervalRef = useRef<NodeJS.Timeout | null>(null)

  const colorPalette = ["#2563EB", "#EF4444", "#10B981", "#F59E0B", "#8B5CF6", "#EC4899", "#14B8A6"]

  const fetchData = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const [alarmRes, tempRes] = await Promise.all([
        fetch(import.meta.env["VITE_API_BASE_URL"] + "/alarms" || "http://localhost:8000/api/v1/alarms"),
        fetch(
          import.meta.env["VITE_API_BASE_URL"] + "/dashboards/temperature" ||
            "http://localhost:8000/api/v1/dashboards/temperature",
        ),
      ])

      if (!alarmRes.ok || !tempRes.ok) {
        throw new Error(`Error del servidor: ${!alarmRes.ok ? alarmRes.status : tempRes.status}`)
      }

      const alarmsJson: AlarmApi[] = await alarmRes.json()
      const tempJson: DashboardResponse = await tempRes.json()

      const sensors = tempJson.dashboards[0]?.parameters ?? []

      sensors.forEach((s, index) => {
        sensorIdToName.current[s.sensor_id] = s.name
        sensorIdToColor.current[s.sensor_id] = colorPalette[index % colorPalette.length] || "#000000"
      })

      const newAlarmas: Alarma[] = alarmsJson.map((a) => ({
        id: a.id,
        tipo: "temperatura",
        mensaje: `Alarma - Sensor ${sensorIdToName.current[a.sensor_id] || a.sensor_id}`,
        tiempo: "Hace instantes",
        severidad: a.severity.toLowerCase() === "alta" ? "alta" : "media",
      }))

      setAlarmas(newAlarmas)

      const historical: { [key: string]: HistoricalPoint[] } = {}
      sensors.forEach((s) => {
        historical[s.sensor_id] = s.historicalData
      })

      const mergedData: { [time: string]: SensorDataPoint } = {}
      for (const sensorId in historical) {
        const sensorSeries = historical[sensorId]
        sensorSeries?.forEach((point) => {
          const dateObj = new Date(point.time)
          const t = dateObj.toLocaleTimeString("es-ES", {
            hour: "2-digit",
            minute: "2-digit",
          })
          if (!mergedData[t]) mergedData[t] = { time: t, date: dateObj }
          mergedData[t][sensorId] = point.value
        })
      }

      // Ordenar exactamente como en el TemperatureChart
      const mergedList = Object.values(mergedData).sort((a, b) => {
        return (a.date as Date).getTime() - (b.date as Date).getTime()
      })

      setSensorData(mergedList)
      setLastUpdated(new Date().toLocaleString())
    } catch (err) {
      console.error("Error al obtener datos:", err)
      setError(err instanceof Error ? err.message : "Error desconocido")
    } finally {
      setIsLoading(false)
    }
  }

  // Actualizar cada 5 minutos
  useEffect(() => {
    // Limpiar cualquier intervalo existente
    if (refreshIntervalRef.current) {
      clearInterval(refreshIntervalRef.current)
      refreshIntervalRef.current = null
    }

    // Configurar la actualización automática cada 5 minutos
    refreshIntervalRef.current = setInterval(fetchData, 5 * 60 * 1000) // 5 minutos

    // Limpieza al desmontar
    return () => {
      if (refreshIntervalRef.current) clearInterval(refreshIntervalRef.current)
    }
  }, [])

  // Cargar datos iniciales
  useEffect(() => {
    fetchData()
  }, [])

  const getSeverityStyles = (severidad: Alarma["severidad"]) => ({
    container: severidad === "alta" ? "bg-red-50 border-red-200" : "bg-yellow-50 border-yellow-200",
    text: severidad === "alta" ? "text-red-900" : "text-yellow-900",
    icon: severidad === "alta" ? "text-red-600" : "text-yellow-600",
    badge: severidad === "alta" ? "bg-red-200 text-red-800" : "bg-yellow-200 text-yellow-800",
  })

  return (
    <div className="w-full bg-white rounded-lg shadow-lg">
      <div className="p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-xl font-bold text-gray-800">Alarmas Recientes</h2>
            <p className="text-sm text-gray-500 mt-1">Monitoreo en tiempo real</p>
            {lastUpdated && (
              <div className="text-sm text-gray-500 mt-1">
                <span>Última actualización: {lastUpdated}</span>
              </div>
            )}
          </div>
          <div className="flex items-center space-x-4">
            <Bell className="h-8 w-8 text-blue-500" />
            <button
              onClick={fetchData}
              disabled={isLoading}
              className="flex items-center px-4 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors disabled:bg-blue-300"
            >
              {isLoading ? (
                <>
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  Actualizando...
                </>
              ) : (
                <>
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Actualizar
                </>
              )}
            </button>
          </div>
        </div>

        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg flex items-center gap-3">
            <AlertTriangle className="h-5 w-5 text-red-500" />
            <p className="text-red-700">{error}</p>
          </div>
        )}

        {isLoading && !alarmas.length ? (
          <div className="flex justify-center items-center py-32">
            <div className="flex flex-col items-center space-y-4">
              <RefreshCw className="h-12 w-12 text-blue-500 animate-spin" />
              <p className="text-gray-500 font-medium">Cargando alarmas...</p>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            <div className="space-y-4">
              {alarmas.length > 0 ? (
                alarmas.map((alarma) => {
                  const styles = getSeverityStyles(alarma.severidad)
                  return (
                    <div
                      key={alarma.id}
                      className={`flex items-start space-x-4 p-4 rounded-lg border transition-all duration-200 hover:shadow-md ${styles.container}`}
                    >
                      {alarma.severidad === "alta" ? (
                        <AlertCircle className={`h-5 w-5 mt-1 ${styles.icon}`} />
                      ) : (
                        <AlertTriangle className={`h-5 w-5 mt-1 ${styles.icon}`} />
                      )}
                      <div className="flex-1">
                        <div className="flex items-center justify-between">
                          <p className={`text-sm font-semibold ${styles.text}`}>{alarma.mensaje}</p>
                          <span className={`text-xs px-2 py-1 rounded-full ${styles.badge}`}>
                            {alarma.severidad.toUpperCase()}
                          </span>
                        </div>
                        <p className={`text-xs mt-1 ${styles.icon}`}>{alarma.tiempo}</p>
                      </div>
                    </div>
                  )
                })
              ) : (
                <div className="text-center py-4">
                  <p className="text-gray-500">No hay alarmas activas</p>
                </div>
              )}
            </div>

            <div className="bg-white p-4 rounded-lg border border-gray-200">
              <div className="flex items-center space-x-2 mb-4">
                <Thermometer className="h-5 w-5 text-blue-500" />
                <h3 className="text-lg font-semibold text-gray-900">Temperatura de Sensores</h3>
              </div>
              <div className="h-96 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={sensorData} margin={{ top: 10, right: 30, left: 10, bottom: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis dataKey="time" stroke="#6B7280" tick={{ fill: "#6B7280", fontSize: 12 }} />
                    <YAxis stroke="#6B7280" tick={{ fill: "#6B7280", fontSize: 12 }} />
                    <Tooltip />
                    <Legend />
                    {sensorData.length > 0 &&
                      Object.keys(sensorData[0] as SensorDataPoint)
                        .filter((key) => key !== "time" && key !== "date")
                        .map((sensorId, index) => {
                          const name = sensorIdToName.current[sensorId] || sensorId
                          const color = sensorIdToColor.current[sensorId] || colorPalette[index % colorPalette.length]
                          return (
                            <Line
                              key={sensorId}
                              type="monotone"
                              dataKey={sensorId}
                              stroke={color}
                              strokeWidth={2}
                              dot={{ r: 3, fill: color }}
                              activeDot={{ r: 5 }}
                              name={name}
                            />
                          )
                        })}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-4 border-t border-gray-200">
  <div className="bg-blue-50 p-4 rounded-lg flex items-center justify-between">
    <div>
      <p className="text-sm text-blue-600 font-medium">Alertas Totales</p>
      <p className="text-2xl font-bold text-blue-700">{alarmas.length}</p>
    </div>
    {isLoading && <RefreshCw className="h-4 w-4 text-blue-500 animate-spin" />}
  </div>
  <div className="bg-red-50 p-4 rounded-lg flex items-center justify-between">
    <div>
      <p className="text-sm text-red-600 font-medium">Alertas Críticas</p>
      <p className="text-2xl font-bold text-red-700">{alarmas.filter((a) => a.severidad === "alta").length}</p>
    </div>
    {isLoading && <RefreshCw className="h-4 w-4 text-red-500 animate-spin" />}
  </div>
  <div className="bg-gray-50 p-4 rounded-lg flex items-center justify-between">
    <div>
      <p className="text-sm text-gray-600 font-medium">Sensores Activos</p>
      <p className="text-2xl font-bold text-gray-900">{Object.keys(sensorIdToName.current).length}</p>
    </div>
    {isLoading && <RefreshCw className="h-4 w-4 text-gray-500 animate-spin" />}
  </div>
</div>
    </div>
  )
}

export default AlarmPanel