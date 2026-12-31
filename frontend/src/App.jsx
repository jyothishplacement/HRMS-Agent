import { useState, useEffect, useCallback } from "react";
import { useAuth } from "./context/AuthContext";
import { searchCases } from "./api";

function HireDeskLogo({ size = 32, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="2" y="6" width="44" height="32" rx="4" stroke={color} strokeWidth="2.5" fill="none" />
      <rect x="8" y="38" width="32" height="4" rx="2" fill={color} opacity="0.3" />
      <line x1="14" y1="16" x2="14" y2="28" stroke={color} strokeWidth="2.5" strokeLinecap="round" />
      <line x1="14" y1="22" x2="24" y2="22" stroke={color} strokeWidth="2.5" strokeLinecap="round" />
      <line x1="24" y1="16" x2="24" y2="28" stroke={color} strokeWidth="2.5" strokeLinecap="round" />
      <circle cx="34" cy="18" r="3" stroke={color} strokeWidth="2" fill="none" />
      <path d="M28 28 C28 24 34 23 34 23 C34 23 40 24 40 28" stroke={color} strokeWidth="2" strokeLinecap="round" fill="none" />
    </svg>
  );
}
import TicketTab from "./components/TicketTab";
import AgentTab from "./components/AgentTab";
import TelemetryTab from "./components/TelemetryTab";
import ChatBot from "./components/ChatBot";
import EmployeeTab from "./components/EmployeeTab";
import ProjectTab from "./components/ProjectTab";
import AssignedTab from "./components/AssignedTab";
import TaskTab from "./components/TaskTab";
import DateTab from "./components/DateTab";
import StatusTab from "./components/StatusTab";
import AgentActivityTab from "./components/AgentActivityTab";
import SearchTab from "./components/SearchTab";

const ROLE_NAV = {
  employee: [
    { key: "dashboard", label: "Dashboard" },
    { key: "tickets",   label: "Tickets" },
    { key: "chat",      label: "Chat" },
  ],
  manager: [
    { key: "dashboard", label: "Dashboard" },
    { key: "tickets",   label: "Tickets" },
    { key: "chat",      label: "Chat" },
    { key: "agent",     label: "Agents" },
  ],
  hr_officer: [
    { key: "dashboard", label: "Dashboard" },
    { key: "tickets",   label: "Tickets" },
    { key: "chat",      label: "Chat" },
    { key: "agent",     label: "Agents" },
    { key: "telemetry", label: "Telemetry" },
  ],
  payroll_officer: [
    { key: "dashboard", label: "Dashboard" },
    { key: "tickets",   label: "Tickets" },
    { key: "chat",      label: "Chat" },
    { key: "agent",     label: "Agents" },
  ],
  admin: [
    { key: "dashboard", label: "Dashboard" },
    { key: "tickets",   label: "Tickets" },
    { key: "chat",      label: "Chat" },
    { key: "employee",  label: "Employee" },
    { key: "project",   label: "Project" },
    { key: "assigned",  label: "Assigned User" },
    { key: "task",      label: "Task" },
    { key: "date",      label: "Date" },
    { key: "status",    label: "Status & Priority" },
    { key: "agentAct",  label: "Agent Activity" },
    { key: "search",    label: "Search" },
  ],
};

function AuthPage() {
  const { login, register, loginError, clearError } = useAuth();
  const [mode, setMode] = useState("login");
  const [loading, setLoading] = useState(false);

  // Login fields
  const [empId, setEmpId] = useState("");
  const [password, setPassword] = useState("");

  // Signup fields
  const [signupId, setSignupId] = useState("");
  const [signupName, setSignupName] = useState("");
  const [signupPassword, setSignupPassword] = useState("");
  const [signupConfirm, setSignupConfirm] = useState("");
  const [signupDept, setSignupDept] = useState("Engineering");
  const [signupCountry, setSignupCountry] = useState("US");
  const [signupManager, setSignupManager] = useState("");
  const [localError, setLocalError] = useState("");

  const switchMode = (m) => {
    setMode(m);
    clearError();
    setLocalError("");
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!empId.trim() || !password) return;
    setLoading(true);
    await login(empId.trim(), password);
    setLoading(false);
  };

  const handleSignup = async (e) => {
    e.preventDefault();
    setLocalError("");
    if (!signupId.trim() || !signupName.trim() || !signupPassword) {
      setLocalError("Employee ID, full name, and password are required.");
      return;
    }
    if (signupPassword.length < 4) {
      setLocalError("Password must be at least 4 characters.");
      return;
    }
    if (signupPassword !== signupConfirm) {
      setLocalError("Passwords do not match.");
      return;
    }
    setLoading(true);
    await register({
      employeeId: signupId.trim(),
      password: signupPassword,
      name: signupName.trim(),
      department: signupDept,
      country: signupCountry,
      managerId: signupManager.trim() || undefined,
    });
    setLoading(false);
  };

  const errorMsg = localError || loginError;

  return (
    <div className="login-overlay">
      <div className="login-card">
        <div style={{ textAlign: "center", marginBottom: "0.5rem" }}>
          <HireDeskLogo size={44} color="var(--primary)" />
        </div>
        <h2 style={{ textAlign: "center", margin: "0 0 0.25rem" }}>HireDesk</h2>
        <p style={{ color: "var(--text-muted)", margin: "0 0 1rem", fontSize: "0.9rem", textAlign: "center" }}>
          AI-Powered HR Management
        </p>

        <div style={{ display: "flex", gap: 0, marginBottom: "1.2rem", borderBottom: "2px solid var(--border)" }}>
          <button
            onClick={() => switchMode("login")}
            style={{
              flex: 1, padding: "0.5rem", border: "none", cursor: "pointer",
              background: mode === "login" ? "var(--primary)" : "transparent",
              color: mode === "login" ? "#fff" : "var(--text-muted)",
              fontWeight: 600, fontSize: "0.9rem", borderRadius: "6px 6px 0 0",
            }}
          >Sign In</button>
          <button
            onClick={() => switchMode("signup")}
            style={{
              flex: 1, padding: "0.5rem", border: "none", cursor: "pointer",
              background: mode === "signup" ? "var(--primary)" : "transparent",
              color: mode === "signup" ? "#fff" : "var(--text-muted)",
              fontWeight: 600, fontSize: "0.9rem", borderRadius: "6px 6px 0 0",
            }}
          >Sign Up</button>
        </div>

        {errorMsg && <div className="login-error">{errorMsg}</div>}

        {mode === "login" ? (
          <form onSubmit={handleLogin}>
            <div className="form-group">
              <label>Employee ID</label>
              <input
                type="text"
                value={empId}
                onChange={(e) => { setEmpId(e.target.value); clearError(); setLocalError(""); }}
                placeholder="e.g. E001, M001, admin"
                autoFocus
              />
            </div>
            <div className="form-group">
              <label>Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => { setPassword(e.target.value); clearError(); setLocalError(""); }}
                placeholder="Enter your password"
              />
            </div>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading || !empId.trim() || !password}
              style={{ width: "100%", marginTop: 10 }}
            >
              {loading ? "Signing in..." : "Sign In"}
            </button>

            <div style={{
              marginTop: "1.2rem", padding: "0.75rem",
              background: "var(--bg-secondary, #f4f6f8)", borderRadius: 8,
              border: "1px solid var(--border, #e2e8f0)",
            }}>
              <div style={{ fontSize: "0.72rem", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.5px", marginBottom: "0.5rem" }}>
                Demo Credentials (click to auto-fill)
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                {[
                  { id: "E001", pw: "e001", label: "Employee", desc: "Alice Johnson" },
                  { id: "M001", pw: "m001", label: "Manager", desc: "Frank Miller" },
                  { id: "E003", pw: "e003", label: "HR Officer", desc: "Carol Davis" },
                  { id: "PAY001", pw: "pay001", label: "Payroll", desc: "James Wright" },
                  { id: "admin", pw: "admin123", label: "Admin", desc: "System Admin" },
                ].map((cred) => (
                  <button
                    key={cred.id}
                    type="button"
                    onClick={() => { setEmpId(cred.id); setPassword(cred.pw); clearError(); setLocalError(""); }}
                    style={{
                      display: "flex", alignItems: "center", justifyContent: "space-between",
                      padding: "0.4rem 0.6rem", border: "1px solid var(--border, #e2e8f0)",
                      borderRadius: 6, background: "#fff", cursor: "pointer",
                      fontSize: "0.78rem", color: "var(--text, #1a1a2e)",
                      transition: "background 150ms",
                    }}
                    onMouseEnter={(e) => e.currentTarget.style.background = "var(--primary-light, #e8f4fd)"}
                    onMouseLeave={(e) => e.currentTarget.style.background = "#fff"}
                  >
                    <span style={{ fontWeight: 600 }}>{cred.id}</span>
                    <span style={{ color: "var(--text-muted)", fontSize: "0.72rem" }}>{cred.desc} ({cred.label})</span>
                  </button>
                ))}
              </div>
            </div>

          </form>
        ) : (
          <form onSubmit={handleSignup}>
            <div className="form-group">
              <label>Employee ID</label>
              <input
                type="text"
                value={signupId}
                onChange={(e) => { setSignupId(e.target.value); clearError(); setLocalError(""); }}
                placeholder="e.g. E006, ENG001"
              />
            </div>
            <div className="form-group">
              <label>Full Name</label>
              <input
                type="text"
                value={signupName}
                onChange={(e) => setSignupName(e.target.value)}
                placeholder="e.g. John Doe"
              />
            </div>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Department</label>
                <select value={signupDept} onChange={(e) => setSignupDept(e.target.value)}>
                  <option value="Engineering">Engineering</option>
                  <option value="HR">HR</option>
                  <option value="Finance">Finance</option>
                  <option value="IT">IT</option>
                  <option value="Operations">Operations</option>
                  <option value="Marketing">Marketing</option>
                </select>
              </div>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Country</label>
                <select value={signupCountry} onChange={(e) => setSignupCountry(e.target.value)}>
                  <option value="US">US</option>
                  <option value="UK">UK</option>
                  <option value="India">India</option>
                </select>
              </div>
            </div>
            <div className="form-group">
              <label>Manager ID <span style={{ color: "var(--text-muted)", fontWeight: 400 }}>(optional)</span></label>
              <input
                type="text"
                value={signupManager}
                onChange={(e) => setSignupManager(e.target.value)}
                placeholder="e.g. M001"
              />
            </div>
            <div className="form-group">
              <label>Password</label>
              <input
                type="password"
                value={signupPassword}
                onChange={(e) => { setSignupPassword(e.target.value); setLocalError(""); }}
                placeholder="Min 4 characters"
              />
            </div>
            <div className="form-group">
              <label>Confirm Password</label>
              <input
                type="password"
                value={signupConfirm}
                onChange={(e) => { setSignupConfirm(e.target.value); setLocalError(""); }}
                placeholder="Re-enter password"
              />
            </div>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading || !signupId.trim() || !signupName.trim() || !signupPassword}
              style={{ width: "100%", marginTop: 10 }}
            >
              {loading ? "Creating account..." : "Create Account"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}

function Dashboard({ onNavigate }) {
  const { role, employeeId } = useAuth();
  const [tickets, setTickets] = useState([]);
  const isAdmin = ["hr_officer", "admin", "payroll_officer", "manager"].includes(role);

  const load = useCallback(async () => {
    try {
      const res = await searchCases({});
      setTickets(res.results || []);
    } catch { /* empty */ }
  }, []);
  useEffect(() => { load(); }, [load]);

  const now = new Date();
  const myTickets = tickets.filter((t) => t.employee_id === employeeId);
  const open = tickets.filter((t) => t.status === "open").length;
  const pending = tickets.filter((t) => t.status === "pending").length;
  const closed = tickets.filter((t) => t.status === "closed").length;
  const overdue = tickets.filter((t) => t.due_date && new Date(t.due_date) < now && t.status !== "closed" && t.status !== "approved").length;

  const displayTickets = isAdmin ? tickets : myTickets;

  return (
    <div>
      <div className="metrics-row">
        <div className="stat-card" onClick={() => onNavigate("tickets")} style={{cursor: "pointer"}}>
          <div className="stat-value">{displayTickets.length}</div>
          <div className="stat-label">{isAdmin ? "All tickets" : "My tickets"}</div>
        </div>
        <div className="stat-card stat-card--open">
          <div className="stat-value">{open}</div>
          <div className="stat-label">Open</div>
        </div>
        <div className="stat-card stat-card--pending" onClick={() => onNavigate("tickets")} style={{cursor: "pointer"}}>
          <div className="stat-value">{pending}</div>
          <div className="stat-label">Pending approval</div>
        </div>
        <div className="stat-card stat-card--closed">
          <div className="stat-value">{closed}</div>
          <div className="stat-label">Closed</div>
        </div>
        {overdue > 0 && (
          <div className="stat-card stat-card--urgent">
            <div className="stat-value">{overdue}</div>
            <div className="stat-label">Overdue</div>
          </div>
        )}
      </div>

      <div className="filter-section" style={{ marginBottom: "1rem" }}>
        <h3 style={{ marginBottom: "0.5rem" }}>Recent tickets</h3>
        {displayTickets.length === 0 ? (
          <p className="empty-state">No tickets yet.</p>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th><th>Subject</th><th>Category</th><th>Priority</th><th>Status</th>
                {isAdmin && <th>Employee</th>}
              </tr>
            </thead>
            <tbody>
              {displayTickets.slice(0, 10).map((t) => (
                <tr key={t.case_id}>
                  <td style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{t.case_id}</td>
                  <td>{t.subject}</td>
                  <td>{t.category.replace(/_/g, " ")}</td>
                  <td><span className={`badge badge-${t.priority}`}>{t.priority}</span></td>
                  <td><span className={`badge badge-${t.status}`}>{t.status}</span></td>
                  {isAdmin && <td style={{ fontSize: "0.78rem" }}>{t.employee_id}</td>}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
        <button className="btn btn-primary" onClick={() => onNavigate("tickets")}>New ticket</button>
        <button className="btn" onClick={() => onNavigate("chat")}>Chat</button>
        {pending > 0 && isAdmin && (
          <button className="btn" onClick={() => onNavigate("tickets")}>
            {pending} pending
          </button>
        )}
        {isAdmin && <button className="btn" onClick={() => onNavigate("agent")}>Agents</button>}
      </div>
    </div>
  );
}

function ChatPage() {
  return (
    <div style={{ maxWidth: 700, margin: "0 auto" }}>
      <ChatBot embedded />
    </div>
  );
}

export default function App() {
  const { isLoggedIn, employeeId, role, employeeName, logout } = useAuth();
  const [page, setPage] = useState("chat");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  if (!isLoggedIn) return <AuthPage />;

  const navItems = ROLE_NAV[role] || ROLE_NAV.employee;
  const current = navItems.find((n) => n.key === page) || navItems[0];

  const navigate = (key) => {
    setPage(key);
    setSidebarOpen(false);
  };

  return (
    <div className="app-layout">
      {/* Mobile header with hamburger */}
      <div className="mobile-header">
        <h1>
          <HireDeskLogo size={22} color="#e8603c" />
          {current.label}
        </h1>
        <button className="hamburger-btn" onClick={() => setSidebarOpen(!sidebarOpen)} aria-label="Toggle menu">
          {sidebarOpen ? "\u2715" : "\u2630"}
        </button>
      </div>

      {/* Overlay for mobile sidebar */}
      <div
        className={"sidebar-overlay" + (sidebarOpen ? " open" : "")}
        onClick={() => setSidebarOpen(false)}
      />

      <aside className={"sidebar" + (sidebarOpen ? " sidebar-open" : "")}>
        <div className="sidebar-logo">
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <HireDeskLogo size={28} color="#e8603c" />
            <h1>HireDesk</h1>
          </div>
          <div className="sidebar-subtitle">HR Ticket Management</div>
        </div>

        <nav className="sidebar-nav">
          {navItems.map((item) => (
            <button
              key={item.key}
              className={"nav-item" + (page === item.key ? " active" : "")}
              onClick={() => navigate(item.key)}
            >
              <span className="nav-label">{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <div className="sidebar-user-id">{employeeName || employeeId}</div>
            <div className="sidebar-user-role">{role.replace(/_/g, " ")}</div>
          </div>
          <button className="sidebar-logout" onClick={logout}>Log out</button>
        </div>
      </aside>

      <main className="main-content">
        <div className="content-header">
          <h2>{current.label}</h2>
        </div>

        <div style={{ padding: "2rem" }}>
          {page === "dashboard" && <Dashboard onNavigate={navigate} />}
          {page === "tickets"   && <TicketTab />}
          {page === "chat"      && <ChatPage />}
          {page === "agent"     && <AgentTab />}
          {page === "telemetry" && <TelemetryTab />}
          {page === "employee"  && <EmployeeTab />}
          {page === "project"   && <ProjectTab />}
          {page === "assigned"  && <AssignedTab />}
          {page === "task"      && <TaskTab />}
          {page === "date"      && <DateTab />}
          {page === "status"    && <StatusTab />}
          {page === "agentAct"  && <AgentActivityTab />}
          {page === "search"    && <SearchTab />}
        </div>
      </main>
    </div>
  );
}