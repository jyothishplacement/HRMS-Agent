import React, { createContext, useContext, useState, useCallback } from "react";
import { signin, signup as apiSignup, signout, setAuthToken } from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(null);
  const [employeeId, setEmployeeId] = useState(null);
  const [role, setRole] = useState("employee");
  const [employeeName, setEmployeeName] = useState("");
  const [loginError, setLoginError] = useState(null);

  const login = useCallback(async (empId, password) => {
    setLoginError(null);
    try {
      const res = await signin(empId, password);
      setToken(res.token);
      setAuthToken(res.token);
      setEmployeeId(res.employee_id);
      setRole(res.role);
      setEmployeeName(res.name || res.employee_id);
    } catch (err) {
      setToken(null);
      setAuthToken(null);
      setEmployeeId(null);
      setEmployeeName("");
      const msg = err.message || String(err);
      if (msg.includes("404")) {
        setLoginError("Employee not found. Please check your Employee ID.");
      } else if (msg.includes("401")) {
        setLoginError("Invalid password. Please try again.");
      } else {
        setLoginError(`Login failed: ${msg}`);
      }
    }
  }, []);

  const logout = useCallback(() => {
    if (token) {
      signout(token).catch(() => {});
    }
    setToken(null);
    setAuthToken(null);
    setEmployeeId(null);
    setRole("employee");
    setEmployeeName("");
    setLoginError(null);
  }, [token]);

  const register = useCallback(async (data) => {
    setLoginError(null);
    try {
      const res = await apiSignup(data);
      setToken(res.token);
      setAuthToken(res.token);
      setEmployeeId(res.employee_id);
      setRole(res.role);
      setEmployeeName(res.name || res.employee_id);
      return null;
    } catch (err) {
      const msg = err.message || String(err);
      if (msg.includes("409")) {
        setLoginError("This Employee ID is already taken. Choose a different one.");
      } else if (msg.includes("400")) {
        setLoginError(msg.split(": ").pop());
      } else if (msg.includes("404")) {
        setLoginError("Manager ID not found. Please check and try again.");
      } else {
        setLoginError(`Signup failed: ${msg}`);
      }
      return msg;
    }
  }, []);

  const clearError = useCallback(() => setLoginError(null), []);

  return (
    <AuthContext.Provider
      value={{ token, employeeId, role, employeeName, isLoggedIn: !!token, login, register, logout, loginError, clearError }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
