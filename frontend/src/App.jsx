
import { useState, useRef, useEffect } from 'react';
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
  ExternalLink,
  Bot,
  User,
  Paperclip
} from 'lucide-react';

import './App.css';

function App() {
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [activePage, setActivePage] = useState('investigation');
  const [messages, setMessages] = useState([]);

  const messagesEndRef = useRef(null);

  // Automatically scroll to the latest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: 'smooth',
      block: 'end'
    });
  }, [messages, loading, activePage]);

  // Send question to Django backend
  const handleInvestigate = async (customQuestion) => {
    const currentQuestion = (customQuestion ?? question).trim();

    if (!currentQuestion || loading) {
      return;
    }

    const userMessage = {
      role: 'user',
      content: currentQuestion
    };

    setMessages((previousMessages) => [
      ...previousMessages,
      userMessage
    ]);

    setQuestion('');
    setLoading(true);
    setError('');

    try {
      const result = await axios.post(
        'http://127.0.0.1:8000/api/investigate/',
        { question: currentQuestion }
      );

      const assistantMessage = {
        role: 'assistant',
        data: result.data
      };

      setMessages((previousMessages) => [
        ...previousMessages,
        assistantMessage
      ]);

    } catch (err) {
      console.error('Investigation error:', err);

      setError(
        err.response?.data?.error ||
        'Unable to connect to the backend.'
      );

    } finally {
      setLoading(false);
    }
  };

  // Start a new investigation
  const handleNewChat = () => {
    setMessages([]);
    setQuestion('');
    setError('');
    setActivePage('investigation');
  };

  // Suggested questions
  const suggestions = [
    {
      icon: <FileText />,
      title: 'Knowledge Base',
      question: "What is TechNova's leave policy?"
    },
    {
      icon: <Calculator />,
      title: 'Calculator',
      question: 'Calculate 8000 * 45'
    },
    {
      icon: <Globe />,
      title: 'Web Search',
      question: 'What are the latest AI automation trends?'
    }
  ];

  // Display the backend-generated answer
  const getAssistantSummary = (data) => {
    return data.answer ||
      'I have completed the investigation. Here are the results:';
  };

  // Display Knowledge Base results
  const renderKnowledgeBase = (documents) => {
    if (!Array.isArray(documents) || documents.length === 0) {
      return (
        <p>No relevant information found in uploaded documents.</p>
      );
    }

    return documents.map((document, index) => (
      <div
        className="result-card"
        key={`${document.title}-${index}`}
      >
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

    if (typeof result === 'object') {
      return (
        <div className="calculator-result">
          <Calculator size={22} />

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
        <Calculator size={22} />

        <div>
          <small>Calculation Result</small>

          <h3>
            {typeof result === 'number'
              ? result.toLocaleString('en-IN')
              : String(result)
            }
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

  // Display assistant response
  const renderAssistantResponse = (data) => {
    const selectedTools = data.selected_tools || [];
    const results = data.results || {};

    return (
      <div className="assistant-response">

        {/* Main conversational answer */}
        <p className="assistant-summary">
          {getAssistantSummary(data)}
        </p>

        {/* Tools used */}
        <div className="tool-indicator">
          <CheckCircle size={15} />

          <span>
            Used: {
              selectedTools.map((tool) =>
                tool.replace('_', ' ')
              ).join(' + ') || 'Investigation'
            }
          </span>
        </div>

        {/* Tool results */}
        {Object.entries(results).map(([tool, result]) => (
          <div className="tool-result-section" key={tool}>

            <h3>
              {tool === 'knowledge_base' && <FileText size={19} />}
              {tool === 'calculator' && <Calculator size={19} />}
              {tool === 'web_search' && <Globe size={19} />}

              {tool.replace(/_/g, ' ')}
            </h3>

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
          onClick={handleNewChat}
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

        {/* Sample questions */}
        <div className="sidebar-examples">
          <h4>Try these examples</h4>

          {suggestions.map((item) => (
            <button
              key={item.title}
              onClick={() => {
                setActivePage('investigation');
                setQuestion(item.question);
              }}
            >
              {item.title}
            </button>
          ))}

          <button
            onClick={() => {
              setActivePage('investigation');
              setQuestion(
                'Calculate the company training expenditure if 45 employees receive 8000 each.'
              );
            }}
          >
            Training expenditure
          </button>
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
              ? 'AI Smart Investigator'
              : 'Document Management'}
          </span>
        </header>

        {/* Investigation Chat Page */}
        {activePage === 'investigation' && (
          <section className="chat-page">

            {/* Welcome screen */}
            {messages.length === 0 && (
              <div className="chat-welcome">

                <div className="welcome-icon">
                  <Sparkles size={30} />
                </div>

                <h1>AI Smart Investigator</h1>

                <p>
                  Search your documents, perform calculations
                  and explore current information online.
                </p>

                <div className="welcome-tools">
                  <div>
                    <FileText />
                    <span>Knowledge Base</span>
                  </div>

                  <div>
                    <Calculator />
                    <span>Calculator</span>
                  </div>

                  <div>
                    <Globe />
                    <span>Web Search</span>
                  </div>
                </div>

              </div>
            )}

            {/* Conversation */}
            <div className="chat-messages">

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
                      ? <User size={19} />
                      : <Bot size={19} />}
                  </div>

                  <div className="message-content">
                    {message.role === 'user'
                      ? <p>{message.content}</p>
                      : renderAssistantResponse(message.data)}
                  </div>

                </div>
              ))}

              {/* Loading indicator */}
              {loading && (
                <div className="chat-message assistant-message">

                  <div className="message-avatar">
                    <Bot size={19} />
                  </div>

                  <div className="loading-message">
                    <LoaderCircle size={18} />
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

            {/* Message Input */}
            <div className="chat-input-container">

              <div className="chat-input-box">

                <Paperclip size={19} />

                <textarea
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask anything... calculate something, search documents or find latest news."
                  rows={1}
                  onKeyDown={(e) => {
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
                    ? <LoaderCircle size={20} />
                    : <ArrowUp size={20} />}
                </button>

              </div>

              <small>
                AI Smart Investigator can use your documents,
                calculator and web search.
              </small>

            </div>

          </section>
        )}

        {/* Documents Page */}
        {activePage === 'documents' && <Documents />}

      </main>

    </div>
  );
}

export default App;
