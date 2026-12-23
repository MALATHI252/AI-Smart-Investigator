
import { useState, useRef, useEffect, useCallback } from 'react';
import axios from 'axios';
import Documents from './Documents';
import ReactMarkdown from 'react-markdown';

import {
  FileText,
  Calculator,
  Globe,
  Plus,
  Search,
  Settings,
  ArrowUp,
  LoaderCircle,
  CheckCircle,
  ExternalLink,
  Bot,
  User,
  Paperclip,
  Lightbulb,
  Home,
  X
} from 'lucide-react';

import './App.css';

const API_URL = 'http://127.0.0.1:8000/api';

function App() {
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [activePage, setActivePage] = useState('investigation');
  const [messages, setMessages] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [documentsLoading, setDocumentsLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState('');

  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  // Refresh uploaded documents
  const fetchDocuments = useCallback(async () => {
    try {
      const response = await axios.get(`${API_URL}/documents/`);
      setDocuments(response.data);
    } catch (err) {
      console.error('Unable to load documents:', err);
    } finally {
      setDocumentsLoading(false);
    }
  }, []);

  // Load documents when application starts
  useEffect(() => {
    const controller = new AbortController();

    axios.get(`${API_URL}/documents/`, {
      signal: controller.signal
    })
      .then(response => {
        setDocuments(response.data);
      })
      .catch(err => {
        if (!axios.isCancel(err)) {
          console.error('Unable to load documents:', err);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setDocumentsLoading(false);
        }
      });

    return () => {
      controller.abort();
    };
  }, []);

  // Scroll to latest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: 'smooth',
      block: 'end'
    });
  }, [messages, loading]);

  // Start new conversation
  const handleNewChat = () => {
    setMessages([]);
    setQuestion('');
    setError('');
    setUploadMessage('');
    setActivePage('investigation');
  };

  // Upload document using paperclip
  const handleFileUpload = async (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    const allowedExtensions = ['pdf', 'docx', 'txt'];
    const extension = file.name.split('.').pop().toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      setUploadMessage('Please select a PDF, DOCX or TXT file.');
      event.target.value = '';
      return;
    }

    const formData = new FormData();
    const title = file.name.replace(/\.[^/.]+$/, '');

    formData.append('title', title);
    formData.append('file', file);

    setUploading(true);
    setUploadMessage('');
    setError('');

    try {
      await axios.post(
        `${API_URL}/documents/upload/`,
        formData
      );

      setUploadMessage(`${file.name} uploaded successfully!`);

      await fetchDocuments();

    } catch (err) {
      console.error('Document upload error:', err);

      const responseError = err.response?.data;

      setUploadMessage(
        responseError?.error ||
        responseError?.file?.[0] ||
        responseError?.title?.[0] ||
        'Document upload failed. Please try again.'
      );
    } finally {
      setUploading(false);
      event.target.value = '';
    }
  };

  // Send question to Django backend
  const handleInvestigate = async (customQuestion) => {
    const currentQuestion = (customQuestion ?? question).trim();

    if (!currentQuestion || loading) return;

    setMessages(previous => [
      ...previous,
      {
        role: 'user',
        content: currentQuestion
      }
    ]);

    setQuestion('');
    setLoading(true);
    setError('');

    try {
      const response = await axios.post(
        `${API_URL}/investigate/`,
        {
          question: currentQuestion
        }
      );

      setMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          data: response.data
        }
      ]);

    } catch (err) {
      console.error('Investigation error:', err);

      setError(
        err.response?.data?.error ||
        'Unable to connect to the backend. Check whether Django is running.'
      );
    } finally {
      setLoading(false);
    }
  };

  // Suggested questions
  const suggestions = [
    {
      icon: <FileText size={18} />,
      title: "What is TechNova's leave policy?",
      question: "What is TechNova's leave policy?"
    },
    {
      icon: <Calculator size={18} />,
      title: 'Calculate 45 * 8,000',
      question: 'Calculate 45 * 8,000 and tell me the result.'
    },
    {
      icon: <Globe size={18} />,
      title: 'What are the latest AI trends?',
      question: 'What are the latest trends in AI automation?'
    },
    {
      icon: <FileText size={18} />,
      title: 'Compare our policy with industry',
      question: 'Compare our policy with industry standards.'
    },
    {
      icon: <Globe size={18} />,
      title: 'Plan a 3 day trip to Kerala',
      question: 'Plan a 3 day trip to Kerala.'
    }
  ];

  // Assistant summary
  const getAssistantSummary = (data) => {
    return data.answer ||
      'I have completed the investigation. Here are the results:';
  };

  // Display compact document source references.
  // The full document findings are already included in the Markdown answer.
  const renderKnowledgeBase = (results) => {
    if (!Array.isArray(results) || results.length === 0) {
      return <p>No relevant document sources found.</p>;
    }

    return (
      <div className="source-list">
        {results.map((document, index) => (
          <div className="source-list-item" key={document.id || document.title || index}>
            <FileText size={17} />
            <span>{document.title || document.document || 'Uploaded document'}</span>
            <small>Knowledge base</small>
          </div>
        ))}
      </div>
    );
  };

  // Display calculator results
  const renderCalculator = (result) => {
    if (result === null || result === undefined) {
      return <p>No calculation result available.</p>;
    }

    if (typeof result === 'object') {
      return (
        <div className="calculator-result">
          <div>
            <small>Calculation</small>
            <p>{result.expression}</p>

            <h3>
              {typeof result.result === 'number'
                ? result.result.toLocaleString('en-IN')
                : result.result
              } {result.unit || ''}
            </h3>
          </div>
        </div>
      );
    }

    return (
      <div className="calculator-result">
        <div>
          <small>Calculation Result</small>
          <h3>
            {typeof result === 'number'
              ? result.toLocaleString('en-IN')
              : String(result)}
          </h3>
        </div>
      </div>
    );
  };

  // Display compact web source references.
  // Search snippets are already summarized in the Markdown answer.
  const renderWebSearch = (results) => {
    if (!Array.isArray(results) || results.length === 0) {
      return <p>No web sources found.</p>;
    }

    return (
      <div className="source-list">
        {results.map((item, index) => (
          <div className="source-list-item" key={item.url || item.title || index}>
            <Globe size={17} />
            <span>{item.title || 'Web source'}</span>
            {item.url && (
              <a
                href={item.url}
                target="_blank"
                rel="noopener noreferrer"
              >
                Visit website <ExternalLink size={14} />
              </a>
            )}
          </div>
        ))}
      </div>
    );
  };

  // Display assistant response
  const renderAssistantResponse = (data) => {
    const selectedTools = data.selected_tools || [];
    const results = data.results || {};

    return (
      <div className="assistant-response">

        <div className="tool-indicator">
          <CheckCircle size={16} />

          <span>
            Used: {
              selectedTools.map(tool =>
                tool.replace(/_/g, ' ')
              ).join(' + ') || 'Investigation'
            }
          </span>
        </div>

        {/* Render assistant answer as Markdown */}
        <div className="assistant-summary">
          <ReactMarkdown>
            {getAssistantSummary(data).replace(/\\([#*])/g, '$1')}
          </ReactMarkdown>
        </div>

        {Object.entries(results).map(([tool, result]) => (
          <div className="tool-result-section" key={tool}>

            {tool === 'knowledge_base' &&
              renderKnowledgeBase(result)}

            {tool === 'calculator' &&
              renderCalculator(result)}

            {tool === 'web_search' &&
              renderWebSearch(result)}

          </div>
        ))}

      </div>
    );
  };

  return (
    <div className="app-container">

      {/* TOP HEADER */}
      <header className="top-header">

        <div className="header-brand">

          <div className="header-logo">
            <Search size={42} strokeWidth={3} />
          </div>

          <div>
            <h1>AI Smart Investigator</h1>
            <p>
              Search Documents • Calculate • Explore the Web
            </p>
          </div>

        </div>

        <nav className="header-navigation">

          <button
            className={activePage === 'investigation' ? 'nav-active' : ''}
            onClick={() => setActivePage('investigation')}
          >
            <Home size={19} />
            Home
          </button>

          <button
            className={activePage === 'documents' ? 'nav-active' : ''}
            onClick={() => {
              setActivePage('documents');
              fetchDocuments();
            }}
          >
            <FileText size={19} />
            Documents
          </button>

          <button
            className={activePage === 'about' ? 'nav-active' : ''}
            onClick={() => setActivePage('about')}
          >
            <Settings size={19} />
            About
          </button>

          <button
            className="nav-new-chat"
            onClick={handleNewChat}
          >
            <Plus size={19} />
            New Chat
          </button>

        </nav>
      </header>

      {/* MAIN BODY */}
      <div className="main-layout">

        {/* LEFT KNOWLEDGE BASE */}
        <aside className="knowledge-sidebar">

          <div className="knowledge-heading">
            <h2>Your Knowledge Base</h2>

            <p>
              <CheckCircle size={22} />

              {documentsLoading
                ? 'Loading documents...'
                : `${documents.length} documents loaded`}
            </p>
          </div>

          {/* Uploaded documents */}
          <div className="sidebar-document-list">

            {documents.length === 0 && !documentsLoading && (
              <p className="empty-documents">
                No documents uploaded yet.
              </p>
            )}

            {documents.map(doc => (
              <div className="sidebar-document" key={doc.id}>

                <div className="pdf-icon">
                  <FileText size={25} />
                </div>

                <div className="sidebar-document-info">
                  <strong>{doc.title}</strong>

                  <small>
                    {doc.file?.split('.').pop()?.toUpperCase() || 'Document'}
                  </small>
                </div>

              </div>
            ))}

          </div>

          {/* Upload documents */}
          <button
            className="upload-documents-button"
            onClick={() => {
              setActivePage('documents');
              fetchDocuments();
            }}
          >
            <Plus size={20} />
            Upload Documents
          </button>

          {/* Example questions */}
          <div className="sidebar-examples">

            <h3>
              <Lightbulb size={22} />
              Try These Examples
            </h3>

            {suggestions.map(item => (
              <button
                key={item.title}
                disabled={loading}
                onClick={() => {
                  setActivePage('investigation');
                  handleInvestigate(item.question);
                }}
              >
                {item.title}
              </button>
            ))}

          </div>

        </aside>

        {/* RIGHT MAIN AREA */}
        <main className="main-content">

          {/* INVESTIGATION PAGE */}
          {activePage === 'investigation' && (

            <section className="chat-page">

              <div className="chat-messages">

                {/* Welcome screen */}
                {messages.length === 0 && (
                  <div className="chat-welcome">

                    <div className="welcome-icon">
                      <Bot size={40} />
                    </div>

                    <h2>
                      Welcome to AI Smart Investigator
                    </h2>

                    <p>
                      Search your documents, calculate values
                      and explore current information online.
                    </p>

                  </div>
                )}

                {/* Conversation */}
                {messages.map((message, index) => (
                  <div
                    className={`chat-message ${
                      message.role === 'user'
                        ? 'user-message'
                        : 'assistant-message'
                    }`}
                    key={index}
                  >

                    <div className="message-avatar">
                      {message.role === 'user'
                        ? <User size={22} />
                        : <Bot size={25} />}
                    </div>

                    <div className="message-content">

                      {message.role === 'user'
                        ? <p>{message.content}</p>
                        : renderAssistantResponse(message.data)}

                    </div>

                  </div>
                ))}

                {/* Loading */}
                {loading && (
                  <div className="chat-message assistant-message">

                    <div className="message-avatar">
                      <Bot size={24} />
                    </div>

                    <div className="loading-message">
                      <LoaderCircle size={19} />
                      Investigating your question...
                    </div>

                  </div>
                )}

                <div ref={messagesEndRef} />

              </div>

              {/* Error */}
              {error && (
                <div className="error-message">
                  {error}
                </div>
              )}

              {/* Upload status */}
              {uploadMessage && (
                <div className="upload-status">
                  <span>{uploadMessage}</span>

                  <button onClick={() => setUploadMessage('')}>
                    <X size={16} />
                  </button>
                </div>
              )}

              {/* CHAT INPUT */}
              <div className="chat-input-container">

                <div className="chat-input-box">

                  {/* Paperclip upload button */}
                  <button
                    type="button"
                    className="attachment-button"
                    title="Upload a document"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploading}
                  >
                    {uploading
                      ? <LoaderCircle size={21} />
                      : <Paperclip size={21} />}
                  </button>

                  <input
                    type="file"
                    ref={fileInputRef}
                    accept=".pdf,.docx,.txt"
                    hidden
                    onChange={handleFileUpload}
                  />

                  <textarea
                    value={question}
                    onChange={e => setQuestion(e.target.value)}
                    placeholder="Ask anything... (e.g., calculate something, search for latest news)"
                    rows={1}
                    onKeyDown={e => {
                      if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        handleInvestigate();
                      }
                    }}
                  />

                  <button
                    className="send-button"
                    onClick={() => handleInvestigate()}
                    disabled={loading || !question.trim()}
                  >
                    {loading
                      ? <LoaderCircle size={21} />
                      : <ArrowUp size={23} />}
                  </button>

                </div>

              </div>

            </section>
          )}

          {/* DOCUMENT MANAGEMENT */}
          {activePage === 'documents' && (
            <Documents />
          )}

          {/* ABOUT PAGE */}
          {activePage === 'about' && (

            <div className="about-page">

              <h2>About AI Smart Investigator</h2>

              <p>
                An intelligent research assistant that combines
                document search, calculations and web search.
              </p>

              <div>
                <FileText />
                <h3>Knowledge Base</h3>
                <p>
                  Search information from uploaded documents.
                </p>
              </div>

              <div>
                <Calculator />
                <h3>Calculator</h3>
                <p>
                  Perform calculations and numerical comparisons.
                </p>
              </div>

              <div>
                <Globe />
                <h3>Web Search</h3>
                <p>
                  Explore current information from the web.
                </p>
              </div>

            </div>
          )}

        </main>

      </div>
    </div>
  );
}

export default App;
