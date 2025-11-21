import React, { JSX } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Login from './screens/Login';
import Register from './screens/Register';
import Dashboard from './screens/Dashboard';
import RealTimeData from './screens/RealTimeData';
import HistoricalData from './screens/HistoricalData';
import AlarmConfiguration from './screens/AlarmConfiguration';
import Reports from './screens/Reports';
import AuditTrail from './screens/AuditTrails';
import UserManagement from './screens/UserManagement';
import Security from './screens/Security';
import OfflineOperation from './screens/OfflineOperation';
import RegulatoryCompliance from './screens/RegulatoryCompliance';
import PrivateLayout from './components/PrivateLayout';
import AdminRoute from './components/AdminRoute';
import AnomalyDashboard from './screens/AnomalyDasboard';
import ExplanationDashboard from './screens/ExplanationDashboard';

const PrivateRoute = ({ children }: { children: JSX.Element }) => {
  const token = localStorage.getItem('access_token');
  return token ? children : <Navigate to="/login" />;
};

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Protected routes */}
        <Route
          path="/"
          element={
            <PrivateRoute>
              <PrivateLayout />
            </PrivateRoute>
          }
        >
          <Route index element={<Navigate to="/dashboard" />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="real-time" element={<RealTimeData />} />
          <Route path="historical" element={<HistoricalData />} />
          <Route path="alarms" element={<AlarmConfiguration />} />
          <Route path="reports" element={<Reports />} />
          
          <Route path="audit" element={
            <AdminRoute>
            <AuditTrail />
            </AdminRoute>
          } />
          <Route
            path="users"
            element={
              <AdminRoute>
                <UserManagement />
              </AdminRoute>
            }
          />
          <Route path="security" element={<Security />} />
          <Route path="offline" element={<OfflineOperation />} />
          <Route path="compliance" element={<RegulatoryCompliance />} />

          <Route path="*" element={<Navigate to="/dashboard" />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
};

export default App;
