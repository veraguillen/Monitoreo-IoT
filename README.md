# 🏥 PharmaWatch - Sistema de Monitoreo Industrial IoT


## 📋 Descripción

PharmaWatch es una plataforma full-stack de monitoreo industrial en tiempo real que permite el seguimiento y análisis de condiciones ambientales en la industria farmacéutica. Procesa más de 6,000 lecturas diarias de 150+ sensores con un 99.2% de disponibilidad.

## ✨ Características Principales

- **Monitoreo en Tiem Real**: Visualización de datos de sensores en tiempo real
- **Detección de Anomalías**: Algoritmos de Machine Learning con 92% de precisión
- **Alertas Automáticas**: Notificaciones en tiempo real de condiciones críticas
- **Reportes PDF**: Generación automática de informes regulatorios
- **Panel de Control Interactivo**: Interfaz intuitiva con gráficos y métricas clave

## 🛠️ Tecnologías

### Backend
- **Framework**: FastAPI
- **Base de Datos**: PostgreSQL
- **Caché**: Redis
- **Machine Learning**: scikit-learn (Isolation Forest)
- **Tareas Programadas**: APScheduler
- **APIs Externas**: Netbiter, Twilio, OpenRouter

### Frontend
- **Framework**: React 19
- **Lenguaje**: TypeScript
- **Estilos**: TailwindCSS
- **Gestión de Estado**: React Query

## 🚀 Empezando

### Requisitos Previos

- Python 3.9+
- Node.js 16+
- PostgreSQL 13+
- Redis 6+

### Instalación

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/tu-usuario/pharmawatch.git
   cd pharmawatch
   ```

2. Configurar variables de entorno (crear archivo `.env`):
   ```
   DATABASE_URL=postgresql://user:password@localhost:5432/pharmawatch
   REDIS_URL=redis://localhost:6379
   # Otras variables de entorno necesarias
   ```

3. Instalar dependencias del backend:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # En Windows: .\venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. Instalar dependencias del frontend:
   ```bash
   cd ../frontend
   npm install
   ```

5. Iniciar los servicios:
   ```bash
   # En una terminal (backend)
   cd backend
   uvicorn main:app --reload

   # En otra terminal (frontend)
   cd frontend
   npm start
   ```

## 📊 Estructura del Proyecto

```
pharmawatch/
├── backend/               # Código del servidor FastAPI
│   ├── app/
│   │   ├── api/          # Endpoints de la API
│   │   ├── core/         # Configuraciones centrales
│   │   ├── models/       # Modelos de base de datos
│   │   ├── services/     # Lógica de negocio
│   │   └── ml/           # Modelos de Machine Learning
│   └── requirements.txt  # Dependencias de Python
│
├── frontend/             # Aplicación React
│   ├── public/
│   └── src/
│       ├── components/   # Componentes React
│       ├── pages/        # Páginas de la aplicación
│       └── services/     # Llamadas a la API
│
└── docs/                 # Documentación adicional
```

## 📈 Métricas Clave

- **Precisión de detección de anomalías**: 92%
- **Reducción de latencia**: 65%
- **Reducción de llamadas a API externa**: 80%
- **Disponibilidad**: 99.2%
- **Sensores monitoreados**: 150+
- **Lecturas diarias**: 6,000+



