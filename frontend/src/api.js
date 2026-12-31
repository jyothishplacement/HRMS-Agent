const PROD_BACKEND = "https://hiredesk-backend-6qdv.onrender.com";
const _isLocal = typeof window !== "undefined" && (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1");
const BASE = (import.meta.env.VITE_API_URL || (_isLocal ? "" : PROD_BACKEND)) + "/mcp";

let authToken = null;

export function setAuthToken(token) {
  authToken = token;
}

async function request(path, opts = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...opts.headers,
  };
  if (authToken) {
    headers["X-MCP-Token"] = authToken;
  }
  const timeout = opts.timeout || 90000;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const res = await fetch(`${BASE}${path}`, { ...opts, headers, signal: controller.signal });
    clearTimeout(timer);
    if (!res.ok) {
      const body = await res.text();
      throw new Error(`${res.status}: ${body}`);
    }
    return res.json();
  } catch (err) {
    clearTimeout(timer);
    if (err.name === "AbortError") {
      throw new Error("Request timeout — the server is taking too long to respond.");
    }
    throw err;
  }
}

// Auth
export async function signin(employeeId, password = "") {
  return request(`/signin?employee_id=${encodeURIComponent(employeeId)}&password=${encodeURIComponent(password)}`, {
    method: "POST",
  });
}

export async function signup({ employeeId, password, name, department, country, managerId }) {
  const q = new URLSearchParams({
    employee_id: employeeId,
    password,
    name,
    department: department || "General",
    country: country || "US",
  });
  if (managerId) q.set("manager_id", managerId);
  return request(`/signup?${q}`, { method: "POST" });
}

export async function signout(token) {
  await request(`/signout?token=${encodeURIComponent(token)}`, {
    method: "POST",
  });
}

// Cases
export async function searchCases(params = {}) {
  const query = new URLSearchParams();
  if (params.q) query.set("q", params.q);
  if (params.category) query.set("category", params.category);
  if (params.priority) query.set("priority", params.priority);
  if (params.status) query.set("status", params.status);
  if (params.employee) query.set("employee", params.employee);
  return request(`/tools/search?${query}`, { method: "POST" });
}

export async function createCase(data) {
  const query = new URLSearchParams({
    employee_id: data.employee_id,
    category: data.category,
    priority: data.priority,
    channel: data.channel,
    subject: data.subject,
  });
  if (data.description) query.set("description", data.description);
  return request(`/tools/case_create?${query}`, { method: "POST" });
}

export async function updateCase(data) {
  const query = new URLSearchParams({
    case_id: data.case_id,
    action: data.action,
  });
  if (data.value) query.set("value", data.value);
  if (data.approved_by) query.set("approved_by", data.approved_by);
  return request(`/tools/case_update?${query}`, { method: "POST" });
}

export async function approveCase(caseId, reason) {
  return updateCase({ case_id: caseId, action: "approve", value: reason || "" });
}

export async function rejectCase(caseId, reason) {
  return updateCase({ case_id: caseId, action: "reject", value: reason || "" });
}

export async function sendBackCase(caseId, reason) {
  return updateCase({ case_id: caseId, action: "send_back", value: reason || "" });
}

export async function challengeCase(caseId, reason) {
  const q = new URLSearchParams({ case_id: caseId, reason });
  return request(`/governance/challenge?${q}`, { method: "POST" });
}

export async function getApprovals(caseId) {
  return request(`/tools/approvals/${encodeURIComponent(caseId)}`);
}

export async function getCase(caseId) {
  return request(`/tools/case_get/${caseId}`);
}

// Policies
export async function searchPolicies(params) {
  const q = new URLSearchParams({ query: params.query });
  if (params.category) q.set("category", params.category);
  if (params.country) q.set("country", params.country);
  return request(`/tools/policy_search?${q}`, { method: "POST" });
}

// Leave
export async function getLeaveBalance(employeeId, leaveType) {
  const q = new URLSearchParams({ employee_id: employeeId });
  if (leaveType) q.set("leave_type", leaveType);
  return request(`/tools/leave_balance?${q}`, { method: "POST" });
}

// Payroll
export async function getPayroll(employeeId, infoType) {
  const q = new URLSearchParams({
    employee_id: employeeId,
    info_type: infoType,
  });
  return request(`/tools/payroll_lookup?${q}`, { method: "POST" });
}

// Workflow
export async function runWorkflow(caseId) {
  return request(`/tools/run_workflow?case_id=${encodeURIComponent(caseId)}`, {
    method: "POST",
  });
}

// Telemetry
export async function getAuditLogs(limit = 200) {
  return request(`/telemetry/audit_logs?limit=${limit}`);
}

export async function getTicketWorkflow(caseId) {
  return request(`/telemetry/ticket_workflow/${encodeURIComponent(caseId)}`);
}

export async function getCacheStats() {
  return request(`/telemetry/cache_stats`);
}

export async function getNotifications(employeeId) {
  return request(`/telemetry/notifications?employee_id=${encodeURIComponent(employeeId || "")}`);
}

export async function getAlerts(unacknowledgedOnly = true) {
  return request(`/governance/alerts?unacknowledged_only=${unacknowledgedOnly}`);
}

export async function getEmployees() {
  return request(`/telemetry/employees`);
}

export async function getTasks() {
  return request(`/telemetry/tasks`);
}

export async function getProjects() {
  return request(`/telemetry/projects`);
}

// Chat Bot
export async function botChat(message, employeeId, role) {
  const q = new URLSearchParams({ message, employee_id: employeeId, role });
  return request(`/bot/chat?${q}`, { method: "POST" });
}

export async function botSuggestions(employeeId) {
  return request(`/bot/suggestions?employee_id=${encodeURIComponent(employeeId)}`);
}

// Export helper
export function exportCSV(data, filename) {
  if (!data || data.length === 0) return;
  const headers = Object.keys(data[0]);
  const rows = data.map(r => headers.map(h => JSON.stringify(r[h] ?? "")).join(","));
  const csv = [headers.join(","), ...rows].join("\n");
  const blob = new Blob([csv], { type: "text/csv" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename; a.click();
  URL.revokeObjectURL(url);
}
