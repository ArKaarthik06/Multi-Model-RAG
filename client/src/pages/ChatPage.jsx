import { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, Send, ChevronDown, ChevronRight, Bot, User, FileText, Table2, Image } from 'lucide-react';
import api from '../services/api';
import './ChatPage.css';

/* ─── Source type helpers ────────────────────────────── */
const SOURCE_TYPE_META = {
  table: { icon: <Table2 size={11} />, label: 'Table', cls: 'src-badge--table' },
  image: { icon: <Image  size={11} />, label: 'Image', cls: 'src-badge--image' },
  text:  { icon: <FileText size={11} />, label: 'Text',  cls: 'src-badge--text'  },
};

function SourceBadge({ type }) {
  const meta = SOURCE_TYPE_META[type] || SOURCE_TYPE_META.text;
  return (
    <span className={`src-badge ${meta.cls}`}>
      {meta.icon}
      {meta.label}
    </span>
  );
}

/* ─── Collapsible source citations ───────────────────── */
function SourceCitations({ sources }) {
  const [open, setOpen] = useState(false);
  if (!sources || sources.length === 0) return null;

  return (
    <div className="citations">
      <button className="citations-toggle" onClick={() => setOpen(!open)}>
        {open ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
        <span>{sources.length} source{sources.length > 1 ? 's' : ''} retrieved</span>
      </button>
      {open && (
        <div className="citations-list">
          {sources.map((src, i) => {
            const type = src.type || 'text';
            const snippet = src.content || src.text || src.pageContent || '';
            const score   = src.score != null ? (src.score * 100).toFixed(1) : null;
            return (
              <div key={i} className="citation-item">
                <div className="citation-item-header">
                  <SourceBadge type={type} />
                  <span className="citation-index">#{i + 1}</span>
                  {score && (
                    <span className="citation-score">{score}% match</span>
                  )}
                </div>
                <p className="citation-text">{snippet}</p>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

/* ─── Typing indicator ───────────────────────────────── */
function TypingIndicator() {
  return (
    <div className="typing-indicator">
      <span /><span /><span />
    </div>
  );
}

/* ─── Timestamp helper ───────────────────────────────── */
function formatTime(ts) {
  if (!ts) return '';
  const d = new Date(ts);
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

/* ─── Main ChatPage ──────────────────────────────────── */
export default function ChatPage() {
  const { documentId } = useParams();
  const [document, setDocument]   = useState(null);
  const [messages, setMessages]   = useState([]);
  const [input, setInput]         = useState('');
  const [sending, setSending]     = useState(false);
  const [loading, setLoading]     = useState(true);
  const [error, setError]         = useState('');
  const messagesEndRef             = useRef(null);
  const inputRef                   = useRef(null);

  const scrollToBottom = () =>
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });

  useEffect(() => { scrollToBottom(); }, [messages, sending]);

  useEffect(() => {
    const fetchDocument = async () => {
      try {
        const res = await api.get(`/documents/${documentId}`);
        setDocument(res.data.data?.document || null);
      } catch { setError('Failed to load document.'); }
      finally { setLoading(false); }
    };

    const fetchHistory = async () => {
      try {
        const res = await api.get(`/chat/document/${documentId}/history`);
        const msgs = res.data.data?.messages || [];
        setMessages(msgs.map(m => ({ ...m, ts: m.timestamp || null })));
      } catch { /* no history yet */ }
    };

    fetchDocument();
    fetchHistory();
  }, [documentId]);

  const handleSend = async (e) => {
    e.preventDefault();
    const question = input.trim();
    if (!question || sending) return;

    const userMsg = { role: 'user', content: question, ts: new Date().toISOString() };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setSending(true);
    setError('');

    try {
      const res     = await api.post(`/chat/query`, { question, documentId });
      const payload = res.data.data || res.data;
      const asstMsg = {
        role:    'assistant',
        content: payload.answer || payload.response || payload.message || '',
        sources: payload.sources || payload.context || [],
        ts:      new Date().toISOString(),
      };
      setMessages(prev => [...prev, asstMsg]);
    } catch {
      setError('Failed to get a response. Please try again.');
      setMessages(prev => prev.slice(0, -1));
      setInput(question);
    } finally {
      setSending(false);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  };

  /* ── Loading state ─────────────────────────────────── */
  if (loading) {
    return (
      <div className="page-loading">
        <div className="spinner" />
      </div>
    );
  }

  /* ── Render ────────────────────────────────────────── */
  return (
    <div className="chat-page">
      {/* Header */}
      <div className="chat-header">
        <Link to="/" className="back-link">
          <ArrowLeft size={16} />
          Back
        </Link>
        <div className="chat-header-center">
          <span className="chat-doc-name">
            {document?.originalName || document?.name || 'Document'}
          </span>
          <span className="model-badge">
            <span className="model-badge-dot" />
            Mistral 7B · Ollama
          </span>
        </div>
      </div>

      {/* Message area */}
      <div className="chat-messages">
        {messages.length === 0 && !sending && (
          <div className="chat-empty">
            <div className="chat-empty-icon">
              <Bot size={32} />
            </div>
            <p className="chat-empty-title">Ready to chat</p>
            <p className="chat-empty-sub">
              Ask anything about <strong>{document?.originalName || 'this document'}</strong>.
              Answers are grounded in extracted text, tables, and images.
            </p>
            <div className="chat-tip-chips">
              <span className="chip chip--text"><FileText size={12}/> Text chunks</span>
              <span className="chip chip--table"><Table2 size={12}/> Table summaries</span>
              <span className="chip chip--image"><Image size={12}/> Image descriptions</span>
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`message message--${msg.role}`}>
            <div className={`avatar avatar--${msg.role}`}>
              {msg.role === 'user' ? <User size={14} /> : <Bot size={14} />}
            </div>
            <div className="message-body">
              <div className={`message-bubble message-bubble--${msg.role}`}>
                <p className="message-content">{msg.content}</p>
                {msg.role === 'assistant' && <SourceCitations sources={msg.sources} />}
              </div>
              {msg.ts && (
                <span className="message-ts">{formatTime(msg.ts)}</span>
              )}
            </div>
          </div>
        ))}

        {sending && (
          <div className="message message--assistant">
            <div className="avatar avatar--assistant">
              <Bot size={14} />
            </div>
            <div className="message-body">
              <div className="message-bubble message-bubble--assistant">
                <TypingIndicator />
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Error */}
      {error && <p className="error-text chat-error">{error}</p>}

      {/* Input */}
      <form className="chat-input-area" onSubmit={handleSend}>
        <input
          ref={inputRef}
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Ask a question about this document…"
          disabled={sending}
          autoComplete="off"
        />
        <button
          type="submit"
          className="btn btn-primary send-btn"
          disabled={!input.trim() || sending}
          title="Send"
        >
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}
