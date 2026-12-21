
import { useEffect, useState } from 'react';
import axios from 'axios';
import {
  FileText,
  Upload,
  LoaderCircle,
  ExternalLink,
  Trash2
} from 'lucide-react';

const API_URL = 'http://127.0.0.1:8000/api';

function Documents() {
  const [title, setTitle] = useState('');
  const [file, setFile] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  // Fetch documents when the page loads
  useEffect(() => {
    const loadDocuments = async () => {
      try {
        const response = await axios.get(`${API_URL}/documents/`);
        setDocuments(response.data);
      } catch {
        setError('Unable to load documents.');
      } finally {
        setLoading(false);
      }
    };

    loadDocuments();
  }, []);

  // Refresh document list
  const fetchDocuments = async () => {
    try {
      const response = await axios.get(`${API_URL}/documents/`);
      setDocuments(response.data);
    } catch {
      setError('Unable to refresh documents.');
    } finally {
      setLoading(false);
    }
  };

  // Upload document
  const handleUpload = async (e) => {
    e.preventDefault();

    if (!title.trim() || !file) {
      setError('Please enter a title and select a file.');
      setMessage('');
      return;
    }

    const formData = new FormData();
    formData.append('title', title);
    formData.append('file', file);

    setUploading(true);
    setMessage('');
    setError('');

    try {
      await axios.post(
        `${API_URL}/documents/upload/`,
        formData
      );

      setMessage('Document uploaded successfully!');
      setTitle('');
      setFile(null);

      await fetchDocuments();

      e.target.reset();

    } catch (err) {
      setError(
        err.response?.data?.error ||
        'Document upload failed.'
      );
    } finally {
      setUploading(false);
    }
  };

  // Delete document
  const handleDelete = async (documentId) => {
    const confirmDelete = window.confirm(
      'Are you sure you want to delete this document?'
    );

    if (!confirmDelete) return;

    setError('');
    setMessage('');

    try {
      await axios.delete(
        `${API_URL}/documents/${documentId}/delete/`
      );

      setMessage('Document deleted successfully!');

      await fetchDocuments();

    } catch (err) {
      setError(
        err.response?.data?.error ||
        'Unable to delete document.'
      );
    }
  };

  return (
    <div className="documents-page">

      <h1>Document Management</h1>

      <p>
        Upload and manage your knowledge base documents.
      </p>

      {/* Upload Section */}
      <div className="upload-card">

        <h2>Upload Document</h2>

        <form onSubmit={handleUpload}>

          <input
            type="text"
            placeholder="Enter document title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />

          <input
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={(e) =>
              setFile(e.target.files[0] || null)
            }
          />

          <button type="submit" disabled={uploading}>

            {uploading ? (
              <>
                <LoaderCircle size={16} />
                Uploading...
              </>
            ) : (
              <>
                <Upload size={16} />
                Upload Document
              </>
            )}

          </button>

        </form>

        {message && (
          <p className="success-message">
            {message}
          </p>
        )}

        {error && (
          <p className="error-message">
            {error}
          </p>
        )}

      </div>

      {/* Uploaded Documents Section */}
      <div className="document-list">

        <h2>
          Uploaded Documents ({documents.length})
        </h2>

        {loading ? (

          <p>Loading documents...</p>

        ) : documents.length === 0 ? (

          <p>No documents uploaded yet.</p>

        ) : (

          documents.map((doc) => (

            <div className="document-item" key={doc.id}>

              <div className="document-info">

                <FileText size={22} />

                <div>

                  <h3>{doc.title}</h3>

                  <p>
                    Uploaded:{' '}
                    {new Date(
                      doc.uploaded_at
                    ).toLocaleDateString()}
                  </p>

                </div>

              </div>

              {/* View and Delete Actions */}
              <div className="document-actions">

                <a
                  href={`http://127.0.0.1:8000${doc.file}`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  View <ExternalLink size={15} />
                </a>

                <button
                  type="button"
                  className="delete-button"
                  onClick={() => handleDelete(doc.id)}
                >
                  <Trash2 size={16} />
                  Delete
                </button>

              </div>

            </div>

          ))

        )}

      </div>

    </div>
  );
}

export default Documents;