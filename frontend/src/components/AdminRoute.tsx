import * as React from "react";
import { JSX } from "react";
import { Navigate } from "react-router-dom";

const AdminRoute: React.FC<{ children: JSX.Element }> = ({ children }) => {
  const role = localStorage.getItem("user_role");
  return role === "administrador" ? children : <Navigate to="/dashboards" />;
};

export default AdminRoute;
