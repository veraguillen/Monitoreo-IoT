import axios from "axios";

const apiClient = axios.create({
  baseURL: import.meta.env["VITE_API_BASE_URL"],
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  // Obtener el token de la variable de entorno primero, si no existe usar el localStorage
  const token =
    import.meta.env["VITE_API_TOKEN"] || localStorage.getItem("access_token");
  if (token) {
    config.headers = config.headers || {};
    config.headers["Authorization"] = `Bearer ${token}`;
  }
  return config;
});

export default apiClient;