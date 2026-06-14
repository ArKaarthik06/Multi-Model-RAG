import { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, Send, ChevronDown, ChevronRight } from 'lucide-react';
import api from '../services/api';
import './ChatPage.css';

function SourceCitations({ sources }) {
  const [open, setOpen] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="citations">
      <button className="citations-toggle" onClick={() => setOpen(!open)}>
        {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
        <span className="text-sm">
          {sources.length} source{sources.length > 1 ? 's' : ''}
        </span>
      </button>
      {open && (
        <div className="citations-list">
          {sources.map((src, i) => (
            <div key={i} className="citation-item">
              <span className="citation-label text-sm">
                {src.page ? `Page ${src.page}` : `Source ${i + 1}`}
              </span>
              <p className="citation-text text-sm text-secondary">
                {src.content || src.text || src.pageContent}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function ChatPage() {
  const { documentId } = useParams();
  const [document, setDocument] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    const fetchDocument = async () => {
      try {
        const res = await api.get(`/documents/${documentId}`);
        setDocument(res.data.data?.document || null);
      } catch (err) {
        setError('Failed to load document.');
      } finally {
        setLoading(false);
      }
    };

    const fetchHistory = async () => {
      try {
        const res = await api.get(`/chat/document/${documentId}/history`);
        const history = res.data.data?.messages || [];
        setMessages(history);
      } catch {
        // No history yet, that's fine
      }
    };

    fetchDocument();
    fetchHistory();
  }, [documentId]);

  const handleSend = async (e) => {
    e.preventDefault();
    const question = input.trim();
    if (!question || sending) return;

    const userMessage = { role: 'user', content: question };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setSending(true);
    setError('');

    try {
      const res = await api.post(`/chat/query`, { question, documentId });
      const payload = res.data.data || res.data;
      const assistantMessage = {
        role: 'assistant',
        content: payload.answer || payload.response || payload.message,
        sources: payload.sources || payload.context || [],
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      setError('Failed to get response. Please try again.');
      // Remove the user message on failure
      setMessages((prev) => prev.slice(0, -1));
      setInput(question);
    } finally {
      setSending(false);
    }
  };

  if (loading) {
    return (
      <div className="page-loading">
        <div className="spinner" />
      </div>
    );
  }

  return (
    <div className="chat-page">
      <div className="chat-header">
        <Link to="/" className="back-link">
          <ArrowLeft size={18} />
          Back
        </Link>
        <span className="chat-doc-name">
          {document?.originalName || document?.name || 'Document'}
        </span>
      </div>

      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="chat-empty">
            <p className="text-secondary">No messages yet.</p>
            <p className="text-sm text-muted">
              Ask a question about this document to get started.
            </p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`message ${msg.role}`}>
            <div className="message-bubble">
              <p className="message-content">{msg.content}</p>
              {msg.role === 'assistant' && (
                <SourceCitations sources={msg.sources} />
              )}
            </div>
          </div>
        ))}

        {sending && (
          <div className="message assistant">
            <div className="message-bubble">
              <p className="message-content text-secondary">Thinking...</p>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {error && <p className="error-text chat-error">{error}</p>}

      <form className="chat-input-area" onSubmit={handleSend}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about this document..."
          disabled={sending}
        />
        <button
          type="submit"
          className="btn btn-primary"
          disabled={!input.trim() || sending}
        >
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}
