import { useState } from "react";
import { api, setToken } from "./api.js";

function Login({ onDone }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [registering, setRegistering] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    try {
      if (registering) {
        await api("/api/auth/register", {
          method: "POST",
          body: { email, password },
        });
      }
      const result = await api("/api/auth/login", {
        method: "POST",
        body: { email, password },
      });
      setToken(result.access_token);
      onDone();
    } catch (requestError) {
      setError(requestError.message);
    }
  };

  return (
    <div className="auth-layout">
      <section className="auth-intro">
        <div className="brand-mark brand-mark-large">PX</div>
        <p className="eyebrow">DOCUMENT PRIVACY WORKSPACE</p>
        <h1>Understand exposure. Protect what matters.</h1>
        <p>
          PRIVEX analyzes sensitive information and contextual combinations in
          documents, then previews data-minimizing transformations.
        </p>
        <div className="auth-feature-list">
          <span><i className="feature-dot dot-blue" /> Sensitive entity detection</span>
          <span><i className="feature-dot dot-amber" /> Contextual uniqueness indicators</span>
          <span><i className="feature-dot dot-teal" /> Anonymization previews</span>
        </div>
      </section>

      <section className="panel auth-panel">
        <div className="panel-heading">
          <p className="eyebrow">SECURE WORKSPACE</p>
          <h2>{registering ? "Create your account" : "Welcome back"}</h2>
          <p className="muted">Sign in to start a private document analysis session.</p>
        </div>
        <form onSubmit={submit} className="form-stack">
          <label className="field-label" htmlFor="login-email">Email address</label>
          <input
            id="login-email"
            className="form-control"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@organization.edu"
          />
          <label className="field-label" htmlFor="login-password">Password</label>
          <input
            id="login-password"
            className="form-control"
            type="password"
            autoComplete={registering ? "new-password" : "current-password"}
            minLength={registering ? 10 : undefined}
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder={registering ? "At least 10 characters" : "Enter your password"}
          />
          {error && <p role="alert" className="alert alert-error">{error}</p>}
          <button className="button button-primary button-wide" type="submit">
            {registering ? "Create account & sign in" : "Sign in"}
            <span aria-hidden="true">→</span>
          </button>
        </form>
        <div className="auth-switch">
          <span>{registering ? "Already have an account?" : "New to PRIVEX?"}</span>
          <button
            type="button"
            className="text-button"
            onClick={() => { setRegistering(!registering); setError(""); }}
          >
            {registering ? "Sign in" : "Create an account"}
          </button>
        </div>
        <p className="privacy-note"><span aria-hidden="true">●</span> Document text is processed by the PRIVEX API and is not retained by this interface.</p>
      </section>
    </div>
  );
}

function MetricCard({ label, value, detail, tone, icon }) {
  return (
    <article className="metric-card">
      <div className="metric-top">
        <span className="metric-label">{label}</span>
        <span className={`metric-icon ${tone}`} aria-hidden="true">{icon}</span>
      </div>
      <strong className="metric-value">{value}</strong>
      <span className="metric-detail">{detail}</span>
    </article>
  );
}

function Dashboard({ scanCount, result, onAnalyze }) {
  const contextualRisk = result?.contextual_risk;
  const score = contextualRisk?.risk_score;
  const riskValue = score === null || score === undefined ? "—" : `${score}/100`;
  const riskTone = score === null || score === undefined
    ? "tone-blue"
    : score >= 60 ? "tone-red" : score >= 30 ? "tone-amber" : "tone-teal";

  return (
    <>
      <div className="page-heading-row">
        <div>
          <p className="eyebrow">OVERVIEW</p>
          <h1>Privacy exposure dashboard</h1>
          <p className="muted">A live view of the analyses in your current session.</p>
        </div>
        <button className="button button-primary" onClick={onAnalyze}>
          <span aria-hidden="true">＋</span> Analyze a document
        </button>
      </div>

      <div className="metric-grid">
        <MetricCard
          label="Session scans"
          value={scanCount}
          detail="Successful analyses this session"
          tone="tone-blue"
          icon="↗"
        />
        <MetricCard
          label="Detected entities"
          value={result?.entities?.length ?? "—"}
          detail={result ? "In the latest analysis" : "Run a scan to see results"}
          tone="tone-amber"
          icon="◇"
        />
        <MetricCard
          label="Contextual indicator"
          value={riskValue}
          detail={contextualRisk?.status ?? "Requires a reference population"}
          tone={riskTone}
          icon="◎"
        />
        <MetricCard
          label="Transformation"
          value={result?.recommended_transformation ? "Ready" : result ? "Baseline" : "—"}
          detail={result?.recommended_transformation ? "Recommendation available" : "Anonymization preview"}
          tone="tone-teal"
          icon="✓"
        />
      </div>

      <section className="panel dashboard-panel">
        <div className="panel-heading panel-heading-inline">
          <div>
            <h2>{result ? "Latest document analysis" : "Start with a document"}</h2>
            <p className="muted">
              {result
                ? "Review the latest exposure summary or open the full analysis."
                : "Paste text or upload a file to inspect sensitive entities and contextual exposure."}
            </p>
          </div>
          {result && <span className="status-pill status-info">Analysis complete</span>}
        </div>
        {result ? (
          <div className="latest-summary">
            <div className="summary-stat">
              <span className="summary-label">Baseline exposure</span>
              <strong>{result.risk.score}/100 <span>({result.risk.level})</span></strong>
              <p>{result.risk.explanation}</p>
            </div>
            <div className="summary-stat">
              <span className="summary-label">Graph & combinations</span>
              <strong>{result.graph.nodes.length} <span>entities</span> · {result.graph.edges.length} <span>links</span></strong>
              <p>{result.combinations.length} contextual combinations identified.</p>
            </div>
            <button className="button button-secondary" onClick={onAnalyze}>Open analysis <span aria-hidden="true">→</span></button>
          </div>
        ) : (
          <div className="empty-state">
            <div className="empty-state-icon" aria-hidden="true">▤</div>
            <div>
              <strong>Your analysis workspace is ready</strong>
              <p>Supported formats: TXT, CSV, PDF, and DOCX. You can also paste text directly.</p>
            </div>
            <button className="button button-secondary" onClick={onAnalyze}>Open analyzer <span aria-hidden="true">→</span></button>
          </div>
        )}
      </section>

      <p className="disclaimer">
        Contextual uniqueness is an exact-match research indicator based on the reference population you provide—not a calibrated probability or a guarantee of anonymity.
      </p>
    </>
  );
}

function Analyzer({ onResult, result }) {
  const [text, setText] = useState("Name: Sample Person, Age: 34, Department: Civil, Email: sample@example.com");
  const [populationText, setPopulationText] = useState("");
  const [targetK, setTargetK] = useState(5);
  const [level, setLevel] = useState("standard");
  const [file, setFile] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const population = () => {
    if (!populationText.trim()) return [];
    const parsed = JSON.parse(populationText);
    if (!Array.isArray(parsed)) throw new Error("Reference population must be a JSON array.");
    return parsed;
  };

  const analyze = async (uploadFile) => {
    setBusy(true);
    setError("");
    try {
      const records = population();
      let response;
      if (uploadFile) {
        const form = new FormData();
        form.append("file", file);
        form.append("population_json", JSON.stringify(records));
        form.append("target_k", String(targetK));
        form.append("level", level);
        response = await api("/api/documents/upload", { method: "POST", form });
      } else {
        response = await api("/api/analyze/pii", {
          method: "POST",
          body: { text, population: records, target_k: Number(targetK), level },
        });
      }
      onResult(response);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="page-heading-row">
        <div>
          <p className="eyebrow">DOCUMENT ANALYZER</p>
          <h1>Analyze privacy exposure</h1>
          <p className="muted">Scan text or supported files for sensitive entities and contextual combinations.</p>
        </div>
        <span className="status-pill status-secure"><span aria-hidden="true">●</span> Secure analysis</span>
      </div>

      <div className="analyzer-grid">
        <section className="panel">
          <div className="panel-heading">
            <h2>Document input</h2>
            <p className="muted">Paste text or choose a TXT, CSV, PDF, or DOCX file.</p>
          </div>
          <label className="field-label" htmlFor="document-text">Document text</label>
          <textarea
            id="document-text"
            className="form-control text-input"
            value={text}
            onChange={(event) => { setText(event.target.value); setFile(null); }}
            placeholder="Paste document text here..."
          />
          <div className="input-divider"><span>OR UPLOAD A DOCUMENT</span></div>
          <label className="upload-zone" htmlFor="document-file">
            <span className="upload-icon" aria-hidden="true">↑</span>
            <strong>{file ? file.name : "Choose a file to scan"}</strong>
            <span>{file ? `${(file.size / 1024).toFixed(1)} KB · Ready to analyze` : "PDF, DOCX, CSV, or TXT"}</span>
            <input
              id="document-file"
              type="file"
              accept=".txt,.csv,.pdf,.docx"
              onChange={(event) => setFile(event.target.files?.[0] || null)}
            />
          </label>
          <div className="form-actions">
            <span className="privacy-note"><span aria-hidden="true">●</span> No document text is stored in this interface.</span>
            <button className="button button-primary" onClick={() => analyze(Boolean(file))} disabled={busy || (!file && !text.trim())}>
              {busy ? "Analyzing…" : file ? "Scan document" : "Analyze text"}
              {!busy && <span aria-hidden="true">→</span>}
            </button>
          </div>
        </section>

        <section className="panel options-panel">
          <div className="panel-heading">
            <p className="eyebrow">OPTIONAL CONTEXT</p>
            <h2>Uniqueness assessment</h2>
            <p className="muted">Compare detected quasi-identifiers with a reference population you are authorized to use.</p>
          </div>
          <label className="field-label" htmlFor="population-json">Reference population (JSON array)</label>
          <textarea
            id="population-json"
            className="form-control population-input"
            value={populationText}
            onChange={(event) => setPopulationText(event.target.value)}
            placeholder={'[{"DEPARTMENT":"Computer Science","CLASSROOM":"A-204","SEAT_ROW":"3","SEAT_COL":"4"}]'}
          />
          <p className="field-help">Leave empty to skip population-relative uniqueness analysis. Use records you have permission to process.</p>
          <div className="option-row">
            <div>
              <label className="field-label" htmlFor="target-k">Minimum matching records (k)</label>
              <p className="field-help">Target group size for recommendations.</p>
            </div>
            <input id="target-k" className="form-control compact-control" type="number" min="2" max="100" value={targetK} onChange={(event) => setTargetK(event.target.value)} />
          </div>
          <div className="option-row">
            <div>
              <label className="field-label" htmlFor="anonymization-level">Baseline anonymization</label>
              <p className="field-help">Used for the transformation preview.</p>
            </div>
            <select id="anonymization-level" className="form-control compact-control" value={level} onChange={(event) => setLevel(event.target.value)}>
              {["basic", "standard", "strict"].map((item) => <option key={item} value={item}>{item[0].toUpperCase() + item.slice(1)}</option>)}
            </select>
          </div>
          <div className="privacy-callout">
            <strong>Research indicator, not a guarantee</strong>
            <p>Results depend on exact value matches, supported attributes, and the representativeness of the supplied population.</p>
          </div>
        </section>
      </div>

      {error && <p role="alert" className="alert alert-error">{error}</p>}
      {result ? <AnalysisResults result={result} /> : (
        <section className="panel results-placeholder">
          <div className="empty-state-icon" aria-hidden="true">◎</div>
          <div><h2>Analysis results will appear here</h2><p className="muted">Run an analysis to view the exposure score, entities, contextual risk, and transformation previews.</p></div>
        </section>
      )}
    </>
  );
}

function AnalysisResults({ result }) {
  const { risk, entities, graph, combinations, anonymized_preview: preview } = result;
  const contextualRisk = result.contextual_risk;
  const riskClass = risk.level?.toLowerCase().replace(/\s+/g, "-") || "unknown";

  return (
    <section className="results-section">
      <div className="results-title">
        <div><p className="eyebrow">LATEST RESULTS</p><h2>Exposure assessment</h2></div>
        <span className={`status-pill status-${riskClass}`}>{risk.level} · {risk.score}/100</span>
      </div>
      <div className="results-grid">
        <article className="panel result-card">
          <div className="result-card-heading"><span className="result-symbol tone-red">◎</span><div><h3>Baseline exposure</h3><span className="muted">Entity-count risk score</span></div></div>
          <strong className={`result-score score-${riskClass}`}>{risk.score}<small>/100</small></strong>
          <p>{risk.explanation}</p>
          <p className="field-help">{risk.disclaimer}</p>
        </article>
        <article className="panel result-card">
          <div className="result-card-heading"><span className="result-symbol tone-blue">◇</span><div><h3>Entities & relationships</h3><span className="muted">Detected in the document</span></div></div>
          <div className="entity-stats">
            <div><strong>{entities.length}</strong><span>Entities</span></div>
            <div><strong>{graph.nodes.length}</strong><span>Graph nodes</span></div>
            <div><strong>{graph.edges.length}</strong><span>Links</span></div>
            <div><strong>{combinations.length}</strong><span>Combinations</span></div>
          </div>
        </article>
      </div>

      <div className="results-grid results-grid-detail">
        <article className="panel">
          <div className="panel-heading"><h3>Detected entities</h3><p className="muted">Category, sensitivity, detection method, and confidence.</p></div>
          {entities.length ? (
            <div className="entity-list">
              {entities.map((entity, index) => (
                <div className="entity-row" key={`${entity.category}-${index}`}>
                  <span className="entity-category">{entity.category}</span>
                  <span className="entity-meta">{entity.sensitivity} · {entity.method}</span>
                  <span className="entity-confidence">{entity.confidence}</span>
                </div>
              ))}
            </div>
          ) : <p className="empty-inline">No entities were detected in this document.</p>}
        </article>
        <article className="panel">
          <div className="panel-heading"><h3>Contextual uniqueness</h3><p className="muted">Population-relative match indicator.</p></div>
          {contextualRisk ? (
            <div className="context-details">
              <span className="status-pill status-info">{contextualRisk.status}</span>
              <p>{contextualRisk.reason || contextualRisk.scope_note}</p>
              {contextualRisk.risk_score !== null && contextualRisk.risk_score !== undefined && (
                <div className="context-score"><strong>{contextualRisk.risk_score}/100</strong><span>{contextualRisk.matching_records} matching records of {contextualRisk.population_size}</span></div>
              )}
              {contextualRisk.ambiguous_categories?.length > 0 && <p className="field-help">Excluded ambiguous fields: {contextualRisk.ambiguous_categories.join(", ")}.</p>}
              {contextualRisk.recommendation && (
                <div className="recommendation">
                  <strong>Recommendation: {contextualRisk.recommendation.status}</strong>
                  {contextualRisk.recommendation.categories_to_transform.length > 0 && <p>Transform {contextualRisk.recommendation.categories_to_transform.join(", ")} to target at least {result.contextual_risk.target_k ?? "the requested"} matching records.</p>}
                </div>
              )}
              <p className="field-help">{contextualRisk.disclaimer || contextualRisk.scope_note}</p>
            </div>
          ) : <p className="empty-inline">No contextual assessment was returned for this analysis.</p>}
        </article>
      </div>

      <div className="results-grid results-grid-detail">
        <article className="panel">
          <div className="panel-heading"><h3>Baseline anonymization preview</h3><p className="muted">Transformation level: {preview.level}</p></div>
          <pre className="preview-text">{preview.text}</pre>
        </article>
        {result.recommended_transformation && (
          <article className="panel">
            <div className="panel-heading"><h3>Recommended transformation</h3><p className="muted">Targets: {result.recommended_transformation.categories.join(", ")}</p></div>
            <pre className="preview-text">{result.recommended_transformation.text}</pre>
          </article>
        )}
      </div>
    </section>
  );
}

function About() {
  return (
    <>
      <div className="page-heading-row">
        <div><p className="eyebrow">ABOUT PRIVEX</p><h1>Privacy analysis, with context</h1><p className="muted">A research prototype for document privacy exposure analysis.</p></div>
      </div>
      <section className="panel about-panel">
        <h2>What this workspace does</h2>
        <p>PRIVEX detects sensitive entities, groups them into contextual combinations, estimates baseline exposure, and previews selective transformations. When you provide a reference population, it can also estimate exact-match uniqueness for supported quasi-identifiers.</p>
        <div className="about-grid">
          <div><span className="about-number">01</span><h3>Detect</h3><p>Identify sensitive entities using regex and label heuristics, with an optional spaCy path.</p></div>
          <div><span className="about-number">02</span><h3>Assess</h3><p>Inspect entity combinations and compare supported attributes against an authorized reference population.</p></div>
          <div><span className="about-number">03</span><h3>Transform</h3><p>Preview basic, standard, or strict anonymization and recommendations for selected quasi-identifiers.</p></div>
        </div>
        <div className="privacy-callout"><strong>Research limitations</strong><p>The risk score is not a calibrated probability. Uniqueness depends on exact value matching, supported detected attributes, and the representativeness of the population you supply. Neither result guarantees anonymity.</p></div>
      </section>
    </>
  );
}

const navigation = [
  { id: "dashboard", label: "Dashboard", icon: "▦" },
  { id: "analyzer", label: "Analyze document", icon: "⌕" },
  { id: "about", label: "About PRIVEX", icon: "ⓘ" },
];

export default function App() {
  const [authed, setAuthed] = useState(false);
  const [activeView, setActiveView] = useState("dashboard");
  const [result, setResult] = useState(null);
  const [scanCount, setScanCount] = useState(0);
  const [logoutError, setLogoutError] = useState("");
  const [theme, setTheme] = useState("light");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const changeView = (view) => {
    setActiveView(view);
    setMobileMenuOpen(false);
  };

  const saveResult = (nextResult) => {
    setResult(nextResult);
    setScanCount((count) => count + 1);
  };

  const logout = async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
      setToken(null);
      setAuthed(false);
      setResult(null);
      setScanCount(0);
      setLogoutError("");
    } catch (requestError) {
      setLogoutError(requestError.message);
    }
  };

  if (!authed) {
    return <main className="auth-page" data-theme={theme}><Login onDone={() => setAuthed(true)} /></main>;
  }

  return (
    <div className="app-shell" data-theme={theme}>
      <header className="topbar">
        <div className="brand-group">
          <button className="icon-button mobile-menu-button" type="button" aria-label="Toggle navigation" aria-expanded={mobileMenuOpen} onClick={() => setMobileMenuOpen(!mobileMenuOpen)}>☰</button>
          <div className="brand-mark">PX</div>
          <div><strong className="brand-title">PRIVEX</strong><span className="brand-subtitle">Document privacy workspace</span></div>
        </div>
        <div className="topbar-actions">
          <span className="workspace-badge"><span aria-hidden="true">●</span> Private session</span>
          <button className="icon-button theme-button" type="button" onClick={() => setTheme(theme === "light" ? "dark" : "light")} aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}>
            {theme === "light" ? "☾" : "☀"}
          </button>
          <button className="button button-secondary logout-button" onClick={logout}>Sign out</button>
        </div>
      </header>
      {logoutError && <p role="alert" className="alert alert-error logout-alert">{logoutError}</p>}
      <div className="workspace">
        <aside className={`sidebar ${mobileMenuOpen ? "sidebar-open" : ""}`}>
          <div>
            <p className="nav-section-label">WORKSPACE</p>
            <nav aria-label="Main navigation">
              {navigation.map((item) => (
                <button
                  type="button"
                  key={item.id}
                  className={`nav-item ${activeView === item.id ? "nav-item-active" : ""}`}
                  aria-current={activeView === item.id ? "page" : undefined}
                  onClick={() => changeView(item.id)}
                >
                  <span className="nav-icon" aria-hidden="true">{item.icon}</span>{item.label}
                  {item.id === "analyzer" && scanCount > 0 && <span className="nav-count">{scanCount}</span>}
                </button>
              ))}
            </nav>
          </div>
          <div className="sidebar-note">
            <span className="sidebar-note-icon" aria-hidden="true">✓</span>
            <strong>Privacy first</strong>
            <p>Document content is not kept in browser storage.</p>
          </div>
        </aside>
        <main className="main-content">
          {activeView === "dashboard" && <Dashboard scanCount={scanCount} result={result} onAnalyze={() => changeView("analyzer")} />}
          {activeView === "analyzer" && <Analyzer onResult={saveResult} result={result} />}
          {activeView === "about" && <About />}
          <footer className="app-footer"><span>PRIVEX · Document Privacy Analysis</span><span>Research prototype</span></footer>
        </main>
      </div>
    </div>
  );
}
