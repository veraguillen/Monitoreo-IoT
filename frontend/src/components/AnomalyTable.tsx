import React, { useState, useEffect } from 'react';
import { fetchAnomalies } from '../api/anomalies';
import DatePicker from 'react-datepicker';
import 'react-datepicker/dist/react-datepicker.css';
import { ChevronLeft, ChevronRight, Search, RefreshCw } from 'lucide-react';

const AnomalyTable: React.FC = () => {
  const [anomalies, setAnomalies] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({
    sensor_id: '',
    start_date: null as Date | null,
    end_date: null as Date | null,
    skip: 0,
    limit: 10,
  });

  const loadAnomalies = async () => {
    setLoading(true);
    try {
      const formattedFilters = {
        ...filters,
        start_date: filters.start_date ? filters.start_date.toISOString().split('T')[0] : undefined,
        end_date: filters.end_date ? filters.end_date.toISOString().split('T')[0] : undefined,
      };
      
      const data = await fetchAnomalies(formattedFilters);
      setAnomalies(data.anomalies);
      setTotal(data.total);
    } catch (error) {
      console.error('Failed to load anomalies:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnomalies();
  }, [filters.skip, filters.limit]);

  const handleFilterChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFilters({ ...filters, [e.target.name]: e.target.value });
  };

  const handleDateChange = (date: Date | null, field: 'start_date' | 'end_date') => {
    setFilters({ ...filters, [field]: date });
  };

  const handleApplyFilters = () => {
    setFilters(prev => ({ ...prev, skip: 0 })); 
    loadAnomalies();
  };

  const handlePageChange = (newPage: number) => {
    setFilters({ ...filters, skip: newPage * filters.limit });
  };

  const handleRowsPerPageChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setFilters({ ...filters, limit: parseInt(e.target.value, 10), skip: 0 });
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return '-';
    return new Date(dateString).toLocaleString();
  };

  const totalPages = Math.ceil(total / filters.limit);
  const currentPage = Math.floor(filters.skip / filters.limit);

  return (
    <div className="w-full bg-white rounded-lg shadow-lg">
      <div className="p-6">
        <h2 className="text-xl font-bold text-gray-800 mb-4">Detección de Anomalías</h2>
        
        <div className="flex flex-wrap gap-4 mb-6">
          <div className="relative">
            <p className="text-xs text-gray-500 mb-1">ID del Sensor</p>
            <div className="relative">
              <div className="absolute inset-y-0 left-0 flex items-center pl-3">
                <Search className="h-4 w-4 text-gray-500" />
              </div>
              <input
                type="text"
                name="sensor_id"
                placeholder="ID del Sensor"
                value={filters.sensor_id}
                onChange={handleFilterChange}
                className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>
          
          <div>
            <p className="text-xs text-gray-500 mb-1">Fecha Inicio</p>
            <DatePicker
              selected={filters.start_date}
              onChange={(date) => handleDateChange(date, 'start_date')}
              selectsStart
              startDate={filters.start_date}
              endDate={filters.end_date}
              dateFormat="yyyy-MM-dd"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>
          
          <div>
            <p className="text-xs text-gray-500 mb-1">Fecha Fin</p>
            <DatePicker
              selected={filters.end_date}
              onChange={(date) => handleDateChange(date, 'end_date')}
              selectsEnd
              startDate={filters.start_date}
              endDate={filters.end_date}
              minDate={filters.start_date || undefined}
              dateFormat="yyyy-MM-dd"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>
          
          <button 
            className="flex items-center px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:bg-blue-300 transition"
            onClick={handleApplyFilters}
            disabled={loading}
          >
            <RefreshCw className={`h-4 w-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
            {loading ? 'Aplicando...' : 'Aplicar Filtros'}
          </button>
        </div>
        
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Fecha Lectura</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Sensor</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Valor</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Score Anomalía</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Fecha Detección</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Modelo</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-6 py-4 text-center text-sm text-gray-500">
                    <div className="flex justify-center">
                      <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-500"></div>
                    </div>
                    <p className="mt-2">Cargando...</p>
                  </td>
                </tr>
              ) : anomalies.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-4 text-center text-sm text-gray-500">No se encontraron anomalías</td>
                </tr>
              ) : (
                anomalies.map((anomaly) => (
                  <tr key={anomaly.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{formatDate(anomaly.reading_timestamp)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-800">{anomaly.sensor_name || anomaly.reading?.sensor?.name || '-'}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-800 font-medium">{anomaly.reading_value?.toFixed(2) || '-'}</td>
                    <td className={`px-6 py-4 whitespace-nowrap text-sm font-medium ${anomaly.anomaly_score < 0 ? 'text-red-600' : 'text-green-600'}`}>
                      {anomaly.anomaly_score.toFixed(4)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{formatDate(anomaly.prediction_timestamp)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-800">{anomaly.anomaly_model_version || '-'}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        
        {/* Pagination */}
        <div className="flex items-center justify-between mt-6">
          <div className="flex items-center space-x-2">
            <span className="text-sm text-gray-700">
              Filas por página:
            </span>
            <select
              value={filters.limit}
              onChange={handleRowsPerPageChange}
              className="px-2 py-1 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {[5, 10, 25, 50].map(pageSize => (
                <option key={pageSize} value={pageSize}>{pageSize}</option>
              ))}
            </select>
          </div>
          
          <div className="flex items-center">
            <span className="text-sm text-gray-700 mr-4">
              {filters.skip + 1}-{Math.min(filters.skip + filters.limit, total)} de {total}
            </span>
            <div className="flex space-x-1">
              <button
                onClick={() => handlePageChange(currentPage - 1)}
                disabled={currentPage === 0}
                className="p-1 rounded-full hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronLeft className="h-5 w-5" />
              </button>
              <button
                onClick={() => handlePageChange(currentPage + 1)}
                disabled={currentPage >= totalPages - 1}
                className="p-1 rounded-full hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronRight className="h-5 w-5" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AnomalyTable;