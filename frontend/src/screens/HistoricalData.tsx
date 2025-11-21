<<<<<<< HEAD
import React, { useState } from 'react';
import axios from 'axios';
=======
import React, { useState } from "react";
import axios from "axios";
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb

interface Reading {
  id: string;
  sensor_id: string;
  name: string | null;
  timestamp: string;
  value: number;
  digital_signature: string;
}

interface ValidDate {
  date: Date;
  isoDate: string;
}

const HistoricalData: React.FC = () => {
  const [readings, setReadings] = useState<Reading[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
<<<<<<< HEAD
  const [error, setError] = useState<string>('');
  const [startDate, setStartDate] = useState<string>('');
  const [endDate, setEndDate] = useState<string>('');

  const getAuthToken = (): string | null => {
    return localStorage.getItem('access_token') || null;
  };

  const fetchReadings = async () => {
    if (startDate && endDate && startDate > endDate) {
      setError('La fecha de inicio no puede ser posterior a la de fin');
=======
  const [error, setError] = useState<string>("");
  const [startDate, setStartDate] = useState<string>("");
  const [endDate, setEndDate] = useState<string>("");

  const parseAndValidateDate = (dateString: string): ValidDate | null => {
    if (!dateString) return null;

    const date = new Date(dateString);
    if (isNaN(date.getTime())) return null;

    const isoDate = date.toISOString().split("T")[0];
    if (!isoDate) return null;

    return {
      date,
      isoDate,
    };
  };

  const fetchReadings = async () => {
    setError("");

    if (!startDate || !endDate) {
      setError("Por favor selecciona ambas fechas");
      return;
    }

    const startDateData = parseAndValidateDate(startDate);
    const endDateData = parseAndValidateDate(endDate);

    if (!startDateData || !endDateData) {
      setError("Formato de fecha inválido");
      return;
    }

    if (startDateData.date > endDateData.date) {
      setError("La fecha de inicio no puede ser posterior a la de fin");
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
      return;
    }

    setLoading(true);

    try {
<<<<<<< HEAD
      const token = getAuthToken();
      const params = new URLSearchParams();
      
      if (startDate) {
        // Convertir a fecha ISO sin zona horaria
        const startDateTime = new Date(startDate);
        startDateTime.setHours(0, 0, 0, 0);
        params.append('start_date', startDateTime.toISOString().split('T')[0]);
      }
      if (endDate) {
        // Convertir a fecha ISO sin zona horaria
        const endDateTime = new Date(endDate);
        endDateTime.setHours(23, 59, 59, 999);
        params.append('end_date', endDateTime.toISOString().split('T')[0]);
      }

      const response = await axios.get(
        `http://localhost:8000/api/v1/readings/?${params.toString()}`,
=======
      const token = localStorage.getItem("access_token");
      if (!token) {
        setError("No se encontro token");
        return;
      }
      const params = new URLSearchParams();

      startDateData.date.setHours(0, 0, 0, 0);
      endDateData.date.setHours(23, 59, 59, 999);

      params.append("start_date", startDateData.isoDate);
      params.append("end_date", endDateData.isoDate);

      const response = await axios.get(
        import.meta.env["VITE_API_BASE_URL"] +
          `/readings/?${params.toString()}`,
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

<<<<<<< HEAD
      setReadings(response.data as unknown as Reading[]);
    } catch (err) {
      console.error('Error:', err);
      setError('Error al cargar los datos históricos');
=======
      setReadings(response.data as Reading[]);
    } catch (err) {
      console.error("Error fetching data:", err);
      setError("Error al cargar los datos históricos");
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 bg-white rounded-lg shadow">
      <h2 className="text-xl font-bold mb-4">Historial de Datos</h2>
<<<<<<< HEAD
      
      <div className="mb-6">
        <div className="flex gap-4">
          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 mb-1">Fecha de inicio</label>
=======

      <div className="mb-6">
        <div className="flex gap-4">
          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Fecha de inicio
            </label>
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              max={endDate || undefined}
            />
          </div>
          <div className="flex-1">
<<<<<<< HEAD
            <label className="block text-sm font-medium text-gray-700 mb-1">Fecha de fin</label>
=======
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Fecha de fin
            </label>
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              min={startDate || undefined}
            />
          </div>
        </div>

        <div className="mt-4">
          <button
            onClick={fetchReadings}
            disabled={loading || !startDate || !endDate}
            className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-500 hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? (
              <>
<<<<<<< HEAD
                <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                Buscando...
              </>
            ) : 'Buscar Datos'}
=======
                <svg
                  className="animate-spin -ml-1 mr-3 h-5 w-5 text-white"
                  xmlns="http://www.w3.org/2000/svg"
                  fill="none"
                  viewBox="0 0 24 24"
                >
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                  ></circle>
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                  ></path>
                </svg>
                Buscando...
              </>
            ) : (
              "Buscar Datos"
            )}
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
          </button>
        </div>
      </div>

      {error && <p className="text-red-500 mb-4">{error}</p>}

      {!loading && readings.length === 0 && (
        <div className="text-gray-500 text-center py-8">
<<<<<<< HEAD
          No se encontraron registros para el rango de fechas seleccionado
=======
          {startDate && endDate
            ? "No se encontraron registros para el rango de fechas seleccionado"
            : "Selecciona un rango de fechas para buscar"}
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
        </div>
      )}

      {readings.length > 0 && (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Sensor
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Fecha y Hora
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Valor
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Firma Digital
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {readings.map((reading) => (
                <tr key={reading.id}>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="font-medium text-gray-900">
<<<<<<< HEAD
                      {reading.name || 'Sensor sin nombre'}
                    </div>
                    <div className="text-sm text-gray-500">{reading.sensor_id}</div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {new Date(reading.timestamp).toLocaleDateString('es-ES', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit'
=======
                      {reading.name || "Sensor sin nombre"}
                    </div>
                    <div className="text-sm text-gray-500">
                      {reading.sensor_id}
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {new Date(reading.timestamp).toLocaleDateString("es-ES", {
                      year: "numeric",
                      month: "long",
                      day: "numeric",
                      hour: "2-digit",
                      minute: "2-digit",
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
                    })}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-blue-100 text-blue-800">
                      {reading.value.toFixed(1)}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-500">
                    {reading.digital_signature.slice(0, 10)}...
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default HistoricalData;
// import React from 'react';

// const HistoricalData: React.FC = () => {
//   return (
//     <div className="p-6 bg-white rounded-lg shadow">
//       <h2 className="text-xl font-bold mb-4">Histórico de Datos</h2>
//       <p>
//         Display historical sensor data with filters and export options (e.g.,
//         PDF).
//       </p>
//     </div>
//   );
// };

// export default HistoricalData;

// import React, { useState } from "react";
// import axios from "axios";

// interface Reading {
//   id: string;
//   sensor_id: string;
//   name: string | null;
//   timestamp: string;
//   value: number;
//   digital_signature: string;
// }

// const HistoricalData: React.FC = () => {
//   const [readings, setReadings] = useState<Reading[]>([]);
//   const [loading, setLoading] = useState<boolean>(false);
//   const [error, setError] = useState<string>("");
//   const [startDate, setStartDate] = useState<string>("");
//   const [endDate, setEndDate] = useState<string>("");

//   const getAuthToken = (): string | null => {
//     return localStorage.getItem("access_token") || null;
//   };

//   const fetchReadings = async () => {
//     if (startDate && endDate && startDate > endDate) {
//       setError("La fecha de inicio no puede ser posterior a la de fin");
//       return;
//     }

//     setLoading(true);
//     setError("");
//     try {
//       const token = getAuthToken();
//       const params = new URLSearchParams();

//       if (startDate) {
//         // Convertir a fecha ISO sin zona horaria
//         const startDateTime = new Date(startDate);
//         startDateTime.setHours(0, 0, 0, 0);
//         params.append("start_date", startDateTime.toISOString().split("T")[0]);
//       }
//       if (endDate) {
//         // Convertir a fecha ISO sin zona horaria
//         const endDateTime = new Date(endDate);
//         endDateTime.setHours(23, 59, 59, 999);
//         params.append("end_date", endDateTime.toISOString().split("T")[0]);
//       }

//       const response = await axios.get(
//         `http://localhost:8000/api/v1/readings/?${params.toString()}`,
//         {
//           headers: token ? { Authorization: `Bearer ${token}` } : {},
//         }
//       );

//       setReadings(response.data as unknown as Reading[]);
//     } catch (err) {
//       console.error("Error:", err);
//       setError("Error al cargar los datos históricos");
//     } finally {
//       setLoading(false);
//     }
//   };

//   return (
//     <div className="p-6 bg-white rounded-lg shadow">
//       <h2 className="text-xl font-bold mb-4">Historial de Datos</h2>

//       <div className="mb-6">
//         <div className="flex gap-4">
//           <div className="flex-1">
//             <label className="block text-sm font-medium text-gray-700 mb-1">
//               Fecha de inicio
//             </label>
//             <input
//               type="date"
//               value={startDate}
//               onChange={(e) => setStartDate(e.target.value)}
//               className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
//               max={endDate || undefined}
//             />
//           </div>
//           <div className="flex-1">
//             <label className="block text-sm font-medium text-gray-700 mb-1">
//               Fecha de fin
//             </label>
//             <input
//               type="date"
//               value={endDate}
//               onChange={(e) => setEndDate(e.target.value)}
//               className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
//               min={startDate || undefined}
//             />
//           </div>
//         </div>

//         <div className="mt-4">
//           <button
//             onClick={fetchReadings}
//             disabled={loading || !startDate || !endDate}
//             className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-500 hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
//           >
//             {loading ? (
//               <>
//                 <svg
//                   className="animate-spin -ml-1 mr-3 h-5 w-5 text-white"
//                   xmlns="http://www.w3.org/2000/svg"
//                   fill="none"
//                   viewBox="0 0 24 24"
//                 >
//                   <circle
//                     className="opacity-25"
//                     cx="12"
//                     cy="12"
//                     r="10"
//                     stroke="currentColor"
//                     strokeWidth="4"
//                   ></circle>
//                   <path
//                     className="opacity-75"
//                     fill="currentColor"
//                     d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
//                   ></path>
//                 </svg>
//                 Buscando...
//               </>
//             ) : (
//               "Buscar Datos"
//             )}
//           </button>
//         </div>
//       </div>

//       {error && <p className="text-red-500 mb-4">{error}</p>}

//       {!loading && readings.length === 0 && (
//         <div className="text-gray-500 text-center py-8">
//           No se encontraron registros para el rango de fechas seleccionado
//         </div>
//       )}

//       {readings.length > 0 && (
//         <div className="overflow-x-auto">
//           <table className="min-w-full divide-y divide-gray-200">
//             <thead className="bg-gray-50">
//               <tr>
//                 <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
//                   Sensor
//                 </th>
//                 <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
//                   Fecha y Hora
//                 </th>
//                 <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
//                   Valor
//                 </th>
//                 <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
//                   Firma Digital
//                 </th>
//               </tr>
//             </thead>
//             <tbody className="bg-white divide-y divide-gray-200">
//               {readings.map((reading) => (
//                 <tr key={reading.id}>
//                   <td className="px-6 py-4 whitespace-nowrap">
//                     <div className="font-medium text-gray-900">
//                       {reading.name || "Sensor sin nombre"}
//                     </div>
//                     <div className="text-sm text-gray-500">
//                       {reading.sensor_id}
//                     </div>
//                   </td>
//                   <td className="px-6 py-4 whitespace-nowrap">
//                     {new Date(reading.timestamp).toLocaleDateString("es-ES", {
//                       year: "numeric",
//                       month: "long",
//                       day: "numeric",
//                       hour: "2-digit",
//                       minute: "2-digit",
//                     })}
//                   </td>
//                   <td className="px-6 py-4 whitespace-nowrap">
//                     <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-blue-100 text-blue-800">
//                       {reading.value.toFixed(1)}
//                     </span>
//                   </td>
//                   <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-500">
//                     {reading.digital_signature.slice(0, 10)}...
//                   </td>
//                 </tr>
//               ))}
//             </tbody>
//           </table>
//         </div>
//       )}
//     </div>
//   );
// };

// export default HistoricalData;
// import React from 'react';

// const HistoricalData: React.FC = () => {
//   return (
//     <div className="p-6 bg-white rounded-lg shadow">
//       <h2 className="text-xl font-bold mb-4">Histórico de Datos</h2>
//       <p>
//         Display historical sensor data with filters and export options (e.g.,
//         PDF).
//       </p>
//     </div>
//   );
// };

// export default HistoricalData;

// import React from 'react';

// const HistoricalData: React.FC = () => {
//   return (
//     <div className="p-6 bg-white rounded-lg shadow">
//       <h2 className="text-xl font-bold mb-4">Histórico de Datos</h2>
//       <p>
//         Display historical sensor data with filters and export options (e.g.,
//         PDF).
//       </p>
//     </div>
//   );
// };

// export default HistoricalData;
