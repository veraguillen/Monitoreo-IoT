import React, { useEffect, useState } from 'react';
import { Line } from 'react-chartjs-2';
import { fetchAnomalies } from '../api/anomalies';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { AlertTriangle, Activity, Loader } from 'lucide-react';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

interface TimeSeriesChartProps {
  sensorId: string;
  startDate: Date;
  endDate: Date;
  readings?: { timestamp: string; value: number }[];
}

const TimeSeriesChart: React.FC<TimeSeriesChartProps> = ({ 
  sensorId, 
  startDate, 
  endDate, 
  readings = [] 
}) => {
  const [anomalies, setAnomalies] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadAnomalies = async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await fetchAnomalies({
          sensor_id: sensorId,
          start_date: startDate.toISOString().split('T')[0],
          end_date: endDate.toISOString().split('T')[0],
          limit: 1000,
        });
        setAnomalies(data.anomalies);
        
        if (data.anomalies.length === 0) {
          setError('No se encontraron anomalías para el rango seleccionado');
        }
      } catch (error) {
        console.error('Error loading anomalies for chart:', error);
        setError('Error al cargar las anomalías');
      } finally {
        setLoading(false);
      }
    };

    if (sensorId && startDate && endDate) {
      loadAnomalies();
    }
  }, [sensorId, startDate, endDate]);

  // Extraer las lecturas de las anomalías
  const extractedReadings = React.useMemo(() => {
    return anomalies
      .filter(anomaly => anomaly?.reading_timestamp && anomaly?.reading_value !== undefined)
      .map(anomaly => ({
        timestamp: anomaly.reading_timestamp,
        value: anomaly.reading_value
      }))
      .sort((a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime());
  }, [anomalies]);

  // Crear un mapa seguro de anomalías
  const anomalyMap = React.useMemo(() => {
    const map = new Map<string, number>();
    anomalies.forEach(anomaly => {
      if (anomaly?.reading_timestamp) {
        map.set(anomaly.reading_timestamp, anomaly.anomaly_score);
      }
    });
    return map;
  }, [anomalies]);

 
  const { chartData, hasData } = React.useMemo(() => {

    const safeReadings = readings.length > 0 ? readings : extractedReadings;
    
    const labels = safeReadings.map(r => 
      r?.timestamp ? new Date(r.timestamp).toLocaleString() : ''
    ).filter(Boolean);

    const dataPoints = safeReadings.map(r => r?.value ?? null);

    const pointRadius = safeReadings.map(r => {
      if (!r?.timestamp) return 3;
      const timestamp = r.timestamp;
      return anomalyMap.has(timestamp) ? 6 : 3;
    });

    const pointBackgroundColor = safeReadings.map(r => {
      if (!r?.timestamp) return 'rgb(75, 192, 192)';
      const timestamp = r.timestamp;
      return anomalyMap.has(timestamp) ? 'rgb(255, 99, 132)' : 'rgb(75, 192, 192)';
    });

    return {
      chartData: {
        labels,
        datasets: [
          {
            label: 'Valores del Sensor',
            data: dataPoints,
            borderColor: 'rgb(99, 102, 241)', // Indigo color
            tension: 0.1,
            pointRadius,
            pointBackgroundColor,
          },
        ],
      },
      hasData: labels.length > 0 && dataPoints.some(v => v !== null)
    };
  }, [readings, extractedReadings, anomalyMap]);

  // Configuración segura del tooltip
  const options = React.useMemo(() => ({
    responsive: true,
    plugins: {
      legend: {
        position: 'top' as const,
      },
      tooltip: {
        callbacks: {
          afterLabel: (context: any) => {
            try {
             
              const currentReadings = readings.length > 0 ? readings : extractedReadings;
              if (!Array.isArray(currentReadings)) return '';
              
              const reading = currentReadings[context.dataIndex];
              if (!reading?.timestamp) return '';
              
              const anomalyScore = anomalyMap.get(reading.timestamp);
              
              return anomalyScore !== undefined 
                ? `Score de Anomalía: ${anomalyScore.toFixed(4)}` 
                : '';
            } catch (error) {
              console.error('Error in tooltip callback:', error);
              return '';
            }
          },
        },
      },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: 'Fecha y Hora',
        },
      },
      y: {
        title: {
          display: true,
          text: 'Valor del Sensor',
        },
      },
    },
  }), [readings, extractedReadings, anomalyMap]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64 w-full">
        <div className="flex flex-col items-center">
          <Loader className="w-8 h-8 text-blue-500 animate-spin" />
          <p className="mt-2 text-sm text-gray-500">Cargando datos...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center p-4 bg-yellow-50 rounded-lg border border-yellow-200 text-yellow-700">
        <AlertTriangle className="w-5 h-5 mr-2 text-yellow-500" />
        <span>{error}</span>
      </div>
    );
  }

  if (!hasData) {
    return (
      <div className="flex items-center p-4 bg-blue-50 rounded-lg border border-blue-200 text-blue-700">
        <Activity className="w-5 h-5 mr-2 text-blue-500" />
        <span>No hay datos disponibles para mostrar. Verifica que el sensor tenga lecturas en el rango de fechas seleccionado.</span>
      </div>
    );
  }

  return (
    <div className="h-full w-full p-4">
      <Line options={options} data={chartData} />
    </div>
  );
};

export default TimeSeriesChart;