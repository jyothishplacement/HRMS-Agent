import { useState, useEffect, useCallback } from "react";
import {
  searchCases, createCase, runWorkflow, updateCase,
  approveCase, rejectCase, sendBackCase, challengeCase, getApprovals,
  getEmployees,
} from "../api";
import { useAuth } from "../context/AuthContext";
import { SLAIndicator } from "./FilterToolbar";
import AgentWorkflow from "./AgentWorkflow";

const CATEGORIES = [
  "salary", "leave", "policy", "joining", "leaving",
  "access", "policy_question", "workplace_concern",
];
const PRIORITIES = ["low", "medium", "high", "urgent"];
const CHANNELS = ["chat", "web", "email"];

function formatDate(iso) {
  if (!iso) return "\u2014";
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  return d.toLocaleString("en-IN", {
    day: "2-digit", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit",
    timeZone: "Asia/Kolkata",
    hour12: true,
  });
}

function Badge({ value, type }) {
  const cls = type === "status" ? `badge badge-${value}` : `badge badge-${value}`;
  return <span className={cls}>{value}</span>;
}

function Timeline({ history }) {
  if (!history || history.length === 0) return <p className="text-muted">No history yet</p>;
  return (
    <div className="timeline">
      {history.map((h, i) => (
        <div key={i} className="timeline-item">
          <div className={`timeline-dot ${h.action === "approved" ? "dot-success" : ""} ${h.action === "rejected" ? "dot-danger" : ""} ${h.action === "sent_back" ? "dot-warning" : ""}`} />
          {i < history.length - 1 && <div className="timeline-line" />}
          <div className="timeline-content">
            <span className="timeline-action">{h.action}</span>
            {h.by && <span className="timeline-actor"> by {h.by}</span>}
            {h.to && <span className="timeline-actor"> &rarr; {h.to}</span>}
            {h.reason && <span className="timeline-reason"> &mdash; &ldquo;{h.reason}&rdquo;</span>}
            {h.comment && <span className="timeline-comment">: &ldquo;{h.comment}&rdquo;</span>}
            {h.agents_used && (
              <span className="timeline-agents">
                {h.agents_used.map((a) => <span key={a} className="badge badge-agent">{a}</span>)}
              </span>
            )}
            <span className="timeline-time">{formatDate(h.at)}</span>
          </div>
        </div>
      ))}
    </div>
  );
}

function renderInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) return <strong key={i}>{part.slice(2, -2)}</strong>;
    if (part.startsWith("*") && part.endsWith("*")) return <em key={i}>{part.slice(1, -1)}</em>;
    if (part.startsWith("`") && part.endsWith("`")) return <code key={i}>{part.slice(1, -1)}</code>;
    return part;
  });
}

function AgentResponse({ response }) {
  if (!response) return null;

  const lines = response.replace(/\r\n/g, "\n").split("\n");
  const blocks = [];
  let list = null;

  const flushList = () => {
    if (list) {
      blocks.push(list);
      list = null;
    }
  };

  lines.forEach((raw) => {
    const line = raw.trim();
    if (!line) {
      flushList();
      return;
    }
    const bullet = line.match(/^[-*]\s+(.+)$/);
    const numbered = line.match(/^\d+[.)]\s+(.+)$/);
    if (bullet || numbered) {
      const type = bullet ? "ul" : "ol";
      if (!list || list.type !== type) {
        flushList();
        list = { type, items: [] };
      }
      list.items.push((bullet || numbered)[1]);
      return;
    }
    flushList();
    blocks.push({ type: "p", text: line });
  });
  flushList();

  const signoffStart = blocks.findIndex(
    (b, i) => b.type === "p" && i >= blocks.length - 3
      && /^(best regards|kind regards|regards|sincerely|thanks|thank you)/i.test(b.text),
  );

  return (
    <div className="agent-response">
      <div className="agent-response-header">
        <span className="agent-response-icon">&#128172;</span>
        <span className="agent-response-title">Response</span>
      </div>
      <div className="agent-response-body">
        {blocks.map((block, i) => {
          if (block.type !== "p") {
            const Tag = block.type;
            return (
              <Tag key={i} className="response-list">
                {block.items.map((item, j) => <li key={j}>{renderInline(item)}</li>)}
              </Tag>
            );
          }
          let cls = "response-paragraph";
          if (i === 0 && /^(hello|hi|dear|good (morning|afternoon|evening))/i.test(block.text)) {
            cls += " response-greeting";
          } else if (signoffStart !== -1 && i >= signoffStart) {
            cls += " response-signoff";
          }
          return <p key={i} className={cls}>{renderInline(block.text)}</p>;
        })}
      </div>
    </div>
  );
}

function ApprovalPanel({ ticket, onAction, loading }) {
  const [reason, setReason] = useState("");
  const [activeAction, setActiveAction] = useState(null);

  const handleAction = (action) => {
    if (action === "approve" && !reason.trim()) {
      setActiveAction("approve");
      return;
    }
    if ((action === "reject" || action === "send_back") && !reason.trim()) {
      setActiveAction(action);
      return;
    }
    onAction(action, reason);
    setReason("");
    setActiveAction(null);
  };

  return (
    <div className="approval-panel">
      <div className="approval-panel-header">
        <span className="approval-icon">&#9888;&#65039;</span>
        <div>
          <div className="approval-panel-title">Approval Required</div>
          <div className="approval-panel-subtitle">
            This ticket requires human review before it can proceed.
            Category <strong>{ticket.category}</strong> needs explicit approval for changes that affect
            {ticket.category === "salary" ? " pay." : ticket.category === "leaving" ? " employment." : " sensitive matters."}
          </div>
        </div>
      </div>

      <div className="approval-reason-box">
        <label>Reason / Notes {activeAction && <span className="required">(required)</span>}</label>
        <textarea
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          placeholder="Enter your reason for approval, rejection, or send-back..."
          rows={3}
        />
      </div>

      <div className="approval-actions">
        <button
          className="btn btn-approve"
          onClick={() => handleAction("approve")}
          disabled={loading}
        >
          &#10003; Approve
        </button>
        <button
          className="btn btn-send-back"
          onClick={() => handleAction("send_back")}
          disabled={loading}
        >
          &#8617; Send Back
        </button>
        <button
          className="btn btn-reject"
          onClick={() => handleAction("reject")}
          disabled={loading}
        >
          &#10007; Reject
        </button>
      </div>
      {activeAction && !reason.trim() && (
        <p className="approval-warning">Please enter a reason before {activeAction === "approve" ? "approving" : activeAction === "reject" ? "rejecting" : "sending back"}.</p>
      )}
    </div>
  );
}

function ChallengePanel({ ticket, onChallenge, loading }) {
  const [reason, setReason] = useState("");
  const [showForm, setShowForm] = useState(false);

  if (!showForm) {
    return (
      <div className="challenge-panel">
        <div className="challenge-hint">
          <span>&#9888;</span>
          <span>Disagree with the outcome? You can request a human review.</span>
        </div>
        <button className="btn btn-sm" onClick={() => setShowForm(true)}>
          Challenge This Decision
        </button>
      </div>
    );
  }

  return (
    <div className="challenge-panel challenge-panel-open">
      <div className="challenge-hint">
        <span>&#128221;</span>
        <span>Explain why you disagree with this outcome. A human reviewer will be assigned.</span>
      </div>
      <textarea
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        placeholder="Explain why you disagree with this outcome..."
        rows={3}
        className="challenge-textarea"
      />
      <div className="challenge-actions">
        <button
          className="btn btn-primary btn-sm"
          onClick={() => { onChallenge(reason); setReason(""); setShowForm(false); }}
          disabled={loading || !reason.trim()}
        >
          Submit Challenge
        </button>
        <button className="btn btn-sm" onClick={() => setShowForm(false)}>Cancel</button>
      </div>
    </div>
  );
}

function ApprovalHistory({ approvals }) {
  if (!approvals || approvals.length === 0) return null;
  return (
    <div className="approval-history">
      <h4 className="section-heading">Approval Records</h4>
      {approvals.map((a) => (
        <div key={a.id} className={`approval-record approval-record-${a.action}`}>
          <div className="approval-record-header">
            <Badge value={a.action} />
            <span className="approval-record-by">by {a.approver}</span>
            <span className="approval-record-time">{formatDate(a.approved_at)}</span>
          </div>
          {a.reason && <div className="approval-record-reason">&ldquo;{a.reason}&rdquo;</div>}
          <div className="approval-record-flags">
            {a.affects_pay && <span className="flag flag-pay">Affects Pay</span>}
            {a.affects_employment && <span className="flag flag-employment">Affects Employment</span>}
          </div>
        </div>
      ))}
    </div>
  );
}

function WorkflowResult({ result }) {
  if (!result) return null;
  const failed = result.status === "failed";
  return (
    <div className={`workflow-result ${failed ? "workflow-failed" : "workflow-success"}`}>
      <div className="workflow-result-header">
        <span className="workflow-result-icon">{failed ? "&#x2718;" : "&#x2714;"}</span>
        <span className="workflow-result-title">
          Workflow {failed ? "Failed" : "Completed"} &mdash; {result.status}
        </span>
      </div>
      {result.error && <p className="workflow-error">{result.error}</p>}
      {result.final_response && (
        <div className="workflow-final-response">
          <p>{result.final_response}</p>
        </div>
      )}
      {result.agents_used && result.agents_used.length > 0 && (
        <div className="workflow-agents">
          <span className="workflow-agents-label">Agents used:</span>
          {result.agents_used.map((a) => (
            <span key={a} className="badge badge-agent">{a}</span>
          ))}
        </div>
      )}
      <div className="workflow-meta">
        {result.steps > 0 && <span>Steps: {result.steps}</span>}
        {result.total_tokens > 0 && <span>Tokens: {result.total_tokens}</span>}
        {result.validation && <span>Validation: {result.validation}</span>}
        {result.needs_approval && <span className="badge badge-pending">Approval Required</span>}
      </div>
    </div>
  );
}

function WorkflowTimeline({ ticket }) {
  const category = (ticket.category || "general").replace(/_/g, " ");
  const priority = ticket.priority || "medium";
  const hasResponse = Boolean(ticket.response);
  const isPending = ticket.status === "pending";

  const workflowSteps = [
    { label: "Your request was received and verified", description: "Logged and checked for duplicates", status: "completed" },
    { label: `Categorized as ${category} with ${priority} priority`, description: "Routed to the appropriate HR team", status: "completed" },
    { label: "Your employee profile was checked", description: "Employee records were reviewed", status: "completed" },
    {
      label: category === "salary" || category === "payroll" ? "Payroll records were checked" : "Relevant HR records were checked",
      description: "Details verified against your employee data",
      status: "completed",
    },
    ...(hasResponse ? [{ label: "Your HR request was processed", description: "Findings prepared for your review", status: "completed" }] : []),
    ...(hasResponse ? [{ label: "Quality and compliance checks passed", description: "Response reviewed for accuracy", status: "completed" }] : []),
    {
      label: isPending
        ? "Sent for HR management approval"
        : ticket.status === "closed"
          ? "Completed and closed"
          : "Sent for HR review",
      description: isPending
        ? "Awaiting explicit human approval before any changes are made"
        : ticket.status === "closed"
          ? "Your request has been resolved"
          : "An HR representative will follow up with you",
      status: isPending ? "pending" : "completed",
    },
  ];

  return (
    <div className="workflow-timeline">
      <div className="workflow-timeline-header">
        <span className="workflow-timeline-title">What we did</span>
      </div>
      <div className="workflow-timeline-steps">
        {workflowSteps.map((step, i) => (
          <div key={i} className={`workflow-step workflow-step-${step.status}`}>
            <div className={`workflow-dot ${step.status === "completed" ? "dot-complete" : "dot-pending"}`} />
            <span className="workflow-step-number">{i + 1}</span>
            <span className="workflow-step-label">{step.label}</span>
            <span className="workflow-step-desc">{step.description}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function TicketDetail({ ticket, role, employeeId, onUpdate }) {
  const [approvals, setApprovals] = useState([]);
  const [loading, setLoading] = useState(false);
  const [commentText, setCommentText] = useState("");
  const [toast, setToast] = useState(null);
  const [reassignTo, setReassignTo] = useState("");
  const [hrUsers, setHrUsers] = useState([]);
  const [wfLoading, setWfLoading] = useState(false);
  const [wfResult, setWfResult] = useState(null);

  const canApprove = ["hr_officer", "payroll_officer", "admin", "manager"].includes(role)
    && ticket.employee_id !== employeeId;
  const canChallenge = ticket.employee_id === employeeId
    && ["closed", "pending", "approved"].includes(ticket.status);
  const canEscalate = ["hr_officer", "admin"].includes(role);
  const canClose = ["hr_officer", "admin"].includes(role);
  const canReassign = ["hr_officer", "admin"].includes(role);
  const canReopen = ticket.employee_id === employeeId || ["hr_officer", "admin"].includes(role);
  const canComment = true;
  const isPending = ticket.status === "pending";
  const needsApproval = isPending && canApprove;

  const showToast = (msg, type) => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3000);
  };

  const handleApprovalAction = async (action, reason) => {
    setLoading(true);
    try {
      if (action === "approve") await approveCase(ticket.case_id, reason);
      else if (action === "reject") await rejectCase(ticket.case_id, reason);
      else if (action === "send_back") await sendBackCase(ticket.case_id, reason);
      showToast(`Ticket ${action === "approve" ? "approved" : action === "reject" ? "rejected" : "sent back"} successfully`, "success");
      onUpdate();
    } catch (err) {
      showToast(`Error: ${err.message}`, "error");
    } finally {
      setLoading(false);
    }
  };

  const handleChallenge = async (reason) => {
    setLoading(true);
    try {
      const res = await challengeCase(ticket.case_id, reason);
      showToast(`Challenge submitted: ${res.challenge_id}. Reviewer: ${res.reviewer}`, "success");
      onUpdate();
    } catch (err) {
      showToast(`Error: ${err.message}`, "error");
    } finally {
      setLoading(false);
    }
  };

  const handleAction = async (action, value) => {
    setLoading(true);
    try {
      await updateCase({ case_id: ticket.case_id, action, value });
      showToast(`Ticket ${action}${action === "escalate" ? "d" : action === "close" ? "d" : "ed"} successfully`, "success");
      onUpdate();
    } catch (err) {
      showToast(`Error: ${err.message}`, "error");
    } finally {
      setLoading(false);
    }
  };

  const handleReassign = async () => {
    if (!reassignTo) return;
    setLoading(true);
    try {
      await updateCase({ case_id: ticket.case_id, action: "assign", value: reassignTo });
      showToast(`Ticket reassigned to ${reassignTo}`, "success");
      setReassignTo("");
      onUpdate();
    } catch (err) {
      showToast(`Error: ${err.message}`, "error");
    } finally {
      setLoading(false);
    }
  };

  const handleComment = async () => {
    if (!commentText.trim()) return;
    setLoading(true);
    try {
      await updateCase({ case_id: ticket.case_id, action: "comment", value: commentText });
      showToast("Comment added", "success");
      setCommentText("");
      onUpdate();
    } catch (err) {
      showToast(`Error: ${err.message}`, "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="ticket-detail-panel">
      {toast && (
        <div className={`toast toast-${toast.type}`}>
          {toast.type === "success" ? "&#10003; " : "&#10007; "}{toast.msg}
        </div>
      )}

      {/* Header info grid */}
      <div className="ticket-info-grid">
        <div className="ticket-info-item">
          <span className="info-label">Case ID</span>
          <span className="info-value mono">{ticket.case_id}</span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Employee</span>
          <span className="info-value">{ticket.employee_id}</span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Category</span>
          <span className="info-value"><Badge value={ticket.category.replace(/_/g, " ")} /></span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Priority</span>
          <span className="info-value"><Badge value={ticket.priority} /></span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Status</span>
          <span className="info-value"><Badge value={ticket.status} type="status" /></span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Channel</span>
          <span className="info-value">{ticket.channel}</span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Owner</span>
          <span className="info-value">{ticket.owner || "Unassigned"}</span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Multi-area</span>
          <span className="info-value">{ticket.multi_area ? "Yes" : "No"}</span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Created</span>
          <span className="info-value">{formatDate(ticket.created_at)}</span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Updated</span>
          <span className="info-value">{formatDate(ticket.updated_at)}</span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Due Date</span>
          <span className="info-value">
            {formatDate(ticket.due_date)}
            {ticket.due_date && <> <SLAIndicator dueDate={ticket.due_date} status={ticket.status} /></>}
          </span>
        </div>
        <div className="ticket-info-item">
          <span className="info-label">Closed</span>
          <span className="info-value">{formatDate(ticket.closed_at)}</span>
        </div>
      </div>

      {/* Reassign — HR/Admin only */}
      {canReassign && ticket.status !== "closed" && (
        <div className="reassign-row">
          <span className="info-label" style={{ minWidth: "auto" }}>Reassign to:</span>
          <select value={reassignTo} onChange={(e) => setReassignTo(e.target.value)}>
            <option value="">Select...</option>
            {hrUsers.map((u) => (
              <option key={u.id} value={u.id}>{u.name} ({u.role})</option>
            ))}
          </select>
          <button className="btn btn-sm btn-primary" onClick={handleReassign} disabled={loading || !reassignTo}>
            Assign
          </button>
        </div>
      )}

      {/* Description */}
      {ticket.description && (
        <div className="ticket-description-box">
          <h4 className="section-heading">Description</h4>
          <p>{ticket.description}</p>
        </div>
      )}

      {/* Attachments */}
      {ticket.attachments && ticket.attachments.length > 0 && (
        <div className="ticket-attachments">
          <h4 className="section-heading">Attachments</h4>
          <div className="attachment-list">
            {ticket.attachments.map((a, i) => (
              <span key={i} className="attachment-chip">&#128206; {a}</span>
            ))}
          </div>
        </div>
      )}

      {/* Run workflow button for tickets without a response */}
      {!ticket.response && ticket.status === "open" && (
        <div className="workflow-trigger" style={{ marginBottom: "0.75rem" }}>
          <p className="workflow-trigger-label">
            No AI response yet for <code>{ticket.case_id}</code>.
          </p>
          <button
            className="btn btn-workflow"
            onClick={async () => {
              setWfLoading(true);
              try {
                const res = await runWorkflow(ticket.case_id);
                setWfResult(res);
                showToast("Workflow completed", "success");
                onUpdate();
              } catch (err) {
                showToast(`Workflow error: ${err.message}`, "error");
              } finally {
                setWfLoading(false);
              }
            }}
            disabled={wfLoading}
          >
            {wfLoading ? <><span className="spinner" /> Running AI Agents...</> : <>{"\u26A1"} Run AI Workflow</>}
          </button>
          {wfResult && <WorkflowResult result={wfResult} />}
        </div>
      )}

      {/* AI Agent Workflow Visualization */}
      <AgentWorkflow caseId={ticket.case_id} />

      {/* AI Agent Response */}
      <AgentResponse response={ticket.response} />

      {/* Approval panel for HR/Admin on pending tickets */}
      {needsApproval && (
        <ApprovalPanel ticket={ticket} onAction={handleApprovalAction} loading={loading} />
      )}

      {/* Challenge panel for employees on closed/approved tickets */}
      {canChallenge && ticket.status !== "open" && (
        <ChallengePanel ticket={ticket} onChallenge={handleChallenge} loading={loading} />
      )}

      {/* Approval records */}
      <ApprovalHistory approvals={approvals} />

      {/* Quick actions */}
      <div className="ticket-quick-actions">
        <h4 className="section-heading">Actions</h4>
        <div className="action-buttons">
          {canEscalate && ticket.status !== "closed" && (
            <button className="btn btn-sm" onClick={() => handleAction("escalate")} disabled={loading}>
              &#9888; Escalate
            </button>
          )}
          {canClose && ticket.status !== "closed" && (
            <button className="btn btn-sm btn-danger" onClick={() => handleAction("close")} disabled={loading}>
              &#10006; Close
            </button>
          )}
          {canReopen && ticket.status === "closed" && (
            <button className="btn btn-sm" onClick={() => handleAction("reopen")} disabled={loading}>
              &#8635; Reopen
            </button>
          )}
        </div>
      </div>

      {/* Comment box */}
      {canComment && ticket.status !== "closed" && (
        <div className="ticket-comment-box">
          <h4 className="section-heading">Add Comment</h4>
          <div className="comment-input-row">
            <textarea
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              placeholder="Write a comment..."
              rows={2}
            />
            <button
              className="btn btn-primary btn-sm"
              onClick={handleComment}
              disabled={loading || !commentText.trim()}
            >
              Send
            </button>
          </div>
        </div>
      )}

      {/* Timeline */}
      <div className="ticket-timeline-section">
        <h4 className="section-heading">History</h4>
        <Timeline history={ticket.history} />
      </div>
    </div>
  );
}

export default function TicketTab() {
  const { employeeId, role, isLoggedIn } = useAuth();
  const [tickets, setTickets] = useState([]);
  const [expanded, setExpanded] = useState(null);
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState(null);
  const [statusFilter, setStatusFilter] = useState("all");

  const [empId, setEmpId] = useState(employeeId ?? "");
  const [category, setCategory] = useState(CATEGORIES[0]);
  const [priority, setPriority] = useState("medium");
  const [channel, setChannel] = useState("web");
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");

  const [lastCreatedId, setLastCreatedId] = useState(null);
  const [workflowLoading, setWorkflowLoading] = useState(false);
  const [workflowResult, setWorkflowResult] = useState(null);

  useEffect(() => {
    if (employeeId) setEmpId(employeeId);
  }, [employeeId]);

  const loadTickets = useCallback(async () => {
    setLoading(true);
    try {
      const res = await searchCases({});
      setTickets(res.results || []);
    } catch {
      setTickets([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadTickets(); }, [loadTickets]);

  const showToast = (msg, type) => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3000);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!subject.trim()) return;
    setWorkflowResult(null);
    setLastCreatedId(null);
    try {
      const res = await createCase({
        employee_id: empId,
        category,
        priority,
        channel,
        subject,
        description: description || undefined,
      });
      setLastCreatedId(res.case_id);
      showToast(`Ticket created: ${res.case_id}`, "success");
      setSubject("");
      setDescription("");
      loadTickets();
    } catch (err) {
      showToast(`Error: ${err instanceof Error ? err.message : String(err)}`, "error");
    }
  };

  const handleRunWorkflow = async () => {
    if (!lastCreatedId) return;
    setWorkflowLoading(true);
    setWorkflowResult(null);
    try {
      const res = await runWorkflow(lastCreatedId);
      setWorkflowResult(res);
      loadTickets();
    } catch (err) {
      setWorkflowResult({ status: "failed", error: err instanceof Error ? err.message : String(err) });
    } finally {
      setWorkflowLoading(false);
    }
  };

  const filteredTickets = statusFilter === "all"
    ? tickets
    : tickets.filter((t) => t.status === statusFilter);

  const counts = {
    all: tickets.length,
    open: tickets.filter((t) => t.status === "open").length,
    pending: tickets.filter((t) => t.status === "pending").length,
    approved: tickets.filter((t) => t.status === "approved").length,
    closed: tickets.filter((t) => t.status === "closed").length,
  };

  return (
    <div className="tab-content">

      {toast && (
        <div className={`toast toast-${toast.type}`}>
          {toast.type === "success" ? "&#10003; " : "&#10007; "}{toast.msg}
        </div>
      )}

      <div className="two-col">
        {/* ---- Left: Create Ticket Form ---- */}
        <div className="panel">
          <div className="panel-header">Raise New Ticket</div>
          <div className="panel-body">
            <form onSubmit={handleSubmit}>
              <div className="form-row">
                <div className="form-group">
                  <label>Employee ID</label>
                  <input value={empId} onChange={(e) => setEmpId(e.target.value)} disabled={!isLoggedIn} />
                </div>
                <div className="form-group">
                  <label>Channel</label>
                  <select value={channel} onChange={(e) => setChannel(e.target.value)}>
                    {CHANNELS.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label>Category</label>
                  <select value={category} onChange={(e) => setCategory(e.target.value)}>
                    {CATEGORIES.map((c) => <option key={c} value={c}>{c.replace(/_/g, " ")}</option>)}
                  </select>
                </div>
                <div className="form-group">
                  <label>Priority</label>
                  <select value={priority} onChange={(e) => setPriority(e.target.value)}>
                    {PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
                  </select>
                </div>
              </div>
              <div className="form-group">
                <label>Subject</label>
                <input
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Brief summary of the request"
                  required
                />
              </div>
              <div className="form-group">
                <label>Description</label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Provide details..."
                  rows={3}
                />
              </div>
              <button type="submit" className="btn btn-primary btn-block" disabled={!isLoggedIn}>
                Create Ticket
              </button>
            </form>

            {lastCreatedId && (
              <div className="workflow-trigger">
                <p className="workflow-trigger-label">
                  Ticket <code>{lastCreatedId}</code> created.
                </p>
                <button
                  className="btn btn-workflow"
                  onClick={handleRunWorkflow}
                  disabled={workflowLoading}
                >
                  {workflowLoading ? (
                    <><span className="spinner" /> Running AI Agents...</>
                  ) : (
                    <>\u26A1 Run AI Workflow</>
                  )}
                </button>
              </div>
            )}

            <WorkflowResult result={workflowResult} />
          </div>
        </div>

        {/* ---- Right: Ticket List ---- */}
        <div className="panel">
          <div className="panel-header">
            Tickets
            <span className="panel-header-count">{filteredTickets.length}</span>
          </div>

          {/* Status filter tabs */}
          <div className="ticket-status-tabs">
            {["all", "open", "pending", "approved", "closed"].map((s) => (
              <button
                key={s}
                className={`ticket-status-tab ${statusFilter === s ? "active" : ""}`}
                onClick={() => setStatusFilter(s)}
              >
                {s.charAt(0).toUpperCase() + s.slice(1)}
                <span className="tab-count">{counts[s]}</span>
              </button>
            ))}
          </div>

          <div className="panel-body panel-body-list">
            {loading && (
              <div className="empty-state">
                <span className="spinner" /> Loading tickets...
              </div>
            )}
            {!loading && filteredTickets.length === 0 && (
              <div className="empty-state">
                <div className="empty-state-icon">&#128203;</div>
                <p>No {statusFilter !== "all" ? statusFilter : ""} tickets</p>
                <p className="text-muted">
                  {statusFilter === "pending" ? "No tickets waiting for approval" : "Create a ticket using the form"}
                </p>
              </div>
            )}
            {!loading && filteredTickets.slice(0, 20).map((t) => (
              <div
                key={t.case_id}
                className={`ticket-row ${expanded === t.case_id ? "ticket-row-expanded" : ""}`}
              >
                <div
                  className="ticket-row-header"
                  onClick={() => setExpanded(expanded === t.case_id ? null : t.case_id)}
                >
                  <span className="ticket-row-id">{t.case_id}</span>
                  <span className="ticket-row-subject">{t.subject}</span>
                  <div className="ticket-row-badges">
                    <Badge value={t.category.replace(/_/g, " ")} />
                    <Badge value={t.priority} />
                    <Badge value={t.status} type="status" />
                    <SLAIndicator dueDate={t.due_date} status={t.status} />
                  </div>
                  <span className="ticket-row-date">{formatDate(t.created_at)}</span>
                  <div className="ticket-row-mobile-meta">
                    <span>{formatDate(t.created_at)}</span>
                    <span>{t.employee_id}</span>
                  </div>
                  <span className="ticket-row-chevron">
                    {expanded === t.case_id ? "\u25B2" : "\u25BC"}
                  </span>
                </div>
                {expanded === t.case_id && (
                  <TicketDetail
                    ticket={t}
                    role={role}
                    employeeId={employeeId}
                    onUpdate={loadTickets}
                  />
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}