import axios from "axios";
import { Sensor } from "../types/sensor";

const API_URL = import.meta.env["VITE_API_BASE_URL"];
// const API_URL = 'http://localhost:8000/api/v1';

export const getSensors = () => axios.get<Sensor[]>(`${API_URL}/sensors`);
export const getSensor = (id: number) =>
  axios.get<Sensor>(`${API_URL}/sensors/${id}`);
