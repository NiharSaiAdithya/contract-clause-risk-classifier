export interface UploadResponse {
  document_id: number;
  clause_count: number;
  status: string;
}

export interface ClassificationInfo {
  clause_type: string;
  confidence: number;
}

export interface ShapToken {
  token: string;
  shap_value: number;
}

export type RiskLevel = "low" | "medium" | "high";

export interface ClauseData {
  id: number;
  order_index: number;
  text: string;
  start_offset: number;
  end_offset: number;
  classification: ClassificationInfo | null;
  risk_level: RiskLevel | null;
  risk_rationale: string | null;
  risk_recommendation: string | null;
  shap: ShapToken[] | null;
}

export interface ClausesResponse {
  document_id: number;
  status: string;
  summary: string | null;
  clauses: ClauseData[];
}

export interface ClassifyResult {
  clause_id: number;
  clause_type: string;
  confidence: number;
  risk_level: RiskLevel | null;
}

export interface ClassifyResponse {
  document_id: number;
  clause_count: number;
  results: ClassifyResult[];
}

export interface DocumentSummary {
  id: number;
  filename: string;
  status: string;
  uploaded_at: string;
  clause_count: number;
}

export interface ComparisonRow {
  clause_type: string;
  risk_a: RiskLevel | null;
  risk_b: RiskLevel | null;
  status: "both" | "only_in_a" | "only_in_b";
  risk_changed: boolean;
}

export interface CompareResponse {
  document_a: { id: number; filename: string };
  document_b: { id: number; filename: string };
  comparison: ComparisonRow[];
}
