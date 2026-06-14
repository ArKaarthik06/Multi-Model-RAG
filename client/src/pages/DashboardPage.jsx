import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, MessageSquare, Trash2, FileText } from 'lucide-react';
import api from '../services/api';
import FileUpload from '../components/FileUpload';
import './DashboardPage.css';

const STATUS_BADGE = {
  uploaded: { className: 'badge-gray', dotClass: 'gray', label: 'Uploaded' },
  processing: { className: 'badge-yellow', dotClass: 'yellow', label: 'Processing' },
  ready: { className: 'badge-green', dotClass: 'green', label: 'Ready' },
  failed: { className: 'badge-red', dotClass: 'red', label: 'Failed' },
};

function formatDate(dateStr) {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  return d.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

function formatSize(bytes) {
  if (!bytes) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function DashboardPage() {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showUpload, setShowUpload] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const fetchDocuments = useCallback(async () => {
    try {
      const res = await api.get('/documents');
      setDocuments(res.data.data?.documents || []);
    } catch (err) {
      setError('Failed to load documents.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  // Poll for processing docs
  useEffect(() => {
    const hasProcessing = documents.some((d) => d.status === 'processing');
    if (!hasProcessing) return;

    const interval = setInterval(fetchDocuments, 5000);
    return () => clearInterval(interval);
  }, [documents, fetchDocuments]);

  const handleUpload = async (file) => {
    setUploading(true);
    setError('');
    try {
      const formData = new FormData();
      formData.append('document', file);
      await api.post('/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setShowUpload(false);
      await fetchDocuments();
    } catch (err) {
      setError(err.response?.data?.message || 'Upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (docId) => {
    if (!window.confirm('Delete this document? This cannot be undone.')) return;
    try {
      await api.delete(`/documents/${docId}`);
      setDocuments((prev) => prev.filter((d) => d._id !== docId));
    } catch (err) {
      setError('Failed to delete document.');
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
    <div className="dashboard">
      <div className="dashboard-header">
        <h1 className="page-title">Documents</h1>
        <button
          className="btn btn-primary"
          onClick={() => setShowUpload(!showUpload)}
        >
          <Plus size={16} />
          Upload
        </button>
      </div>

      {error && <p className="error-text mb-4">{error}</p>}

      {showUpload && (
        <div className="upload-section card mb-4">
          <FileUpload onUpload={handleUpload} uploading={uploading} />
        </div>
      )}

      {documents.length === 0 ? (
        <div className="empty-state">
          <FileText size={40} className="text-muted" />
          <p className="text-secondary">No documents uploaded yet.</p>
          <p className="text-sm text-muted">
            Upload a PDF to get started with RAG.
          </p>
        </div>
      ) : (
        <div className="documents-table-wrapper card">
          <table className="documents-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Date</th>
                <th>Size</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {documents.map((doc) => {
                const badge = STATUS_BADGE[doc.status] || STATUS_BADGE.uploaded;
                return (
                  <tr key={doc._id}>
                    <td className="doc-name">
                      <FileText size={16} className="text-muted" />
                      {doc.originalName || doc.name}
                    </td>
                    <td className="text-sm text-secondary">
                      {formatDate(doc.createdAt || doc.uploadDate)}
                    </td>
                    <td className="text-sm text-secondary">
                      {formatSize(doc.fileSize || doc.size)}
                    </td>
                    <td>
                      <span className={`badge ${badge.className}`}>
                        <span className={`status-dot ${badge.dotClass}`} />
                        {badge.label}
                      </span>
                    </td>
                    <td className="doc-actions">
                      {doc.status === 'ready' && (
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => navigate(`/chat/${doc._id}`)}
                        >
                          <MessageSquare size={14} />
                          Chat
                        </button>
                      )}
                      <button
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDelete(doc._id)}
                      >
                        <Trash2 size={14} />
                        Delete
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
