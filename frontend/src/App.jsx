
import { useState } from 'react';
import axios from 'axios';
import Documents from './Documents';

import {
  FileText,
  Calculator,
  Globe,
  Plus,
  Menu,
  Sparkles,
  ArrowUp,
  LoaderCircle,
  CheckCircle,
  ExternalLink
} from 'lucide-react';

import './App.css';

function App() {
  const [question, setQuestion] = useState('');
  const [response, setResponse] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [activePage, setActivePage] = useState('investigation');

  // Send question to Django backend
  const handleInvestigate = async () => {
    if (!question.trim()) {
      setError('Please enter a question.');
      return;
    }

    setLoading(true);
    setError('');
    setResponse(null);

    try {
      const result = await axios.post(
        'http://127.0.0.1:8000/api/investigate/',
        { question }
      );

      setResponse(result.data);

    } catch (err) {
      setError(
        err.response?.data?.error ||
        'Unable to connect to the backend.'
      );

    } finally {
      setLoading(false);
    }
  };

  // Suggested questions
  const suggestions = [
    {
      icon: <FileText />,
      title: 'Knowledge Base',
      description: 'Search uploaded company documents',
      question: "What is TechNova's leave policy?"
    },
    {
      icon: <Calculator />,
      title: 'Calculator',
      description: 'Perform calculations instantly',
      question: 'Calculate 8000 * 45'
    },
    {
      icon: <Globe />,
      title: 'Web Search',
      description: 'Find current information online',
      question: 'What are the latest AI automation trends?'
    }
  ];

  // Display Knowledge Base results
  const renderKnowledgeBase = (documents) => {
    if (!Array.isArray(documents) || documents.length === 0) {
      return <p>No relevant information found in uploaded documents.</p>;
    }

    return documents.map((document, index) => (
      <div className="result-card" key={`${document.title}-${index}`}>
        <div className="result-card-heading">
          <FileText size={20} />
          <h4>{document.title}</h4>
        </div>

        {Array.isArray(document.matched_content) ? (
          <ul className="matched-content">
            {document.matched_content.map((paragraph, paragraphIndex) => (
              <li key={paragraphIndex}>{paragraph}</li>
            ))}
          </ul>
        ) : (
          <p>{document.content || 'No content available.'}</p>
        )}
      </div>
    ));
  };

  // Display Calculator results
  const renderCalculator = (result) => {
    if (result === null || result === undefined) {
      return <p>No calculation result available.</p>;
    }

    return (
      <div className="calculator-result">
        <Calculator size={22} />
        <div>
          <small>Calculation Result</small>
          <h3>
            {typeof result === 'object'
              ? JSON.stringify(result)
              : String(result)}
          </h3>
        </div>
      </div>
    );
  };

  // Display Web Search results
  const renderWebSearch = (results) => {
    if (!Array.isArray(results) || results.length === 0) {
      return <p>No web search results found.</p>;
    }

    return results.map((item, index) => (
      <div className="result-card web-result" key={index}>
        <div className="result-card-heading">
          <Globe size={20} />
          <h4>{item.title || 'Search Result'}</h4>
        </div>

        <p>{item.snippet || 'No description available.'}</p>

        {item.url && (
          <a
            href={item.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            Visit website <ExternalLink size={15} />
          </a>
        )}
      </div>
    ));
  };

  return (
    <div className="app-container">

      {/* Sidebar */}
      <aside className="sidebar">

        <div className="brand">
          <div className="brand-icon">
            <Sparkles />
          </div>
          <h2>AI Investigator</h2>
        </div>

        <button
          className="new-chat"
          onClick={() => {
            setQuestion('');
            setResponse(null);
            setError('');
            setActivePage('investigation');
          }}
        >
          <Plus size={18} />
          New Investigation
        </button>

        <div className="sidebar-section">
          <p>WORKSPACE</p>

          <div
            className={`sidebar-link ${
              activePage === 'investigation' ? 'active' : ''
            }`}
            onClick={() => setActivePage('investigation')}
          >
            <Sparkles size={18} />
            Investigation
          </div>

          <div
            className={`sidebar-link ${
              activePage === 'documents' ? 'active' : ''
            }`}
            onClick={() => setActivePage('documents')}
          >
            <FileText size={18} />
            Documents
          </div>
        </div>

        <div className="sidebar-footer">
          <div className="user-avatar">M</div>
          <div>
            <strong>My Workspace</strong>
            <small>AI Research Assistant</small>
          </div>
        </div>

      </aside>

      {/* Main Content */}
      <main className="main-content">

        <header className="topbar">
          <button className="menu-button">
            <Menu />
          </button>

          <span>
            {activePage === 'investigation'
              ? 'Investigation Workspace'
              : 'Document Management'}
          </span>
        </header>

        {/* Investigation Page */}
        {activePage === 'investigation' && (
          <>
            <section className="welcome-section">

              <div className="welcome-icon">
                <Sparkles size={30} />
              </div>

              <h1>AI Smart Investigator</h1>

              <p>
                Investigate anything using your documents,
                calculations and real-time web research.
              </p>

            </section>

            {/* Question Input */}
            <section className="search-section">

              <textarea
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask anything... What would you like to investigate?"
                rows={4}
              />

              <div className="search-bottom">

                <span>
                  Powered by multiple investigation tools
                </span>

                <button
                  className="investigate-button"
                  onClick={handleInvestigate}
                  disabled={loading || !question.trim()}
                >
                  {loading ? 'Investigating...' : 'Investigate'}

                  {loading ? (
                    <LoaderCircle size={18} />
                  ) : (
                    <ArrowUp size={18} />
                  )}
                </button>

              </div>

            </section>

            {/* Error */}
            {error && (
              <div className="error-message">
                {error}
              </div>
            )}

            {/* Investigation Results */}
            {response && (
              <section className="result-section">

                <div className="results-heading">
                  <Sparkles size={23} />
                  <h2>Investigation Results</h2>
                </div>

                <div className="question-result">
                  <h3>Question</h3>
                  <p>{response.question}</p>
                </div>

                <div className="tools-result">
                  <h3>Selected Tools</h3>

                  <div className="selected-tools">
                    {response.selected_tools?.map((tool) => (
                      <span key={tool}>
                        <CheckCircle size={15} />
                        {tool.replace('_', ' ')}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="tool-results">
                  <h3>Results</h3>

                  {Object.entries(response.results || {}).map(
                    ([tool, result]) => (
                      <div className="tool-result-section" key={tool}>

                        <h3>
                          {tool === 'knowledge_base' && <FileText />}
                          {tool === 'calculator' && <Calculator />}
                          {tool === 'web_search' && <Globe />}

                          {tool.replace('_', ' ')}
                        </h3>

                        {tool === 'knowledge_base' &&
                          renderKnowledgeBase(result)}

                        {tool === 'calculator' &&
                          renderCalculator(result)}

                        {tool === 'web_search' &&
                          renderWebSearch(result)}

                      </div>
                    )
                  )}
                </div>

              </section>
            )}

            {/* Suggested Tools */}
            <section className="tools-section">

              <h3>Explore investigation tools</h3>

              <div className="tool-grid">

                {suggestions.map((tool) => (
                  <div
                    className="tool-card"
                    key={tool.title}
                    onClick={() => setQuestion(tool.question)}
                  >
                    <div className="tool-icon">
                      {tool.icon}
                    </div>

                    <h4>{tool.title}</h4>
                    <p>{tool.description}</p>

                  </div>
                ))}

              </div>

            </section>

            <footer className="page-footer">
              AI Smart Investigator · Your intelligent research workspace
            </footer>
          </>
        )}

        {/* Documents Page */}
        {activePage === 'documents' && (
          <Documents />
        )}

      </main>
    </div>
  );
}

export default App;
