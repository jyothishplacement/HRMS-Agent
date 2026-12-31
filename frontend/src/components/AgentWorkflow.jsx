import { useState, useEffect } from "react";
import { getTicketWorkflow } from "../api";

const STEP_LABELS = {
  intake: "Intake",
  triage: "Triage Agent",
  employee_info: "Employee Info",
  orchestrate: "Orchestrator",
  route: "Route",
  policy_lookup: "Policy Agent",
  hr_resolution: "HR Resolution",
  payroll_lookup: "Payroll Agent",
  project_lookup: "Project Agent",
  analytics_run: "Analytics Agent",
  validate: "Quality Validation",
  synthesize: "Synthesize",
  approve: "Approval Gate",
  close: "Close",
  challenge: "Challenge",
  backup_escalation: "Backup Escalation",
};

const STEP_ICONS = {
  intake: "\u25B6",
  triage: "\u25C9",
  employee_info: "\u25CB",
  orchestrate: "\u2699",
  route: "\u2699",
  policy_lookup: "\u25A3",
  hr_resolution: "\u25A0",
  payroll_lookup: "\u25C6",
  project_lookup: "\u25B7",
  analytics_run: "\u25CF",
  validate: "\u2713",
  synthesize: "\u270E",
  approve: "\u25C8",
  close: "\u2714",
  challenge: "\u26A0",
  backup_escalation: "\u26A1",
};

const STATUS_CLS = {
  completed: "wf-status-completed",
  pending: "wf-status-pending",
  failed: "wf-status-failed",
  running: "wf-status-running",
};

function formatTs(iso) {
  if (!iso) return "\u2014";
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  return d.toLocaleString("en-IN", {
    day: "2-digit", month: "short", hour: "2-digit",
    minute: "2-digit", second: "2-digit",
    timeZone: "Asia/Kolkata", hour12: true,
  });
}

function MetricCard({ label, value, icon }) {
  return (
    <div className="wf-metric">
      <span className="wf-metric-icon">{icon}</span>
      <div>
        <div className="wf-metric-value">{value}</div>
        <div className="wf-metric-label">{label}</div>
      </div>
    </div>
  );
}

function PipelineNode({ step, isLast, expanded, onToggle }) {
  const key = (step.step || "").toLowerCase();
  const label = step.display || STEP_LABELS[key] || step.step || "Step";
  const icon = STEP_ICONS[key] || "\u25CF";
  const cls = STATUS_CLS[step.status] || "wf-status-completed";

  return (
    <div className={`wf-node ${cls} ${expanded ? "wf-node-expanded" : ""}`} onClick={onToggle}>
      <div className="wf-node-header">
        <span className="wf-node-icon">{icon}</span>
        <span className="wf-node-label">{label}</span>
        <span className={`wf-node-status ${cls}`}>{step.status}</span>
        <span className="wf-node-chevron">{expanded ? "\u25B2" : "\u25BC"}</span>
      </div>
      {expanded && (
        <div className="wf-node-body">
          <div className="wf-node-row"><span>Actor</span><span>{step.actor || "\u2014"}</span></div>
          <div className="wf-node-row"><span>Action</span><span>{step.action || "\u2014"}</span></div>
          <div className="wf-node-row"><span>Time</span><span>{formatTs(step.timestamp)}</span></div>
          {step.details && (
            <div className="wf-node-details">{step.details.length > 300 ? step.details.slice(0, 300) + "\u2026" : step.details}</div>
          )}
        </div>
      )}
      {!isLast && <div className="wf-connector" />}
    </div>
  );
}

function LLMCallCard({ call }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="wf-llm-card" onClick={() => setOpen(!open)}>
      <div className="wf-llm-header">
        <span className="wf-llm-model">{call.model || "unknown"}</span>
        <span className="wf-llm-agent">{call.agent}</span>
        <span className="wf-llm-tokens">{call.input_tokens + call.output_tokens} tok</span>
        {call.error && <span className="wf-llm-error">Error</span>}
      </div>
      {open && (
        <div className="wf-llm-body">
          <div className="wf-node-row"><span>Input tokens</span><span>{call.input_tokens}</span></div>
          <div className="wf-node-row"><span>Output tokens</span><span>{call.output_tokens}</span></div>
          <div className="wf-node-row"><span>Latency</span><span>{call.latency_ms}ms</span></div>
          <div className="wf-node-row"><span>Cost</span><span>${call.cost?.toFixed(6) || "0"}</span></div>
          <div className="wf-node-row"><span>Time</span><span>{formatTs(call.timestamp)}</span></div>
          {call.error && <div className="wf-node-details wf-error-text">{call.error}</div>}
        </div>
      )}
    </div>
  );
}

function ToolHookCard({ hook }) {
  const isBlock = (hook.action || "").includes("block");
  const isPre = hook.step === "PreToolUse";
  return (
    <div className={`wf-tool-card ${isBlock ? "wf-tool-blocked" : ""}`}>
      <div className="wf-tool-header">
        <span className={`wf-tool-type ${isPre ? "wf-tool-pre" : "wf-tool-post"}`}>{isPre ? "PRE" : "POST"}</span>
        <span className="wf-tool-action">{hook.action}</span>
        <span className="wf-tool-time">{formatTs(hook.timestamp)}</span>
      </div>
      {hook.details && hook.details !== "passed" && (
        <div className="wf-tool-details">{hook.details.length > 200 ? hook.details.slice(0, 200) + "\u2026" : hook.details}</div>
      )}
    </div>
  );
}

function TimelineEvent({ evt }) {
  const isLLM = evt.action === "llm_call";
  const isHook = evt.step === "PreToolUse" || evt.step === "PostToolUse";
  const isFail = (evt.action || "").toLowerCase().includes("fail");
  const dotCls = isFail ? "wf-dot-fail" : isLLM ? "wf-dot-llm" : isHook ? "wf-dot-hook" : "wf-dot-step";

  return (
    <div className="wf-tl-item">
      <div className={`wf-tl-dot ${dotCls}`} />
      <div className="wf-tl-content">
        <div className="wf-tl-top">
          <span className="wf-tl-step">{evt.step}</span>
          <span className="wf-tl-action">{evt.action}</span>
        </div>
        <div className="wf-tl-meta">
          <span>{evt.actor || "system"}</span>
          <span>{formatTs(evt.timestamp)}</span>
        </div>
      </div>
    </div>
  );
}

export default function AgentWorkflow({ caseId }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [expandedNode, setExpandedNode] = useState(null);
  const [activeTab, setActiveTab] = useState("pipeline");
  const [selectedRun, setSelectedRun] = useState("");

  const loadData = () => {
    if (!caseId) return;
    setLoading(true);
    setError(null);
    getTicketWorkflow(caseId)
      .then((res) => {
        console.log("[AgentWorkflow] Loaded:", caseId, "steps:", res.workflow_steps?.length, "events:", res.events?.length);
        setData(res);
        if (res.runs?.length && !selectedRun) setSelectedRun(res.runs[res.runs.length - 1]);
      })
      .catch((e) => {
        console.error("[AgentWorkflow] Error loading:", caseId, e.message);
        setError(e.message);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => { loadData(); }, [caseId]);

  useEffect(() => {
    if (!data || !caseId) return;
    const hasWorkflow = data.workflow_steps && data.workflow_steps.length > 0;
    if (hasWorkflow) return;
    const interval = setInterval(() => {
      getTicketWorkflow(caseId)
        .then((res) => {
          setData(res);
          if (res.runs?.length && !selectedRun) setSelectedRun(res.runs[res.runs.length - 1]);
          if (res.workflow_steps && res.workflow_steps.length > 0) clearInterval(interval);
        })
        .catch(() => {});
    }, 5000);
    return () => clearInterval(interval);
  }, [data, caseId]);

  if (loading && !data) return <div className="wf-loading"><span className="spinner" /> Loading workflow data...</div>;
  if (error && !data) return <div className="wf-error-box">Could not load workflow: {error}</div>;
  if (!data) return null;

  const m = data.metrics;
  const noData = !data.workflow_steps || data.workflow_steps.length === 0;
  const filteredEvents = selectedRun
    ? data.events.filter((e) => e.run_id === selectedRun || e.run_id === "notification" || e.run_id === "governance")
    : data.events;
  const filteredLLM = selectedRun
    ? data.llm_calls.filter((c) => {
        const matchEvt = data.events.find((e) => e.run_id === selectedRun && e.step === c.agent);
        return matchEvt || !selectedRun;
      })
    : data.llm_calls;

  return (
    <div className="wf-container">
      <div className="wf-section-title">
        <span>{"\u2699"} Agent Workflow</span>
        <div style={{ display: "flex", gap: "0.4rem", alignItems: "center" }}>
          <button className="btn btn-sm btn-ghost" onClick={loadData} disabled={loading} title="Refresh">
            {loading ? "\u23F3" : "\u21BB"}
          </button>
          {data.runs.length > 1 && (
            <select
              className="wf-run-select"
              value={selectedRun}
              onChange={(e) => setSelectedRun(e.target.value)}
            >
            {data.runs.map((r, i) => (
              <option key={r} value={r}>Run {i + 1}: {r.slice(0, 8)}</option>
            ))}
          </select>
          )}
        </div>
      </div>

      {/* Metrics */}
      <div className="wf-metrics-row">
        <MetricCard icon={"\u2699"} label="Agents" value={noData ? "\u2014" : m.agents_involved} />
        <MetricCard icon={"\u23F1"} label="Duration" value={noData ? "\u2014" : m.total_execution_ms ? `${(m.total_execution_ms / 1000).toFixed(1)}s` : "\u2014"} />
        <MetricCard icon={"\u25CF"} label="LLM Calls" value={noData ? "\u2014" : m.llm_calls} />
        <MetricCard icon={"\u25A0"} label="Tokens" value={noData ? "\u2014" : m.total_tokens ? m.total_tokens.toLocaleString() : "0"} />
        <MetricCard icon={"\u25C6"} label="Tools" value={noData ? "\u2014" : m.tools_executed} />
        <MetricCard icon={"\u26A0"} label="Failed" value={noData ? "\u2014" : m.failed_steps} />
        <MetricCard icon={"$"} label="AI Cost" value={noData ? "\u2014" : m.estimated_cost ? `$${m.estimated_cost.toFixed(4)}` : "$0"} />
      </div>

      {/* Tab switcher */}
      <div className="wf-tabs">
        {["pipeline", "llm", "tools", "timeline"].map((t) => (
          <button
            key={t}
            className={`wf-tab ${activeTab === t ? "wf-tab-active" : ""}`}
            onClick={() => setActiveTab(t)}
          >
            {t === "pipeline" ? "Pipeline" : t === "llm" ? `LLM (${data.llm_calls.length})` : t === "tools" ? `Tools (${data.tool_hooks.length})` : `Timeline (${filteredEvents.length})`}
          </button>
        ))}
      </div>

      {/* Pipeline */}
      {activeTab === "pipeline" && (
        <div className="wf-pipeline">
          {data.workflow_steps.length === 0 ? (
            <div className="wf-empty">
              {data.ticket?.status === "open" ? (
                <><span className="spinner" /> Agents are processing this ticket... Click <strong>{"\u21BB"}</strong> to refresh.</>
              ) : (
                "No workflow steps recorded for this ticket."
              )}
            </div>
          ) : (
            data.workflow_steps.map((step, i) => (
              <PipelineNode
                key={`${step.step}-${i}`}
                step={step}
                isLast={i === data.workflow_steps.length - 1}
                expanded={expandedNode === i}
                onToggle={() => setExpandedNode(expandedNode === i ? null : i)}
              />
            ))
          )}
        </div>
      )}

      {/* LLM Calls */}
      {activeTab === "llm" && (
        <div className="wf-llm-list">
          {filteredLLM.length === 0 ? (
            <div className="wf-empty">No LLM invocations recorded for this ticket.</div>
          ) : (
            filteredLLM.map((c, i) => <LLMCallCard key={i} call={c} />)
          )}
        </div>
      )}

      {/* Tool Hooks */}
      {activeTab === "tools" && (
        <div className="wf-tool-list">
          {data.tool_hooks.length === 0 ? (
            <div className="wf-empty">No tool hook events recorded.</div>
          ) : (
            data.tool_hooks.map((h, i) => <ToolHookCard key={i} hook={h} />)
          )}
        </div>
      )}

      {/* Timeline */}
      {activeTab === "timeline" && (
        <div className="wf-timeline">
          {filteredEvents.length === 0 ? (
            <div className="wf-empty">No events recorded.</div>
          ) : (
            filteredEvents.map((e, i) => <TimelineEvent key={i} evt={e} />)
          )}
        </div>
      )}
    </div>
  );
}
