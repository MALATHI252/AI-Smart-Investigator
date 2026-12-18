import { useState } from 'react';
import axios from 'axios';
import { Upload, FileText, CheckCircle, AlertCircle } from 'lucide-react';
function Documents() {
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const handleUpload = async () => {
    if (!file || !title.trim()) {
      setError('Please enter a title and select a file.');
      return;
    }
    const formData = new FormData();
    formData.append('title', title);
    formData.append('file', file);
    setLoading(true);
    setMessage('');
    setError('');
    try {
      const response = await axios.post(
        'http://127.0.0.1:8000/api/documents/upload/',
        formData
      );
      setMessage(response.data.message);
      setTitle('');
      setFile(null);
    } catch (err) {
      setError(
        err.response?.data?.error ||
        JSON.stringify(err.response?.data) ||
        'Document upload failed.'
      );
    } finally {
      setLoading(false);
    }
  };
  return (
    <div className="documents-page">
      <h2>Knowledge Base Documents</h2>
      <p>Upload company documents for investigation.</p>
      <div className="upload-card">
        <FileText size={35} />
        <label>Document Title</label>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Enter document title"
        />
        <label>Select Document</label>
        <input
          type="file"
          accept=".pdf,.docx,.txt"
          onChange={(e) => setFile(e.target.files[0] || null)}
        />
        {file && <p>Selected: {file.name}</p>}
        <button
          onClick={handleUpload}
          disabled={loading}
        >
          <Upload size={17} />
          {loading ? 'Uploading...' : 'Upload Document'}
        </button>
        {message && (
          <p className="success-message">
            <CheckCircle size={17} /> {message}
          </p>
        )}
        {error && (
          <p className="error-message">
            <AlertCircle size={17} /> {error}
          </p>
        )}
      </div>
    </div>
  );
}
export default Documents;
