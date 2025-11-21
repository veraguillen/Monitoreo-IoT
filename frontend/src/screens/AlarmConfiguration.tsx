import React, { useState } from "react";
import axios from "axios";

const AlarmConfiguration: React.FC = () => {
  const [sensorId, setSensorId] = useState("");
  const [threshold, setThreshold] = useState("");
  const [notificationEmails, setNotificationEmails] = useState("");
  const [notificationPhones, setNotificationPhones] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    try {
      const token = localStorage.getItem("access_token");
      if (!token) {
        setError("No se encontro token");
        return;
      }
      const payload = {
        sensor_id: sensorId,
        min_threshold: parseFloat(threshold),
        max_threshold: parseFloat(threshold),
        severity: "ALTA",
        is_active: true,
        alarm_class: "HIGH",
        system_id: "default",
        notification_emails: notificationEmails
          .split(",")
          .map((email) => email.trim()),
        notification_phones: notificationPhones
          .split(",")
          .map((phone) => phone.trim()),
      };

      await axios.post(
        import.meta.env["VITE_API_BASE_URL"] + "/alarms/",
        payload,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );
      setSuccess("Alarm configuration saved successfully.");
    } catch (err) {
      console.error(err);
      setError("Failed to save alarm configuration.");
    }
  };

  return (
    <div className="p-6 bg-white rounded-lg shadow">
      <h2 className="text-xl font-bold mb-4">Configuración de Alarmas</h2>
      {error && <p className="text-red-500 mb-2">{error}</p>}
      {success && <p className="text-green-500 mb-2">{success}</p>}
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-gray-700">ID del Sensor</label>
          <input
            type="text"
            value={sensorId}
            onChange={(e) => setSensorId(e.target.value)}
            className="w-full border border-gray-300 rounded p-2"
            placeholder="Ingrese el ID del sensor"
            required
          />
        </div>
        <div>
          <label className="block text-gray-700">Umbral</label>
          <input
            type="number"
            value={threshold}
            onChange={(e) => setThreshold(e.target.value)}
            className="w-full border border-gray-300 rounded p-2"
            placeholder="Ingrese el valor umbral"
            required
          />
        </div>
        <div>
          <label className="block text-gray-700">
            Emails de Notificación (separados por coma)
          </label>
          <input
            type="text"
            value={notificationEmails}
            onChange={(e) => setNotificationEmails(e.target.value)}
            className="w-full border border-gray-300 rounded p-2"
            placeholder="email1@example.com, email2@example.com"
          />
        </div>
        <div>
          <label className="block text-gray-700">
            Teléfonos de Notificación (separados por coma)
          </label>
          <input
            type="text"
            value={notificationPhones}
            onChange={(e) => setNotificationPhones(e.target.value)}
            className="w-full border border-gray-300 rounded p-2"
            placeholder="+1234567890, +0987654321"
          />
        </div>
        <button
          type="submit"
          className="w-full bg-blue-600 text-white p-2 rounded hover:bg-blue-700 transition-colors"
        >
          Guardar Configuración
        </button>
      </form>
    </div>
  );
};

export default AlarmConfiguration;



// import React from 'react';

// const AlarmConfiguration: React.FC = () => {
//   return (
//     <div className="p-6 bg-white rounded-lg shadow">
//       <h2 className="text-xl font-bold mb-4">Configuración de Alarmas</h2>
//       <p>
//         Allow configuration of sensor alarms with thresholds and notifications.
//       </p>
//     </div>
//   );
// };

// export default AlarmConfiguration;
