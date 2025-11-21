import React, { useState } from 'react';
import AnomalyTable from '../components/AnomalyTable';

import DatePicker from 'react-datepicker';
import 'react-datepicker/dist/react-datepicker.css';
import { ChartLine, Table2, Search } from 'lucide-react';
import TimeSeriesChart from '../components/TimeSeriesCharts';

const AnomalyDashboard: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'table' | 'chart'>('table');
  const [selectedSensor, setSelectedSensor] = useState<string>('');
  const [dateRange, setDateRange] = useState<{ start: Date; end: Date }>({
    start: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000), // Últimos 7 días
    end: new Date(),
  });

  return (
    <div className="p-6 bg-gray-50 min-h-screen">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-2xl font-bold text-gray-800 mb-6">Monitor de Anomalías</h1>
        
        {/* Tabs */}
        <div className="bg-white rounded-lg shadow-md mb-6 overflow-hidden">
          <div className="flex border-b border-gray-200">
            <button
              className={`flex items-center px-4 py-3 text-sm font-medium ${
                activeTab === 'table'
                  ? 'text-blue-600 border-b-2 border-blue-500 bg-blue-50'
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }`}
              onClick={() => setActiveTab('table')}
            >
              <Table2 className="w-4 h-4 mr-2" />
              Tabla de Anomalías
            </button>
            <button
              className={`flex items-center px-4 py-3 text-sm font-medium ${
                activeTab === 'chart'
                  ? 'text-blue-600 border-b-2 border-blue-500 bg-blue-50'
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }`}
              onClick={() => setActiveTab('chart')}
            >
              <ChartLine className="w-4 h-4 mr-2" />
              Visualización Temporal
            </button>
          </div>
        </div>
        
        {/* Content */}
        {activeTab === 'table' && <AnomalyTable />}
        
        {activeTab === 'chart' && (
          <div className="bg-white rounded-lg shadow-lg p-6">
            <h2 className="text-xl font-bold text-gray-800 mb-4">Gráfico de Series Temporales con Anomalías</h2>
            
            <div className="flex flex-wrap gap-4 mb-6">
              <div className="relative">
                <p className="text-xs text-gray-500 mb-1">ID del Sensor</p>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 flex items-center pl-3">
                    <Search className="h-4 w-4 text-gray-500" />
                  </div>
                  <input
                    type="text"
                    placeholder="ID del Sensor"
                    value={selectedSensor}
                    onChange={(e) => setSelectedSensor(e.target.value)}
                    className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
              </div>
              
              <div>
                <p className="text-xs text-gray-500 mb-1">Fecha Inicio</p>
                <DatePicker
                  selected={dateRange.start}
                  onChange={(date) => setDateRange(prev => ({ ...prev, start: date || prev.start }))}
                  selectsStart
                  startDate={dateRange.start}
                  endDate={dateRange.end}
                  dateFormat="yyyy-MM-dd"
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              
              <div>
                <p className="text-xs text-gray-500 mb-1">Fecha Fin</p>
                <DatePicker
                  selected={dateRange.end}
                  onChange={(date) => setDateRange(prev => ({ ...prev, end: date || prev.end }))}
                  selectsEnd
                  startDate={dateRange.start}
                  endDate={dateRange.end}
                  minDate={dateRange.start}
                  dateFormat="yyyy-MM-dd"
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
            </div>
            
            {selectedSensor ? (
              <div className="bg-white border border-gray-200 rounded-lg h-96">
                <TimeSeriesChart
                  sensorId={selectedSensor}
                  startDate={dateRange.start}
                  endDate={dateRange.end}
                  readings={[]} 
                />
              </div>
            ) : (
              <div className="bg-gray-50 border border-gray-200 rounded-lg p-10 text-center">
                <ChartLine className="h-12 w-12 text-gray-400 mx-auto mb-3" />
                <h3 className="text-lg font-medium text-gray-900">Seleccione un sensor</h3>
                <p className="mt-2 text-sm text-gray-500">
                  Ingrese el ID del sensor para visualizar sus datos y anomalías detectadas.
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default AnomalyDashboard;