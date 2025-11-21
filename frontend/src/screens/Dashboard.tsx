import React from "react";
import SensorPanel from "../components/SensorPanel";
// import DashboardComponent from "../components/DashboardComponent";
import TemperatureChart from "../components/TemperatureChart";
import AlarmPanel from "../components/AlarmPanel";

const Dashboard: React.FC = () => {
  return (
    <div className="min-h-screen flex flex-col bg-gray-50">
      {/* Header Area - puedes añadir aquí un header si lo necesitas */}
      
      {/* Main Content */}
<<<<<<< HEAD
      <main className="p-6 space-y-6">
        <div>
          {/* <DashboardComponent /> */}

          <SensorPanel />
        </div>
        <div className="bg-white rounded-lg shadow-sm p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            Tendencias de Temperatura
          </h2>
          <div className="h-96">
=======
      <main className="flex-1 p-6 space-y-8">
        <div className="grid grid-cols-1 gap-8">
          {/* Panel de Sensores */}
          <section>
            <SensorPanel />
          </section>
          
          {/* Panel de Tendencias de Temperatura */}
          <section>
>>>>>>> 30a2b4dce5f96bd57454637bb09055784048bbdb
            <TemperatureChart />
          </section>
          
          {/* Panel de Alarmas */}
          <section>
            <AlarmPanel />
          </section>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t p-4 text-center text-sm text-gray-500">
        © 2025 Noja Inspect. All rights reserved.
      </footer>
    </div>
  );
};

export default Dashboard;