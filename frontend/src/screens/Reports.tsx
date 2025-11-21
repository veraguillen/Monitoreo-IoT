import React, { useState } from "react";
import axios from "axios";
import { useForm } from "react-hook-form";

// Tipos de Datos
interface ReportFormData {
<<<<<<< HEAD
  type: 'DAILY' | 'WEEKLY' | 'MONTHLY'; // Elimina 'CUSTOM'
=======
  type: "DAILY" | "WEEKLY" | "MONTHLY"; // Elimina 'CUSTOM'
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
  start_date: string;
  end_date: string;
  include_alarms: boolean;
  include_audit_trail: boolean;
  sensors: string[];
}

const KNOWN_SENSORS = [
<<<<<<< HEAD
  "112599.0.198405", "112599.0.197737", "112599.0.198406", "112599.0.198398",
  "112599.0.200746", "112599.0.199101", "112598.0.198384", "112598.0.198381",
  "113104.0.198385", "113105.0.198386"
=======
  "112599.0.198405",
  "112599.0.197737",
  "112599.0.198406",
  "112599.0.198398",
  "112599.0.200746",
  "112599.0.199101",
  "112598.0.198384",
  "112598.0.198381",
  "113104.0.198385",
  "113105.0.198386",
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
];

const Reports: React.FC = () => {
  const { register, handleSubmit } = useForm<ReportFormData>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const onSubmit = async (data: ReportFormData) => {
    setLoading(true);
<<<<<<< HEAD
    setError('');

=======
    setError("");
    const token = localStorage.getItem("access_token");
    // if (!token) {
    //   setError("No se encontro token");
    //   return;
    // }
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
    try {
      // Convertimos las fechas a formato ISO
      const startDate = new Date(data.start_date).toISOString();
      const endDate = new Date(data.end_date).toISOString();

      const payload = {
        type: data.type,
        start_date: startDate,
        end_date: endDate,
        sensors: KNOWN_SENSORS,
        include_alarms: data.include_alarms,
        include_audit_trail: data.include_audit_trail,
      };

      const response = await axios.post(
        import.meta.env["VITE_API_BASE_URL"] + "/reports/generate",
        payload,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
          responseType: "blob",
        }
      );
      console.log("Response: qwea", response);

      const url = window.URL.createObjectURL(
<<<<<<< HEAD
        new Blob([response.data as BlobPart], { type: 'application/pdf' })
=======
        new Blob([response.data as BlobPart], { type: "application/pdf" })
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
      );
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", "report.pdf");
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (err: any) {
      setError(`Failed to generate report. Please try again. ${err.message}`);
<<<<<<< HEAD
      console.error("Error Response:", err.response?.data);
=======
      console.error("Error Response:", err.response?.data, token);
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 bg-white rounded-lg shadow">
      <h2 className="text-xl font-bold mb-4">Generación de Reportes</h2>
      {error && <p className="text-red-500 mb-4">{error}</p>}
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label className="block text-gray-700">Tipo de Reporte</label>
          <select
            {...register("type")}
            className="w-full border border-gray-300 rounded p-2"
          >
            <option value="DAILY">Diario</option>
            <option value="WEEKLY">Semanal</option>
            <option value="MONTHLY">Mensual</option>
            {/* <option value="CUSTOM">Personalizado</option> Elimina la opcion custom */}
          </select>
        </div>
        <div>
          <label className="block text-gray-700">Fecha de Inicio</label>
          <input
            type="date"
            {...register("start_date")}
            className="w-full border border-gray-300 rounded p-2"
          />
        </div>
        <div>
          <label className="block text-gray-700">Fecha de Fin</label>
          <input
            type="date"
<<<<<<< HEAD
            {...register('end_date')}
=======
            {...register("end_date")}
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
            className="w-full border border-gray-300 rounded p-2"
          />
        </div>

        <div className="flex items-center space-x-2">
          <input
            type="checkbox"
            {...register("include_alarms")}
            className="h-4 w-4"
          />
          <label className="text-gray-700">Incluir alarmas</label>
        </div>
        <div className="flex items-center space-x-2">
          <input
            type="checkbox"
            {...register("include_audit_trail")}
            className="h-4 w-4"
          />
          <label className="text-gray-700">Incluir auditoría</label>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="w-full bg-blue-600 text-white p-2 rounded hover:bg-blue-700 transition-colors"
        >
          {loading ? "Generando..." : "Generar Reporte"}
        </button>
      </form>
    </div>
  );
};

export default Reports;
// import React from 'react';

// const Reports: React.FC = () => {
//   return (
//     <div className="p-6 bg-white rounded-lg shadow">
//       <h2 className="text-xl font-bold mb-4">Reports</h2>
//       <p>Display reports.</p>
//     </div>
//   );
// };

// export default Reports;

// import React from 'react';

// const Reports: React.FC = () => {
//   return (
//     <div className="p-6 bg-white rounded-lg shadow">
//       <h2 className="text-xl font-bold mb-4">Reports</h2>
//       <p>Display reports.</p>
//     </div>
//   );
// };

// export default Reports;

// import React from 'react';

// const Reports: React.FC = () => {
//   return (
//     <div className="p-6 bg-white rounded-lg shadow">
//       <h2 className="text-xl font-bold mb-4">Reports</h2>
//       <p>Display reports.</p>
//     </div>
//   );
// };

// export default Reports;
