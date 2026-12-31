import { useState, useEffect, useRef, useCallback } from "react";
import { botChat, botSuggestions } from "../api";
import { useAuth } from "../context/AuthContext";

function formatText(text) {
  if (!text) return "";
  const lines = text.split("\n");
  const elements = [];

  lines.forEach((line, li) => {
    let content = line;

    content = content.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    content = content.replace(/\*(.+?)\*/g, '<em>$1</em>');
    content = content.replace(/`([^`]+)`/g, '<code>$1</code>');

    if (/^\s*[-*]\s/.test(line)) {
      const item = content.replace(/^\s*[-*]\s/, "");
      elements.push(<div key={li} className="chat-list-item" dangerouslySetInnerHTML={{ __html: item }} />);
    } else if (/^\[Agents involved:/.test(line)) {
      const agents = line.replace(/^\[Agents involved:\s*/, "").replace(/\]$/, "");
      elements.push(
        <div key={li} className="chat-agents-bar">
          {agents.split(",").map((a, i) => (
            <span key={i} className="chat-agent-chip">{a.trim()}</span>
          ))}
        </div>
      );
    } else if (content.trim() === "") {
      elements.push(<div key={li} style={{ height: 8 }} />);
    } else {
      elements.push(<div key={li} className="chat-line" dangerouslySetInnerHTML={{ __html: content }} />);
    }
  });

  return elements;
}

export default function ChatBot({ embedded = false }) {
  const { employeeId, role, isLoggedIn } = useAuth();
  const [open, setOpen] = useState(embedded);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const messagesEnd = useRef(null);
  const inputRef = useRef(null);

  const scrollBottom = () => {
    setTimeout(() => messagesEnd.current?.scrollIntoView({ behavior: "smooth" }), 60);
  };

  const loadSuggestions = useCallback(async () => {
    if (!employeeId) return;
    try {
      const res = await botSuggestions(employeeId);
      setSuggestions(res.suggestions || []);
    } catch { /* skip */ }
  }, [employeeId]);

  useEffect(() => {
    if ((open || embedded) && messages.length === 0) {
      loadSuggestions();
      setMessages([{
        from: "bot",
        text: `Hello! I'm your HireDesk assistant. What can I help you with?`,
        agent: "bot",
        time: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata", hour12: true }),
      }]);
    }
  }, [open, embedded, messages.length, loadSuggestions]);

  useEffect(() => {
    if (open && inputRef.current) inputRef.current.focus();
  }, [open]);

  const send = async (text) => {
    if (!text.trim() || loading) return;
    const userMsg = {
      from: "user", text: text.trim(),
      time: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata", hour12: true }),
    };
    setMessages(prev => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    scrollBottom();

    try {
      const res = await botChat(text.trim(), employeeId, role);
      const botMsg = {
        from: "bot",
        text: res.text || "I couldn't process that. Try again or type \"talk to HR\".",
        agent: res.agent || "bot",
        intent: res.intent,
        confidence: res.confidence,
        ticket_id: res.ticket_id,
        agents_used: res.agents_used,
        actions: res.actions,
        tokens: res.tokens,
        time: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata", hour12: true }),
      };
      setMessages(prev => [...prev, botMsg]);
      if (res.actions) {
        setSuggestions(res.actions.map(a => a.replace(/_/g, " ")));
      } else {
        loadSuggestions();
      }
    } catch (err) {
      const errMsg = err?.message || String(err);
      const isTimeout = errMsg.includes("Failed to fetch") || errMsg.includes("NetworkError") || errMsg.includes("timeout");
      const isAuth = errMsg.includes("401") || errMsg.includes("Sign-in");
      let userText;
      if (isTimeout) {
        userText = "The request is taking longer than expected. Your message was received \u2014 please check back in a moment, or say **check my ticket status**.";
      } else if (isAuth) {
        userText = "Your session may have expired. Please log out and sign in again.";
      } else {
        userText = "I wasn't able to process that right now. Please try again, or type **talk to HR** to reach a person.";
      }
      setMessages(prev => [...prev, {
        from: "bot",
        text: userText,
        agent: "error",
        time: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata", hour12: true }),
      }]);
      console.error("[HireDesk Chat]", errMsg);
    }
    setLoading(false);
    scrollBottom();
  };

  const handleKey = (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); }
  };

  if (!isLoggedIn) return null;

  const CSS = `
    @keyframes chatSlideUp {
      from { opacity: 0; transform: translateY(16px); }
      to { opacity: 1; transform: translateY(0); }
    }
    @keyframes chatMsgIn {
      from { opacity: 0; transform: translateY(8px) scale(0.97); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }
    @keyframes dotPulse {
      0%, 80%, 100% { opacity: 0.3; transform: scale(0.8); }
      40% { opacity: 1; transform: scale(1); }
    }
    .chat-bubble { animation: chatMsgIn 0.25s ease both; }
    .chat-bubble-user { animation: chatMsgIn 0.15s ease both; }
    .typing-dots { display: flex; gap: 4px; padding: 10px 14px; align-self: flex-start; }
    .typing-dots span {
      width: 7px; height: 7px; border-radius: 50%; background: #9e9eb0;
      animation: dotPulse 1.2s ease-in-out infinite;
    }
    .typing-dots span:nth-child(2) { animation-delay: 0.15s; }
    .typing-dots span:nth-child(3) { animation-delay: 0.3s; }
    .chat-list-item {
      padding: 2px 0 2px 16px; position: relative; font-size: 0.84rem; line-height: 1.6;
    }
    .chat-list-item::before {
      content: ""; position: absolute; left: 4px; top: 10px;
      width: 5px; height: 5px; border-radius: 50%; background: var(--primary, #e8603c);
    }
    .chat-list-item strong, .chat-line strong { font-weight: 600; color: #1a1a2e; }
    .chat-list-item em, .chat-line em { font-style: italic; color: #6b6b80; }
    .chat-list-item code, .chat-line code {
      background: #f5f0ea; padding: 1px 5px; border-radius: 4px;
      font-family: "SF Mono", Consolas, monospace; font-size: 0.8rem;
    }
    .chat-line { font-size: 0.84rem; line-height: 1.6; }
    .chat-agents-bar {
      display: flex; flex-wrap: wrap; gap: 4px; margin: 6px 0 2px;
    }
    .chat-agent-chip {
      display: inline-block; background: #f0ebe6; padding: 2px 8px;
      border-radius: 8px; font-size: 0.65rem; font-weight: 600; color: #6b6b80;
    }
    .chat-meta-row {
      display: flex; align-items: center; gap: 8px; margin-top: 4px;
      font-size: 0.65rem; color: #9e9eb0;
    }
    .chat-intent-tag {
      background: #f5f0ea; padding: 1px 6px; border-radius: 6px; font-weight: 600;
    }
    .chat-ticket-tag {
      display: inline-block; background: #fff5f2; border: 1px solid #f5c6b8;
      border-radius: 8px; padding: 3px 10px; font-size: 0.75rem; font-weight: 600;
      color: var(--primary, #e8603c); margin-top: 8px;
    }
    .chat-suggestion {
      padding: 6px 14px; border-radius: 20px; border: 1px solid #ebe3da;
      background: #fff; font-size: 0.75rem; cursor: pointer; color: #3d3d56;
      font-weight: 500; transition: border-color 150ms, background 150ms;
    }
    .chat-suggestion:hover {
      border-color: var(--primary, #e8603c); background: #fff5f2;
    }
    .chat-input-area {
      display: flex; padding: 10px 14px; gap: 8px;
      border-top: 1px solid #ebe3da; background: #fff;
    }
    .chat-input-field {
      flex: 1; border: 1px solid #ebe3da; border-radius: 12px; padding: 10px 14px;
      font-size: 0.84rem; outline: none; resize: none; font-family: inherit;
      min-height: 42px; max-height: 100px; background: #faf5f0;
      transition: border-color 150ms;
    }
    .chat-input-field:focus { border-color: var(--primary, #e8603c); background: #fff; }
    .chat-send-btn {
      background: var(--primary, #e8603c); color: #fff; border: none; border-radius: 12px;
      padding: 0 18px; cursor: pointer; font-size: 0.84rem; font-weight: 600;
      transition: background 150ms;
    }
    .chat-send-btn:hover { background: #d4502e; }
    .chat-send-btn:disabled { opacity: 0.4; cursor: default; }
    .chat-messages {
      flex: 1; overflow-y: auto; padding: 16px 14px; display: flex;
      flex-direction: column; gap: 6px; background: #faf5f0;
    }
    .chat-panel-float {
      position: fixed; bottom: 90px; right: 24px; width: 420px; max-height: 72vh;
      background: #fff; border-radius: 16px; box-shadow: 0 8px 32px rgba(26,26,46,0.12);
      display: flex; flex-direction: column; z-index: 1000; overflow: hidden;
      animation: chatSlideUp 0.2s ease both;
    }
    .chat-panel-embed {
      width: 100%; max-height: 65vh; background: #fff; border-radius: 16px;
      border: 1px solid #ebe3da; display: flex; flex-direction: column; overflow: hidden;
    }
    .chat-header {
      background: #1a1a2e; color: #fff; padding: 14px 18px;
      display: flex; align-items: center; justify-content: space-between;
    }
    .chat-header .logo { display: inline-block; margin-right: 12px; }
    .chat-header-title { font-weight: 600; font-size: 0.9rem; }
    .chat-header-sub { font-size: 0.7rem; opacity: 0.7; margin-top: 2px; }
    .chat-fab {
      position: fixed; bottom: 24px; right: 24px; width: 52px; height: 52px;
      border-radius: 50%; background: var(--primary, #e8603c); color: #fff;
      border: none; cursor: pointer; font-size: 1.3rem; z-index: 1000;
      display: flex; align-items: center; justify-content: center;
      transition: transform 150ms;
    }
    .chat-fab:hover { transform: scale(1.05); }
    .chat-msg-bot {
      align-self: flex-start; background: #fff; border: 1px solid #ebe3da;
      border-radius: 4px 14px 14px 14px; padding: 12px 14px; max-width: 88%;
    }
    .chat-msg-user {
      align-self: flex-end; background: var(--primary, #e8603c); color: #fff;
      border-radius: 14px 4px 14px 14px; padding: 10px 14px; max-width: 80%;
      font-size: 0.84rem; line-height: 1.5;
    }
    @media (max-width: 768px) {
      .chat-panel-float {
        top: 0; left: 0; right: 0; bottom: 0;
        width: 100%; max-height: 100%; border-radius: 0;
      }
      .chat-fab { bottom: 16px; right: 16px; width: 48px; height: 48px; font-size: 1.1rem; }
      .chat-msg-bot { max-width: 92%; padding: 10px 12px; }
      .chat-msg-user { max-width: 88%; padding: 8px 12px; }
      .chat-messages { padding: 12px 10px; }
      .chat-input-area { padding: 8px 10px; }
      .chat-suggestion { padding: 5px 10px; font-size: 0.7rem; }
    }
  `;

  const renderChat = () => (
    <>
      <div className="chat-messages" style={embedded ? { maxHeight: "50vh" } : {}}>
        {messages.map((m, i) => (
          <div key={i} className={m.from === "user" ? "chat-bubble-user" : "chat-bubble"}>
            {m.from === "user" ? (
              <div className="chat-msg-user">{m.text}</div>
            ) : (
              <div className="chat-msg-bot">
                {formatText(m.text)}
                {m.ticket_id && <div className="chat-ticket-tag">{m.ticket_id}</div>}
              </div>
            )}
            <div className="chat-meta-row">
              {m.from === "bot" && m.agent && <span>{m.agent}</span>}
              {m.from === "bot" && m.intent && <span className="chat-intent-tag">{m.intent}</span>}
              {m.from === "bot" && m.confidence && <span>{Math.round(m.confidence * 100)}%</span>}
              <span style={{ marginLeft: "auto" }}>{m.time}</span>
            </div>
          </div>
        ))}
        {loading && (
          <div className="chat-bubble">
            <div className="typing-dots"><span /><span /><span /></div>
          </div>
        )}
        <div ref={messagesEnd} />
      </div>

      {suggestions.length > 0 && !loading && (
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", padding: "8px 14px", borderTop: "1px solid #f5f0ea" }}>
          {suggestions.slice(0, 4).map((s, i) => (
            <button key={i} className="chat-suggestion" onClick={() => send(s)}>{s}</button>
          ))}
        </div>
      )}

      <div className="chat-input-area">
        <textarea
          ref={inputRef}
          className="chat-input-field"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Ask anything..."
          rows={1}
          disabled={loading}
        />
        <button className="chat-send-btn" onClick={() => send(input)} disabled={loading || !input.trim()}>
          Send
        </button>
      </div>
    </>
  );

  if (embedded) {
    return (
      <>
        <style>{CSS}</style>
        <div className="chat-panel-embed">
          <div className="chat-header">
            <div>
              <div className="chat-header-title">HireDesk</div>
              <div className="chat-header-sub">{employeeId} ({role.replace(/_/g, " ")})</div>
            </div>
          </div>
          {renderChat()}
        </div>
      </>
    );
  }

  return (
    <>
      <style>{CSS}</style>
      <button className="chat-fab" onClick={() => setOpen(!open)}>
        {open ? "×" : "💬"}
      </button>
      {open && (
        <div className="chat-panel-float">
          <div className="chat-header">
            <div>
              <div className="chat-header-title">HireDesk</div>
              <div className="chat-header-sub">{employeeId} ({role.replace(/_/g, " ")})</div>
            </div>
            <button onClick={() => setOpen(false)}
              style={{ background: "none", border: "none", color: "#fff", cursor: "pointer", fontSize: "1.2rem" }}>
              &times;
            </button>
          </div>
          {renderChat()}
        </div>
      )}
    </>
  );
}