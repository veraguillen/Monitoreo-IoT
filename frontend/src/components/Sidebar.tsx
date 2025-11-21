import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Home,
  Activity,
  Clock,
  AlertTriangle,
  FileText,
  Clipboard,
  Users,
  Shield,
  UploadCloud,
  CheckSquare,
  Radar,
  Brain,
} from 'lucide-react';
import nojaLogo from '../assets/noja.png';

const Sidebar: React.FC = () => {
  const userRole = localStorage.getItem('user_role');

  return (
    <div className="group relative">
      <aside className="bg-white border-r border-gray-200 h-screen transition-all duration-300 w-16 group-hover:w-64 overflow-hidden">
        <div className="p-4">
          <div className="hidden group-hover:block">
            <img src={nojaLogo} alt="Noja Logo" className="h-8" />
          </div>
        </div>
        <nav>
          <ul className="space-y-2">
            <li>
              <NavLink
                to="/dashboard"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <Home className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                  Dashboard
                </span>
              </NavLink>
            </li>
            <li>
              <NavLink
                to="/real-time"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <Activity className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                  Datos en Tiempo Real
                </span>
              </NavLink>
            </li>
            <li>
              <NavLink
                to="/historical"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <Clock className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                  Histórico de Datos
                </span>
              </NavLink>
            </li>

            <li>
              <NavLink
                to="/anomalies"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <Radar className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                Monitor de Anomalías
                </span>
              </NavLink>
            </li>

            <li>
              <NavLink
                to="/explanation"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <Brain className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                Monitor IA
                </span>
              </NavLink>
            </li>


            
            <li>
              <NavLink
                to="/alarms"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <AlertTriangle className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                  Configuración de Alarmas
                </span>
              </NavLink>
            </li>
            <li>
              <NavLink
                to="/reports"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <FileText className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">Reportes</span>
              </NavLink>
            </li>
            {userRole === 'administrador' && (
            <li>
              <NavLink
                to="/audit"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <Clipboard className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                  Auditoría
                </span>
              </NavLink>
            </li>
            )}
            {/* Only render the User Management link if the user is an administrator */}
            {userRole === 'administrador' && (
              <li>
                <NavLink
                  to="/users"
                  className={({ isActive }) =>
                    `flex items-center px-4 py-2 transition-colors duration-200 ${
                      isActive
                        ? 'bg-blue-500 text-white'
                        : 'text-gray-700 hover:bg-gray-100'
                    }`
                  }
                >
                  <Users className="h-6 w-6" />
                  <span className="ml-2 hidden group-hover:inline">
                    Gestión de Usuarios
                  </span>
                </NavLink>
              </li>
            )}
            <li>
              <NavLink
                to="/security"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <Shield className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                  Seguridad
                </span>
              </NavLink>
            </li>
            <li>
              <NavLink
                to="/offline"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <UploadCloud className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                  Operación Offline
                </span>
              </NavLink>
            </li>
            <li>
              <NavLink
                to="/compliance"
                className={({ isActive }) =>
                  `flex items-center px-4 py-2 transition-colors duration-200 ${
                    isActive
                      ? 'bg-blue-500 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                <CheckSquare className="h-6 w-6" />
                <span className="ml-2 hidden group-hover:inline">
                  Cumplimiento Regulatorio
                </span>
              </NavLink>
            </li>
          </ul>
        </nav>
      </aside>
    </div>
  );
};

export default Sidebar;