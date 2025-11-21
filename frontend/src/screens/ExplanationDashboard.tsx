import React, { useState } from "react";
import axios from "axios";

const API_URL_SINGLE = "http://localhost:8000/api/v1/explanation/single";
const API_URL_BATCH = "http://localhost:8000/api/v1/explanation/batch/dashboard-overview";

const dataSourceKeys = [
  "dashboard_temperature_details",
  "sensors_list",
  "readings_list",
  "alarms_config_list",
  "alarm_events_list",
  "dashboard_live_data",
  "dashboard_historical_data",
  "dashboard_stats",
  "dashboard_summary",
];

export default function ExplanationDashboard() {
  const [selectedKey, setSelectedKey] = useState("dashboard_temperature_details");
  const [explanation, setExplanation] = useState("");
  const [loadingSingle, setLoadingSingle] = useState(false);
  const [loadingBatch, setLoadingBatch] = useState(false);
  const [error, setError] = useState(null);
  const [batchData, setBatchData] = useState<Record<string, any> | null>(null);

  interface ExplanationResponse {
    explanation: string;
  }

  const fetchExplanation = async () => {
    setLoadingSingle(true);
    setError(null);
    setExplanation("");
    setBatchData(null);

    try {
      const response = await axios.get<ExplanationResponse>(`${API_URL_SINGLE}/${selectedKey}`, {
        headers: {
          Authorization: `Bearer TU_TOKEN_AQUI`,
        },
      });
      setExplanation(response.data.explanation);
    } catch (err) {
      setError((err as any)?.response?.data?.detail || "Error desconocido al obtener la explicación.");
    } finally {
      setLoadingSingle(false);
    }
  };

  const fetchBatch = async () => {
    setLoadingBatch(true);
    setError(null);
    setExplanation("");
    setBatchData(null);

    try {
      const response = await axios.get<Record<string, any>>(API_URL_BATCH, {
        headers: {
          Authorization: `Bearer TU_TOKEN_AQUI`,
        },
      });
      setBatchData(response.data);
    } catch (err) {
      setError((err as any)?.response?.data?.detail || "Error al obtener datos en batch.");
    } finally {
      setLoadingBatch(false);
    }
  };

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold">Monitor IA de Sensores</h1>

      <div className="space-y-2">
        <h2 className="text-lg font-bold">Explicación por Fuente de Datos</h2>
        <div className="flex items-center space-x-4">
          <select
            className="border rounded p-2 w-80"
            value={selectedKey}
            onChange={(e) => setSelectedKey(e.target.value)}
          >
            {dataSourceKeys.map((key) => (
              <option key={key} value={key}>
                {key}
              </option>
            ))}
          </select>
          <button
            className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 disabled:opacity-50"
            onClick={fetchExplanation}
            disabled={loadingSingle}
          >
            {loadingSingle ? "Cargando..." : "Ver explicación"}
          </button>
        </div>
      </div>

      {error && <p className="text-red-500">{error}</p>}

      {explanation && (
        <div className="bg-white shadow rounded p-4">
          <h2 className="text-lg font-medium mb-2">Explicación:</h2>
          <p className="whitespace-pre-wrap">{explanation}</p>
        </div>
      )}

      <div className="pt-6 space-y-4">
        <h2 className="text-lg font-bold">Resumen General del Sistema</h2>
        <button
          className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700 disabled:opacity-50"
          onClick={fetchBatch}
          disabled={loadingBatch}
        >
          {loadingBatch ? "Cargando..." : "Obtener resumen general"}
        </button>

        {batchData && (
          <div className="space-y-4">
            {Object.entries(batchData).map(([key, value]) => (
              <div key={key} className="bg-white shadow rounded p-4">
                <h3 className="text-md font-semibold mb-1 capitalize">{key.replace(/_/g, " ")}</h3>
                <p className="text-sm whitespace-pre-wrap">{value.explanation}</p>
                {value.status === "error" && (
                  <p className="text-red-500 text-xs mt-1">Error: {value.error_detail}</p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
