import axios from 'axios';


// Definir la base de la URL (asegúrate de que esta constante exista)
const API_BASE_URL = import.meta.env["VITE_API_BASE_URL"];

export const loginUser = async (username: string, password: string) => {
  const response = await axios.post(`${API_BASE_URL}/auth/login`, {
    username,
    password,
  });
  return response.data;
}



export const registerUser = async (
  username: string,
  email: string,
  password: string
) => {
  const response = await axios.post(`${API_BASE_URL}/auth/register`, {
    username,
    email,
    password,
  });
  return response.data;
};

export const getUsers = async (token: string | null) => {
  const response = await axios.get(`${API_BASE_URL}/users/`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return response.data;
};

export const updateUserRole = async (
  token: string | null,
  username: string,
  newRole: string
) => {
  const response = await axios.put(
    `${API_BASE_URL}/users/${username}/role`,
    { role: newRole },
    { headers: { Authorization: `Bearer ${token}` } }
  );
  return response.data;
};