import axios from "axios";
import { Sensor } from "../types/sensor";

interface Dashboard {
  id: string;
  name: string;
  parameters: Sensor[];
}

interface DashboardResponse {
  dashboards: Dashboard[];
}

const API_BASE_URL = import.meta.env["VITE_API_BASE_URL"];

export const getDashboards = async (): Promise<DashboardResponse> => {
  const response = await axios.get<DashboardResponse>(
    `${API_BASE_URL}/api/v1/dashboards`
  );
  return response.data;
};

export const getTemperatureDashboard = async () => {
  const response = await axios.get(
    `${API_BASE_URL}/api/v1/dashboards/temperature`
  );
  return response.data;
};

export const getHistoricalDashboards = async () => {
  const response = await axios.get(
    `${API_BASE_URL}/api/v1/dashboards/historical`
  );
  return response.data;
};

export const getAlarmsDashboard = async () => {
  const response = await axios.get(`${API_BASE_URL}/api/v1/dashboards/alarms`);
  return response.data;
};

export const generateReport = async (payload: any) => {
  const response = await axios.post(
    `${API_BASE_URL}/api/v1/reports/generate`,
    payload,
    {
      responseType: "blob",
    }
  );
  return response.data;
};

import axios from "axios";
import { Sensor } from "../types/sensor";

interface Dashboard {
  id: string;
  name: string;
  parameters: Sensor[];
}

interface DashboardResponse {
  dashboards: Dashboard[];
}

const API_BASE_URL = import.meta.env["VITE_API_BASE_URL"];

export const getDashboards = async (): Promise<DashboardResponse> => {
  const response = await axios.get<DashboardResponse>(`${API_BASE_URL}/api/v1/dashboards`);
  return response.data;
};

export const getTemperatureDashboard = async () => {
  const response = await axios.get(`${API_BASE_URL}/api/v1/dashboards/temperature`);
  return response.data;
};

export const getHistoricalDashboards = async () => {
  const response = await axios.get(`${API_BASE_URL}/api/v1/dashboards/historical`);
  return response.data;
};

export const getAlarmsDashboard = async () => {
  const response = await axios.get(`${API_BASE_URL}/api/v1/dashboards/alarms`);
  return response.data;
};

export const generateReport = async (payload: any) => {
  const response = await axios.post(
    `${API_BASE_URL}/api/v1/reports/generate`,
    payload,
    {
      responseType: "blob",
    }
  );
  return response.data;
};
