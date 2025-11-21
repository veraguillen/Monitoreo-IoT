import { useState, useEffect } from "react";
import axios from "axios";

interface AuditLog {
  id: number;
  user_id: string;
  event_type: string;
  details: Record<string, any>;
  timestamp: string;
}

const eventTypes = [
  "AUDIT_LOGS",
  "LOGIN",
  "REPORT_GENERATION",
  "FIND_HISTORICAL_READINGS",
  "ALARM_CREATION",
  "REGISTER",
  "FAILED_LOGIN",
  "FAILED_REGISTER",
];

const formatDate = (timestamp: string) => {
  const date = new Date(timestamp);
  return date.toLocaleDateString("es-MX");
};

const formatTime = (timestamp: string) => {
  const date = new Date(timestamp);
  return date.toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit" }); // ✅ Formato HH:mm
};

const AuditTrails = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({
    start_date: "",
    end_date: "",
    event_type: "",
    keyword: "",
  });

  const role = localStorage.getItem("user_role");

  useEffect(() => {
    if (role !== "administrador") return;
    fetchAuditLogs();
  }, []);

  const fetchAuditLogs = async () => {
    setLoading(true);
    setError("");

    const token = localStorage.getItem("access_token");
    if (!token) {
      setError("No se encontró token");
      return;
    }

    try {
      const response = await axios.get(`${import.meta.env["VITE_API_BASE_URL"]}/audit/audit-logs/`, {
        params: {
          start_date: filters.start_date || undefined,
          end_date: filters.end_date || undefined,
          event_type: filters.event_type || undefined,
        },
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (!response.data) {
        setError("No cuenta con los permisos necesarios");
        return;
      }

      setLogs(response.data);
    } catch (err: any) {
      if (err.response?.status === 401) {
        setError("Su sesión ha expirado. Por favor, inicie sesión nuevamente.");
        localStorage.removeItem("access_token");
        window.location.href = "/login";
      } else {
        setError(`Error al obtener los logs: ${err.message}`);
      }
    } finally {
      setLoading(false);
    }
  };

  return role === "administrador" ? (
    <div style={{ maxWidth: "900px", margin: "auto", padding: "20px", fontFamily: "Arial, sans-serif" }}>
      <h2>Registros de Auditoría</h2>

      <div style={{ display: "flex", gap: "10px", marginBottom: "20px" }}>
        <input
          type="date"
          value={filters.start_date}
          onChange={(e) => setFilters({ ...filters, start_date: e.target.value })}
          placeholder="Fecha inicio"
          style={{ padding: "8px", border: "1px solid #ccc", borderRadius: "4px", flex: "1" }}
        />
        <input
          type="date"
          value={filters.end_date}
          onChange={(e) => setFilters({ ...filters, end_date: e.target.value })}
          placeholder="Fecha fin"
          style={{ padding: "8px", border: "1px solid #ccc", borderRadius: "4px", flex: "1" }}
        />
        <select
          value={filters.event_type}
          onChange={(e) => setFilters({ ...filters, event_type: e.target.value })}
          style={{ padding: "8px", border: "1px solid #ccc", borderRadius: "4px", flex: "1" }}
        >
          <option value="">Seleccionar tipo de evento</option>
          {eventTypes.map((event) => (
            <option key={event} value={event}>
              {event}
            </option>
          ))}
        </select>
        <input
          type="text"
          value={filters.keyword}
          onChange={(e) => setFilters({ ...filters, keyword: e.target.value })}
          placeholder="Buscar palabra clave"
          style={{ padding: "8px", border: "1px solid #ccc", borderRadius: "4px", flex: "1" }}
        />
        <button
          onClick={fetchAuditLogs}
          style={{
            padding: "8px 12px",
            backgroundColor: "#007bff",
            color: "white",
            border: "none",
            borderRadius: "4px",
            cursor: "pointer",
          }}
        >
          Buscar
        </button>
      </div>

      {loading && <p style={{ color: "#007bff" }}>Cargando...</p>}
      {error && <p style={{ color: "red" }}>{error}</p>}
      {!loading && !error && logs.length === 0 && <p>No se encontraron registros.</p>}

      <table style={{ width: "100%", borderCollapse: "collapse", marginTop: "20px", textAlign: "left" }}>
        <thead>
          <tr style={{ backgroundColor: "#f4f4f4" }}>
            <th style={{ border: "1px solid #ddd", padding: "8px" }}>Evento</th>
            <th style={{ border: "1px solid #ddd", padding: "8px" }}>Fecha</th>
            <th style={{ border: "1px solid #ddd", padding: "8px" }}>Hora</th> {/* ✅ Nueva columna */}
            <th style={{ border: "1px solid #ddd", padding: "8px" }}>Detalles</th>
          </tr>
        </thead>
        <tbody>
          {logs.map((log, index) => (
            <tr key={index}>
              <td style={{ border: "1px solid #ddd", padding: "8px" }}>{log.event_type}</td>
              <td style={{ border: "1px solid #ddd", padding: "8px" }}>{formatDate(log.timestamp)}</td> {/* ✅ Fecha */}
              <td style={{ border: "1px solid #ddd", padding: "8px" }}>{formatTime(log.timestamp)}</td> {/* ✅ Hora */}
              <td style={{ border: "1px solid #ddd", padding: "8px" }}>
                {Object.entries(log.details).map(([key, value]) => (
                  <div key={key}>
                    <strong>{key}:</strong> {value}
                  </div>
                ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <div style={{
      maxWidth: "500px",
      margin: "auto",
      padding: "20px",
      fontFamily: "Arial, sans-serif",
      textAlign: "center",
      backgroundColor: "#ffe6e6",  
      border: "1px solid #ff4d4d",
      borderRadius: "8px",         
      boxShadow: "0px 4px 8px rgba(0, 0, 0, 0.1)", 
    }}>
      <h2 style={{ color: "#ff4d4d", marginBottom: "10px" }}>Acceso Denegado</h2>
      <p style={{ color: "#333", fontSize: "16px" }}>
        No tienes permisos para ver los registros de auditoría.
      </p>
    </div>
  );
};

export default AuditTrails;