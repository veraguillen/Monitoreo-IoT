# Documentación para Desarrolladores - PharmaWatch (Equipo Desrooloo)

## Introducción

Este documento proporciona información básica para el equipo de desarrollo de Desrrollo sobre el proyecto PharmaWatch.

## Estructura del Proyecto

### Backend

*   **Organización del Proyecto:**

    ```
    backend/
    ├── app/
    │   ├── api/
    │   │   └── v1/
    │   │       └── endpoints/
    │   │           ├── alarms.py
    │   │           ├── dashboards.py
    │   │           ├── readings.py
    │   │           ├── reports.py
    │   │           └── sensors.py
    │   ├── core/
    │   ├── db/
    │   ├── models/
    │   │   ├── alarm.py
    │   │   ├── alarm_config.py
    │   │   ├── alarm_create.py
    │   │   └── sensor.py
    │   ├── schemas/
    │   │   ├── alarm.py
    │   │   └── report.py
    │   └── services/
    │       ├── __pycache__/
    │       ├── API_netbiter.ipynb
    │       ├── dashboard_services.py
    │       ├── data_service.py
    │       ├── notifications_service.py
    │       ├── reports_service.py
    │       └── sensors_service.py
    └── main.py
    ```

*   **Componentes Clave:**

    *   **Models:**
        *   `alarm.py`: Gestiona datos y lógica relacionada con las alarmas.
        *   `alarm_config.py`: Maneja la configuración de las alarmas.
        *   `alarm_create.py`: Contiene la lógica para crear nuevas alarmas.
        *   `sensor.py`: Gestiona datos y configuraciones de los sensores.
    *   **Services:**
        *   `dashboard_services.py`: Gestiona operaciones relacionadas con el dashboard.
        *   `data_service.py`: Gestiona el procesamiento y transformación de datos.
        *   `notifications_service.py`: Maneja la lógica de notificaciones.  **PENDIENTE DE IMPLEMENTACIÓN**
        *   `reports_service.py`: Gestiona la generación y procesamiento de informes.
        *   `sensors_service.py`: Gestiona datos y operaciones de los sensores.
    *   **API Endpoints:**
        *   `alarms.py`: Endpoints relacionados con las alarmas.
        *   `dashboards.py`: Endpoints para la gestión del dashboard.
        *   `readings.py`: Endpoints para las lecturas de los sensores.
        *   `reports.py`: Endpoints para la generación de informes.
        *   `sensors.py`: Endpoints para la gestión de los sensores.

### Frontend

*   **Organización del Proyecto:**

    ```
    frontend/
    ├── src/
    │   ├── api/
    │   │   ├── sensors.ts
    │   │   └── users.ts
    │   ├── components/
    │   │   ├── SensorPanel.tsx
    │   │   └── TemperatureChart.tsx
    │   └── screens/
    │       └── Reports.tsx
    ```

*   **Componentes Clave:**

    *   **API Integration:**
        *   `sensors.ts`: Maneja las llamadas a la API para los datos de los sensores.
        *   `users.ts`: Gestiona las llamadas a la API relacionadas con los usuarios (si aplica).
    *   **Components:**
        *   `SensorPanel.tsx`: Muestra información y controles de los sensores.
        *   `TemperatureChart.tsx`: Visualiza los datos de temperatura.
    *   **Screens:**
        *   `Reports.tsx`: Muestra y gestiona los informes.

## Arquitectura

```mermaid
graph TD
    %% External Systems
    subgraph External Systems
        Netbiter[Netbiter API]
        Email[Email Service]
        SMS[SMS Gateway]
    end

    %% Frontend
    subgraph Frontend
        Browser[Web Browser]
        React[React App]
        SensorsAPI[Sensors API]
        UsersAPI[Users API]
        ReportsAPI[Reports API]
    end

    %% Backend
    subgraph Backend
        FastAPI[FastAPI Server]
        Router[API Router]
        
        subgraph Services
            SensorService[Sensor Service]
            AlarmService[Alarm Service]
            DashboardService[Dashboard Service]
            ReportService[Report Service]
            NotificationService[Notification Service]
        end
        
        subgraph Models
            SensorModel[Sensor Model]
            AlarmModel[Alarm Model]
            ReportModel[ReportModel]
            UserModel[User Model]
        end
        
        subgraph Database
            PostgreSQL[PostgreSQL]
            Alembic[Alembic Migrations]
        end
        
        subgraph Cache
            Redis[Redis Cache]
        end
    end

    %% Data Flow
    Browser --> React
    React --> SensorsAPI
    React --> UsersAPI
    React --> ReportsAPI
    
    SensorsAPI --> Router
    UsersAPI --> Router
    ReportsAPI --> Router
    
    Router --> SensorService
    Router --> AlarmService
    Router --> DashboardService
    Router --> ReportService
    
    SensorService --> SensorModel
    AlarmService --> AlarmModel
    DashboardService --> SensorModel
    ReportService --> ReportModel
    
    SensorService --> PostgreSQL
    AlarmService --> PostgreSQL
    DashboardService --> PostgreSQL
    ReportService --> PostgreSQL
    
    SensorService --> Redis
    DashboardService --> Redis
    
    AlarmService --> NotificationService
    NotificationService --> Email
    NotificationService --> SMS
    
    SensorService --> Netbiter

    %% Styling
    classDef external fill:#f9f,stroke:#333,stroke-width:2px;
    classDef frontend fill:#bbf,stroke:#333,stroke-width:2px;
    classDef backend fill:#bfb,stroke:#333,stroke-width:2px;
    classDef service fill:#ffb,stroke:#333,stroke-width:2px;
    classDef model fill:#fbf,stroke:#333,stroke-width:2px;
    classDef database fill:#bfb,stroke:#333,stroke-width:2px;
    classDef cache fill:#bbf,stroke:#333,stroke-width:2px;

    class Netbiter,Email,SMS external;
    class Browser,React,SensorsAPI,UsersAPI,ReportsAPI frontend;
    class FastAPI,Router,SensorService,AlarmService,DashboardService,ReportService,NotificationService service;
    class SensorModel,AlarmModel,ReportModel,UserModel model;
    class PostgreSQL,Alembic database;
    class Redis cache;
# Documentación para Desarrolladores - PharmaWatch (Equipo Desrooloo)

## Introducción

Este documento proporciona información básica para el equipo de desarrollo de Desrrollo sobre el proyecto PharmaWatch.

## Estructura del Proyecto

### Backend

- **Organización del Proyecto:**

  ```
  backend/
  ├── app/
  │   ├── api/
  │   │   └── v1/
  │   │       └── endpoints/
  │   │           ├── alarms.py
  │   │           ├── dashboards.py
  │   │           ├── readings.py
  │   │           ├── reports.py
  │   │           └── sensors.py
  │   ├── core/
  │   ├── db/
  │   ├── models/
  │   │   ├── alarm.py
  │   │   ├── alarm_config.py
  │   │   ├── alarm_create.py
  │   │   └── sensor.py
  │   ├── schemas/
  │   │   ├── alarm.py
  │   │   └── report.py
  │   └── services/
  │       ├── __pycache__/
  │       ├── API_netbiter.ipynb
  │       ├── dashboard_services.py
  │       ├── data_service.py
  │       ├── notifications_service.py
  │       ├── reports_service.py
  │       └── sensors_service.py
  └── main.py
  ```

- **Componentes Clave:**

  - **Models:**
    - `alarm.py`: Gestiona datos y lógica relacionada con las alarmas.
    - `alarm_config.py`: Maneja la configuración de las alarmas.
    - `alarm_create.py`: Contiene la lógica para crear nuevas alarmas.
    - `sensor.py`: Gestiona datos y configuraciones de los sensores.
  - **Services:**
    - `dashboard_services.py`: Gestiona operaciones relacionadas con el dashboard.
    - `data_service.py`: Gestiona el procesamiento y transformación de datos.
    - `notifications_service.py`: Maneja la lógica de notificaciones. **PENDIENTE DE IMPLEMENTACIÓN**
    - `reports_service.py`: Gestiona la generación y procesamiento de informes.
    - `sensors_service.py`: Gestiona datos y operaciones de los sensores.
  - **API Endpoints:**
    - `alarms.py`: Endpoints relacionados con las alarmas.
    - `dashboards.py`: Endpoints para la gestión del dashboard.
    - `readings.py`: Endpoints para las lecturas de los sensores.
    - `reports.py`: Endpoints para la generación de informes.
    - `sensors.py`: Endpoints para la gestión de los sensores.

### Frontend

- **Organización del Proyecto:**

  ```
  frontend/
  ├── src/
  │   ├── api/
  │   │   ├── sensors.ts
  │   │   └── users.ts
  │   ├── components/
  │   │   ├── SensorPanel.tsx
  │   │   └── TemperatureChart.tsx
  │   └── screens/
  │       └── Reports.tsx
  ```

- **Componentes Clave:**

  - **API Integration:**
    - `sensors.ts`: Maneja las llamadas a la API para los datos de los sensores.
    - `users.ts`: Gestiona las llamadas a la API relacionadas con los usuarios (si aplica).
  - **Components:**
    - `SensorPanel.tsx`: Muestra información y controles de los sensores.
    - `TemperatureChart.tsx`: Visualiza los datos de temperatura.
  - **Screens:**
    - `Reports.tsx`: Muestra y gestiona los informes.

## Arquitectura

```mermaid
graph TD
    %% External Systems
    subgraph External Systems
        Netbiter[Netbiter API]
        Email[Email Service]
        SMS[SMS Gateway]
    end

    %% Frontend
    subgraph Frontend
        Browser[Web Browser]
        React[React App]
        SensorsAPI[Sensors API]
        UsersAPI[Users API]
        ReportsAPI[Reports API]
    end

    %% Backend
    subgraph Backend
        FastAPI[FastAPI Server]
        Router[API Router]

        subgraph Services
            SensorService[Sensor Service]
            AlarmService[Alarm Service]
            DashboardService[Dashboard Service]
            ReportService[Report Service]
            NotificationService[Notification Service]
        end

        subgraph Models
            SensorModel[Sensor Model]
            AlarmModel[Alarm Model]
            ReportModel[ReportModel]
            UserModel[User Model]
        end

        subgraph Database
            PostgreSQL[PostgreSQL]
            Alembic[Alembic Migrations]
        end

        subgraph Cache
            Redis[Redis Cache]
        end
    end

    %% Data Flow
    Browser --> React
    React --> SensorsAPI
    React --> UsersAPI
    React --> ReportsAPI

    SensorsAPI --> Router
    UsersAPI --> Router
    ReportsAPI --> Router

    Router --> SensorService
    Router --> AlarmService
    Router --> DashboardService
    Router --> ReportService

    SensorService --> SensorModel
    AlarmService --> AlarmModel
    DashboardService --> SensorModel
    ReportService --> ReportModel

    SensorService --> PostgreSQL
    AlarmService --> PostgreSQL
    DashboardService --> PostgreSQL
    ReportService --> PostgreSQL

    SensorService --> Redis
    DashboardService --> Redis

    AlarmService --> NotificationService
    NotificationService --> Email
    NotificationService --> SMS

    SensorService --> Netbiter

    %% Styling
    classDef external fill:#f9f,stroke:#333,stroke-width:2px;
    classDef frontend fill:#bbf,stroke:#333,stroke-width:2px;
    classDef backend fill:#bfb,stroke:#333,stroke-width:2px;
    classDef service fill:#ffb,stroke:#333,stroke-width:2px;
    classDef model fill:#fbf,stroke:#333,stroke-width:2px;
    classDef database fill:#bfb,stroke:#333,stroke-width:2px;
    classDef cache fill:#bbf,stroke:#333,stroke-width:2px;

    class Netbiter,Email,SMS external;
    class Browser,React,SensorsAPI,UsersAPI,ReportsAPI frontend;
    class FastAPI,Router,SensorService,AlarmService,DashboardService,ReportService,NotificationService service;
    class SensorModel,AlarmModel,ReportModel,UserModel model;
    class PostgreSQL,Alembic database;
    class Redis cache;
```
