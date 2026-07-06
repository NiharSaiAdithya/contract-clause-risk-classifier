import type {
  ClassifyResponse,
  ClausesResponse,
  CompareResponse,
  DocumentSummary,
  UploadResponse,
} from "./types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed with status ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function uploadDocument(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${BASE_URL}/documents/upload`, {
    method: "POST",
    body: formData,
  });
  return handleResponse<UploadResponse>(response);
}

export async function classifyDocument(documentId: number): Promise<ClassifyResponse> {
  const response = await fetch(`${BASE_URL}/documents/${documentId}/classify`, {
    method: "POST",
  });
  return handleResponse<ClassifyResponse>(response);
}

export async function getClauses(documentId: number): Promise<ClausesResponse> {
  const response = await fetch(`${BASE_URL}/documents/${documentId}/clauses`);
  return handleResponse<ClausesResponse>(response);
}

export async function listDocuments(): Promise<DocumentSummary[]> {
  const response = await fetch(`${BASE_URL}/documents`);
  return handleResponse<DocumentSummary[]>(response);
}

export async function compareDocuments(idA: number, idB: number): Promise<CompareResponse> {
  const response = await fetch(`${BASE_URL}/documents/${idA}/compare/${idB}`);
  return handleResponse<CompareResponse>(response);
}

export function reportDownloadUrl(documentId: number): string {
  return `${BASE_URL}/documents/${documentId}/report`;
}
