import { useEffect, useState, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';

// Custom inline SVG icons
const IconMic = () => (
  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path><path d="M19 10v1a7 7 0 0 1-14 0v-1"></path><line x1="12" y1="19" x2="12" y2="22"></line></svg>
);

const IconPlus = () => (
  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>
);

const IconSend = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>
);

const IconLock = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
);

const IconUnlock = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 9.9-1"></path></svg>
);

const IconMoon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>
);

const IconSun = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line></svg>
);

const IconGraph = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>
);

function App() {
  const dispatch = useDispatch();
  const interactions = useSelector((state) => state.interactions);

  const [form, setForm] = useState({
    hcp_name: '',
    interaction_type: 'Meeting',
    interaction_date: '2025-04-19', // Default matching screenshot starting values
    interaction_time: '19:36',
    attendees: '',
    topics_discussed: '',
    materials_shared: [],
    samples_distributed: [],
    sentiment: 'Neutral',
    outcomes: '',
    follow_up_actions: '',
    follow_up_date: '',
    summary: '',
  });

  const [chatInput, setChatInput] = useState('');
  const [messages, setMessages] = useState([
    {
      sender: 'assistant',
      text: 'Log interaction details here (e.g., "Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure") or ask for help.'
    }
  ]);

  const [isTyping, setIsTyping] = useState(false);
  const [logs, setLogs] = useState([]);
  const [showLogs, setShowLogs] = useState(true);
  const [manualEdit, setManualEdit] = useState(false);
  const [darkMode, setDarkMode] = useState(false);
  const [updatedFields, setUpdatedFields] = useState({});

  const chatEndRef = useRef(null);

  const loadInteractions = async () => {
    try {
      const res = await fetch('/api/interactions');
      const data = await res.json();
      dispatch({ type: 'SET_INTERACTIONS', payload: data });
    } catch (err) {
      console.error("Failed to load interactions:", err);
    }
  };

  useEffect(() => {
    loadInteractions();
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const handleManualSubmit = async (event) => {
    if (event) event.preventDefault();
    if (!form.hcp_name) {
      alert("HCP Name is required to save.");
      return;
    }

    try {
      const res = await fetch('/api/interactions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      });
      const data = await res.json();
      if (data.status === 'success') {
        setMessages(prev => [
          ...prev,
          { sender: 'assistant', text: `Saved interaction for **${form.hcp_name}** successfully.` }
        ]);
        handleClearForm();
        loadInteractions();
      } else {
        alert("Failed to save interaction.");
      }
    } catch (err) {
      alert("Error saving interaction.");
    }
  };

  const handleClearForm = () => {
    setForm({
      hcp_name: '',
      interaction_type: 'Meeting',
      interaction_date: '',
      interaction_time: '',
      attendees: '',
      topics_discussed: '',
      materials_shared: [],
      samples_distributed: [],
      sentiment: 'Neutral',
      outcomes: '',
      follow_up_actions: '',
      follow_up_date: '',
      summary: '',
    });
  };

  const handleChatSend = async (customMsg = null) => {
    const query = customMsg || chatInput;
    if (!query.trim()) return;

    // Add user message to history
    setMessages(prev => [...prev, { sender: 'user', text: query }]);
    if (!customMsg) setChatInput('');
    setIsTyping(true);

    try {
      const res = await fetch('/api/agent/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: query, current_form: form }),
      });
      
      if (!res.ok) {
        throw new Error("Server error");
      }

      const data = await res.json();
      
      const agentMsg = data.agent_response || "Action completed.";
      const newForm = data.updated_form || form;
      const executionLogs = data.logs || [];

      // Determine which fields were modified by the AI to trigger flash styling
      const changed = {};
      Object.keys(newForm).forEach(key => {
        // Compare arrays
        if (Array.isArray(newForm[key])) {
          if (JSON.stringify(newForm[key]) !== JSON.stringify(form[key])) {
            changed[key] = true;
          }
        } else if (newForm[key] !== form[key]) {
          changed[key] = true;
        }
      });
      setUpdatedFields(changed);
      setTimeout(() => {
        setUpdatedFields({});
      }, 1600);

      // Update state
      setForm(newForm);
      setMessages(prev => [...prev, { sender: 'assistant', text: agentMsg }]);
      setLogs(executionLogs);
      
      // If a database submit was triggered, refresh the registry list
      if (data.tool_name === 'submit_form' && !agentMsg.includes("Cannot submit")) {
        loadInteractions();
      }
    } catch (error) {
      console.error(error);
      setMessages(prev => [
        ...prev,
        { sender: 'system', text: "Error: Could not connect to AI Assistant. Please check if backend is running." }
      ]);
    } finally {
      setIsTyping(false);
    }
  };

  const handleAddMaterial = () => {
    if (!manualEdit) return;
    const material = prompt("Enter material name:");
    if (material && material.trim()) {
      setForm(prev => ({
        ...form,
        materials_shared: [...prev.materials_shared, material.trim()]
      }));
    }
  };

  const handleAddSample = () => {
    if (!manualEdit) return;
    const sample = prompt("Enter sample name:");
    if (sample && sample.trim()) {
      setForm(prev => ({
        ...form,
        samples_distributed: [...prev.samples_distributed, sample.trim()]
      }));
    }
  };

  const handleRemoveMaterial = (index) => {
    if (!manualEdit) return;
    setForm(prev => ({
      ...form,
      materials_shared: prev.materials_shared.filter((_, i) => i !== index)
    }));
  };

  const handleRemoveSample = (index) => {
    if (!manualEdit) return;
    setForm(prev => ({
      ...form,
      samples_distributed: prev.samples_distributed.filter((_, i) => i !== index)
    }));
  };

  const handleSuggestionClick = (msg) => {
    handleChatSend(msg);
  };

  const renderMessageText = (text) => {
    if (!text) return '';
    const parts = text.split(/(\*\*[^*]+\*\*)/g);
    return parts.map((part, idx) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={idx}>{part.slice(2, -2)}</strong>;
      }
      return part;
    });
  };

  return (
    <div className={`app-shell ${darkMode ? 'dark-theme' : ''}`}>
      {/* Header Panel */}
      <header className="app-header">
        <div className="header-title-area">
          <h1>Log HCP Interaction</h1>
          <p>Pharma Sales AI Co-Pilot Dashboard</p>
        </div>
        <div className="header-controls">
          <button className="dark-mode-toggle" onClick={() => setDarkMode(!darkMode)}>
            {darkMode ? <IconSun /> : <IconMoon />}
            {darkMode ? 'Light Theme' : 'Dark Theme'}
          </button>
          <div className="sync-switch">
            <span style={{ fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
              {manualEdit ? <IconUnlock /> : <IconLock />} Override Form Lock
            </span>
            <label className="switch" style={{ width: '36px', height: '18px' }}>
              <input type="checkbox" checked={manualEdit} onChange={(e) => setManualEdit(e.target.checked)} />
              <span className="slider" style={{ borderRadius: '18px' }}></span>
            </label>
          </div>
        </div>
      </header>

      {/* Main split grid */}
      <div className="split-layout">
        
        {/* Left Side Panel: Form details */}
        <section className="panel">
          <div className="panel-header">
            <h2>Interaction Details</h2>
            <button type="button" className="btn-plain" onClick={handleClearForm}>
              Clear Workspace
            </button>
          </div>
          <div className="panel-body">
            <div className="form-row">
              {/* HCP Name */}
              <div className={`field-group ${updatedFields.hcp_name ? 'ai-flash-highlight' : ''}`}>
                <label>HCP Name</label>
                <input
                  type="text"
                  value={form.hcp_name}
                  onChange={(e) => setForm({ ...form, hcp_name: e.target.value })}
                  placeholder="Search or select HCP..."
                  readOnly={!manualEdit}
                />
                {updatedFields.hcp_name && <span className="ai-badge">AI</span>}
              </div>

              {/* Interaction Type */}
              <div className={`field-group ${updatedFields.interaction_type ? 'ai-flash-highlight' : ''}`}>
                <label>Interaction Type</label>
                <select
                  value={form.interaction_type}
                  onChange={(e) => setForm({ ...form, interaction_type: e.target.value })}
                  disabled={!manualEdit}
                >
                  <option value="Meeting">Meeting</option>
                  <option value="Call">Call</option>
                  <option value="Visit">Visit</option>
                  <option value="Email">Email</option>
                </select>
                {updatedFields.interaction_type && <span className="ai-badge">AI</span>}
              </div>
            </div>

            <div className="form-row">
              {/* Date */}
              <div className={`field-group ${updatedFields.interaction_date ? 'ai-flash-highlight' : ''}`}>
                <label>Date</label>
                <input
                  type="date"
                  value={form.interaction_date}
                  onChange={(e) => setForm({ ...form, interaction_date: e.target.value })}
                  readOnly={!manualEdit}
                />
                {updatedFields.interaction_date && <span className="ai-badge">AI</span>}
              </div>

              {/* Time */}
              <div className={`field-group ${updatedFields.interaction_time ? 'ai-flash-highlight' : ''}`}>
                <label>Time</label>
                <input
                  type="time"
                  value={form.interaction_time}
                  onChange={(e) => setForm({ ...form, interaction_time: e.target.value })}
                  readOnly={!manualEdit}
                />
                {updatedFields.interaction_time && <span className="ai-badge">AI</span>}
              </div>
            </div>

            {/* Attendees */}
            <div className={`field-group full-width ${updatedFields.attendees ? 'ai-flash-highlight' : ''}`}>
              <label>Attendees</label>
              <input
                type="text"
                value={form.attendees}
                onChange={(e) => setForm({ ...form, attendees: e.target.value })}
                placeholder="Enter names or search..."
                readOnly={!manualEdit}
              />
              {updatedFields.attendees && <span className="ai-badge">AI</span>}
            </div>

            {/* Topics Discussed */}
            <div className={`field-group full-width ${updatedFields.topics_discussed ? 'ai-flash-highlight' : ''}`}>
              <label>Topics Discussed</label>
              <textarea
                value={form.topics_discussed}
                onChange={(e) => setForm({ ...form, topics_discussed: e.target.value })}
                placeholder="Enter key discussion points..."
                rows="3"
                readOnly={!manualEdit}
              />
              <div className="voice-note-btn">
                <div className="voice-wave">
                  <span></span><span></span><span></span><span></span>
                </div>
                Summarize from Voice Note (Requires Consent)
              </div>
              {updatedFields.topics_discussed && <span className="ai-badge">AI</span>}
            </div>

            {/* Materials Shared section */}
            <div className="full-width">
              <div className="list-section-header">
                <label style={{ fontValues: 'inherit', fontWeight: 600, fontSize: '0.85rem' }}>Materials Shared</label>
                <button type="button" className="btn-plain" onClick={handleAddMaterial} disabled={!manualEdit}>
                  Search/Add
                </button>
              </div>
              <div className={`list-box ${updatedFields.materials_shared ? 'ai-flash-highlight' : ''}`}>
                {form.materials_shared.length === 0 ? (
                  <span>No materials added.</span>
                ) : (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {form.materials_shared.map((item, idx) => (
                      <span key={idx} className="list-item-chip">
                        {item}
                        {manualEdit && <button type="button" onClick={() => handleRemoveMaterial(idx)}>×</button>}
                      </span>
                    ))}
                  </div>
                )}
                {updatedFields.materials_shared && <span className="ai-badge">AI</span>}
              </div>
            </div>

            {/* Samples Distributed section */}
            <div className="full-width">
              <div className="list-section-header">
                <label style={{ fontValues: 'inherit', fontWeight: 600, fontSize: '0.85rem' }}>Samples Distributed</label>
                <button type="button" className="btn-plain" onClick={handleAddSample} disabled={!manualEdit}>
                  Add Sample
                </button>
              </div>
              <div className={`list-box ${updatedFields.samples_distributed ? 'ai-flash-highlight' : ''}`}>
                {form.samples_distributed.length === 0 ? (
                  <span>No samples added.</span>
                ) : (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {form.samples_distributed.map((item, idx) => (
                      <span key={idx} className="list-item-chip">
                        {item}
                        {manualEdit && <button type="button" onClick={() => handleRemoveSample(idx)}>×</button>}
                      </span>
                    ))}
                  </div>
                )}
                {updatedFields.samples_distributed && <span className="ai-badge">AI</span>}
              </div>
            </div>

            {/* Sentiment Radio Buttons */}
            <div className={`field-group full-width ${updatedFields.sentiment ? 'ai-flash-highlight' : ''}`}>
              <label>Observed/Inferred HCP Sentiment</label>
              <div className="sentiment-radios">
                <label className="radio-label">
                  <input
                    type="radio"
                    name="sentiment"
                    value="Positive"
                    checked={form.sentiment === 'Positive'}
                    onChange={() => manualEdit && setForm({ ...form, sentiment: 'Positive' })}
                    disabled={!manualEdit}
                  />
                  Positive
                </label>
                <label className="radio-label">
                  <input
                    type="radio"
                    name="sentiment"
                    value="Neutral"
                    checked={form.sentiment === 'Neutral'}
                    onChange={() => manualEdit && setForm({ ...form, sentiment: 'Neutral' })}
                    disabled={!manualEdit}
                  />
                  Neutral
                </label>
                <label className="radio-label">
                  <input
                    type="radio"
                    name="sentiment"
                    value="Negative"
                    checked={form.sentiment === 'Negative'}
                    onChange={() => manualEdit && setForm({ ...form, sentiment: 'Negative' })}
                    disabled={!manualEdit}
                  />
                  Negative
                </label>
              </div>
              {updatedFields.sentiment && <span className="ai-badge">AI</span>}
            </div>

            {/* Outcomes */}
            <div className={`field-group full-width ${updatedFields.outcomes ? 'ai-flash-highlight' : ''}`}>
              <label>Outcomes</label>
              <textarea
                value={form.outcomes}
                onChange={(e) => setForm({ ...form, outcomes: e.target.value })}
                placeholder="Key outcomes or agreements..."
                rows="2"
                readOnly={!manualEdit}
              />
              {updatedFields.outcomes && <span className="ai-badge">AI</span>}
            </div>

            {/* Follow-up Actions */}
            <div className={`field-group full-width ${updatedFields.follow_up_actions ? 'ai-flash-highlight' : ''}`}>
              <label>Follow-up Actions</label>
              <textarea
                value={form.follow_up_actions}
                onChange={(e) => setForm({ ...form, follow_up_actions: e.target.value })}
                placeholder="Enter next steps or tasks..."
                rows="2"
                readOnly={!manualEdit}
              />
              {updatedFields.follow_up_actions && <span className="ai-badge">AI</span>}
            </div>

            {/* AI Suggested Follow-ups */}
            <div className="suggested-section">
              <h4>AI Suggested Follow-ups</h4>
              <div className="suggestion-item" onClick={() => handleSuggestionClick("Schedule follow-up meeting in 2 weeks")}>
                + Schedule follow-up meeting in 2 weeks
              </div>
              <div className="suggestion-item" onClick={() => handleSuggestionClick("Add OncoBoost Phase III PDF to materials shared")}>
                + Send OncoBoost Phase III PDF
              </div>
              <div className="suggestion-item" onClick={() => handleSuggestionClick("Add Dr. Sharma to advisory board invite list in follow-up actions")}>
                + Add Dr. Sharma to advisory board invite list
              </div>
            </div>

            {/* Submit button when manual override is enabled */}
            {manualEdit && (
              <button type="button" className="btn-accent" style={{ width: 'fit-content' }} onClick={handleManualSubmit}>
                Save Interaction Record
              </button>
            )}
          </div>
        </section>

        {/* Right Side Panel: AI Assistant */}
        <section className="panel" style={{ height: 'fit-content' }}>
          <div className="panel-header">
            <h2>AI Assistant</h2>
          </div>
          <div className="chat-container">
            <div className="chat-history">
              {messages.map((msg, idx) => (
                <div key={idx} className={`chat-bubble ${msg.sender}`}>
                  {renderMessageText(msg.text)}
                </div>
              ))}
              {isTyping && (
                <div className="typing-indicator">
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                </div>
              )}
              <div ref={chatEndRef} />
            </div>

            {/* AI suggestion guidance instruction box */}
            <div className="quick-instruction-card" style={{ margin: '8px 16px 0 16px' }}>
              <strong>Prompt Suggestions:</strong> Try clicking below or typing commands to fill, edit, or submit the form on the left panel.
            </div>

            {/* Mini prompt chips for faster interaction */}
            <div style={{ display: 'flex', gap: '8px', padding: '8px 16px', overflowX: 'auto' }}>
              <button className="btn-pill" onClick={() => handleSuggestionClick("Today I met with Dr. Smith and discussed Product X efficiency. The sentiment was positive, and I shared the brochures.")}>
                Log new interaction
              </button>
              <button className="btn-pill" onClick={() => handleSuggestionClick("Actually, the name was Dr. John, and the sentiment was negative.")}>
                Edit specific fields
              </button>
              <button className="btn-pill" onClick={() => handleSuggestionClick("Save this interaction details to database.")}>
                Submit Form
              </button>
            </div>

            {/* Chat inputs */}
            <div className="chat-input-row">
              <textarea
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleChatSend();
                  }
                }}
                placeholder="Describe interaction..."
              />
              <button className="btn-accent" onClick={() => handleChatSend()}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  Log <IconSend />
                </div>
              </button>
            </div>
          </div>
        </section>
      </div>

      {/* Retro trace logs */}
      <section className="logs-section">
        <div className="logs-section-header" onClick={() => setShowLogs(!showLogs)}>
          <h3><IconGraph /> LangGraph Execution Trace Logs</h3>
          <span style={{ fontSize: '0.8rem', color: '#38bdf8', cursor: 'pointer' }}>
            {showLogs ? 'Collapse ▾' : 'Expand Trace ▲'}
          </span>
        </div>
        {showLogs && (
          <div className="logs-body">
            {logs.length === 0 ? (
              <div style={{ color: '#64748b' }}>Waiting for user commands... Trace logs will register after agent call.</div>
            ) : (
              logs.map((log, idx) => (
                <div key={idx} style={{ lineHeight: 1.4 }}>
                  <span style={{ color: '#6366f1', marginRight: '8px' }}>&gt;</span> {log}
                </div>
              ))
            )}
          </div>
        )}
      </section>

      {/* Interactions list */}
      <section className="registry-section">
        <h2>Logged Interactions Registry ({interactions.length})</h2>
        <div className="registry-grid">
          {interactions.length === 0 ? (
            <div className="empty-registry">
              No HCP interactions have been logged to the database yet. Use the AI Chat assistant to submit your first record.
            </div>
          ) : (
            interactions.map((item) => (
              <article key={item.id} className="registry-card">
                <div className="card-title-row">
                  <span className="card-title">{item.hcp_name}</span>
                  <span className={`badge-sentiment ${item.sentiment ? item.sentiment.toLowerCase() : 'neutral'}`}>
                    {item.sentiment || 'Neutral'}
                  </span>
                </div>

                <div className="card-grid-meta">
                  <div>📅 Date: {item.interaction_date || 'N/A'}</div>
                  <div>🕒 Time: {item.interaction_time || 'N/A'}</div>
                  <div>👥 Attendees: {item.attendees || 'None'}</div>
                  <div>📝 Type: {item.interaction_type || 'N/A'}</div>
                </div>

                {item.topics_discussed && (
                  <div>
                    <strong style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Topics Discussed:</strong>
                    <div style={{ fontSize: '0.88rem', marginTop: '2px' }}>{item.topics_discussed}</div>
                  </div>
                )}

                {item.materials_shared && item.materials_shared.length > 0 && (
                  <div>
                    <strong style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Materials Shared:</strong>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginTop: '4px' }}>
                      {item.materials_shared.map((mat, i) => (
                        <span key={i} className="list-item-chip" style={{ fontSize: '0.75rem', padding: '2px 6px' }}>
                          {mat}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {item.outcomes && (
                  <div className="card-desc-box">
                    <strong>Outcomes:</strong> {item.outcomes}
                  </div>
                )}

                <div className="card-footer">
                  <span>ID: #{item.id} • Follow-up: {item.follow_up_date || 'None'}</span>
                  <button className="btn-pill" style={{ padding: '3px 8px', fontSize: '0.72rem' }} onClick={() => {
                    setForm({
                      hcp_name: item.hcp_name,
                      interaction_type: item.interaction_type || 'Meeting',
                      interaction_date: item.interaction_date || '',
                      interaction_time: item.interaction_time || '',
                      attendees: item.attendees || '',
                      topics_discussed: item.topics_discussed || '',
                      materials_shared: item.materials_shared || [],
                      samples_distributed: item.samples_distributed || [],
                      sentiment: item.sentiment || 'Neutral',
                      outcomes: item.outcomes || '',
                      follow_up_actions: item.follow_up_actions || '',
                      follow_up_date: item.follow_up_date || '',
                      summary: item.summary || '',
                    });
                    setMessages(prev => [
                      ...prev,
                      { sender: 'assistant', text: `Loaded interaction record **#${item.id}** for **${item.hcp_name}** back into form. You can now use AI commands to edit it.` }
                    ]);
                  }}>
                    Load to Form
                  </button>
                </div>
              </article>
            ))
          )}
        </div>
      </section>
    </div>
  );
}

export default App;
