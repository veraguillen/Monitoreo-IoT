import axios from 'axios';

const API_BASE_URL = import.meta.env["VITE_API_BASE_URL"];

interface Anomaly {
  id: number;
  reading_id: string;
  prediction_timestamp: string;
  anomaly_model_version?: string;
  anomaly_score: number;
  reading_timestamp?: string;
  reading_value?: number;
  sensor_name?: string;
}

interface AnomalyListResponse {
  anomalies: Anomaly[];
  total: number;
}

interface AnomalyFilters {
  sensor_id?: string;
  start_date?: string;
  end_date?: string;
  skip?: number;
  limit?: number;
}

export const fetchAnomalies = async (filters: AnomalyFilters): Promise<AnomalyListResponse> => {
  try {
    const params = new URLSearchParams();
    
    if (filters.sensor_id) params.append('sensor_id', filters.sensor_id);
    if (filters.start_date) params.append('start_date', filters.start_date);
    if (filters.end_date) params.append('end_date', filters.end_date);
    if (filters.skip !== undefined) params.append('skip', filters.skip.toString());
    if (filters.limit !== undefined) params.append('limit', filters.limit.toString());

    const response = await axios.get<AnomalyListResponse>(`${API_BASE_URL}/anomalies`, { params });
    return response.data;
  } catch (error) {
    console.error('Error fetching anomalies:', error);
    throw error;
  }
};