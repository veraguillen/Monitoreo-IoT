import express from 'express';
import { fileURLToPath } from 'url';
import path from 'path';
import compression from 'compression';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const API_BASE_URL = import.meta.env["VITE_API_BASE_URL"] || 'http://localhost:8000/api/v1';
const app = express();
const PORT = process.env.PORT || 8080;

// Habilitar compresión para mejorar el rendimiento
app.use(compression());

// Servir archivos estáticos desde el directorio dist
app.use(express.static(path.join(__dirname, 'dist')));

// Manejar todas las rutas para soportar SPA
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'dist', 'index.html'));
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Server is running on port ${PORT}`);
});