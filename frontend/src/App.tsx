import { useEffect, useState } from "react";
import {
  classifyDocument,
  compareDocuments,
  getClauses,
  listDocuments,
  reportDownloadUrl,
  uploadDocument,
} from "./api";
import { SummaryBar } from "./components/SummaryBar";
import { RiskSummary } from "./components/RiskSummary";
import { ClauseList } from "./components/ClauseList";
import { UploadPanel } from "./components/UploadPanel";
import { DocumentList } from "./components/DocumentList";
import { ComparisonView } from "./components/ComparisonView";
import { ThemeToggle, type Theme } from "./components/ThemeToggle";
import type { ClauseData, CompareResponse, DocumentSummary } from "./types";
import "./App.css";

type Stage =
  | "idle"
  | "uploading"
  | "uploaded"
  | "classifying"
  | "dashboard"
  | "error"
  | "comparing";

const THEME_STORAGE_KEY = "theme";

function getInitialTheme(): Theme {
  const stored = localStorage.getItem(THEME_STORAGE_KEY);
  if (stored === "light" || stored === "dark") return stored;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function App() {
  const [theme, setTheme] = useState<Theme>(getInitialTheme);
  const [stage, setStage] = useState<Stage>("idle");
  const [documentId, setDocumentId] = useState<number | null>(null);
  const [clauseCount, setClauseCount] = useState<number | null>(null);
  const [clauses, setClauses] = useState<ClauseData[]>([]);
  const [summary, setSummary] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [compareResult, setCompareResult] = useState<CompareResponse | null>(null);

  const refreshDocuments = async () => {
    try {
      setDocuments(await listDocuments());
    } catch {
      // Document list is a convenience, not critical to the main flow -- ignore fetch errors.
    }
  };

  useEffect(() => {
    refreshDocuments();
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_STORAGE_KEY, theme);
  }, [theme]);

  const reset = () => {
    setStage("idle");
    setDocumentId(null);
    setClauseCount(null);
    setClauses([]);
    setSummary(null);
    setError(null);
    setCompareResult(null);
  };

  const handleFileSelected = async (file: File) => {
    setStage("uploading");
    setError(null);
    try {
      const result = await uploadDocument(file);
      setDocumentId(result.document_id);
      setClauseCount(result.clause_count);
      setStage("uploaded");
      refreshDocuments();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
      setStage("error");
    }
  };

  const handleClassify = async () => {
    if (documentId === null) return;
    setStage("classifying");
    setError(null);
    try {
      await classifyDocument(documentId);
      const result = await getClauses(documentId);
      setClauses(result.clauses);
      setSummary(result.summary);
      setStage("dashboard");
      refreshDocuments();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Classification failed");
      setStage("error");
    }
  };

  const handleCompare = async (idA: number, idB: number) => {
    setError(null);
    try {
      setCompareResult(await compareDocuments(idA, idB));
      setStage("comparing");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed");
      setStage("error");
    }
  };

  return (
    <div className="app-shell">
      <header className="app-header">
        <h1>Contract Clause Risk Classifier</h1>
        <div className="app-header-actions">
          {stage !== "idle" && (
            <button className="reset-button" onClick={reset}>
              Start over
            </button>
          )}
          <ThemeToggle
            theme={theme}
            onToggle={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
          />
        </div>
      </header>

      {stage === "idle" && (
        <>
          <UploadPanel onFileSelected={handleFileSelected} disabled={false} />
          <DocumentList documents={documents} onCompare={handleCompare} />
        </>
      )}

      {stage === "uploading" && <p className="status-text">Uploading and parsing document...</p>}

      {stage === "uploaded" && (
        <div className="status-panel">
          <p className="status-text">
            Parsed {clauseCount} clause{clauseCount === 1 ? "" : "s"}.
          </p>
          <button className="primary-button" onClick={handleClassify}>
            Classify Document
          </button>
        </div>
      )}

      {stage === "classifying" && (
        <p className="status-text">
          Classifying {clauseCount} clause{clauseCount === 1 ? "" : "s"}... this can take a few
          minutes.
        </p>
      )}

      {stage === "error" && (
        <div className="status-panel">
          <p className="status-text error-text">{error}</p>
          <button className="primary-button" onClick={reset}>
            Try again
          </button>
        </div>
      )}

      {stage === "dashboard" && (
        <>
          <RiskSummary summary={summary} />
          <SummaryBar clauses={clauses} />
          {documentId !== null && (
            <a className="primary-button export-link" href={reportDownloadUrl(documentId)}>
              Export PDF Report
            </a>
          )}
          <ClauseList clauses={clauses} />
        </>
      )}

      {stage === "comparing" && compareResult && <ComparisonView result={compareResult} />}
    </div>
  );
}

export default App;
