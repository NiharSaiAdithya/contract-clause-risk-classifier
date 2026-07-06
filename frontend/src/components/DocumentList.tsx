import { useState } from "react";
import type { DocumentSummary } from "../types";

export function DocumentList({
  documents,
  onCompare,
}: {
  documents: DocumentSummary[];
  onCompare: (idA: number, idB: number) => void;
}) {
  const [selected, setSelected] = useState<number[]>([]);

  const toggle = (id: number) => {
    setSelected((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  };

  if (documents.length === 0) return null;

  return (
    <div className="document-list">
      <h2>Previously Uploaded</h2>
      <ul>
        {documents.map((doc) => (
          <li key={doc.id} className="document-list-item">
            <label>
              <input
                type="checkbox"
                checked={selected.includes(doc.id)}
                onChange={() => toggle(doc.id)}
              />
              {doc.filename} — {doc.clause_count} clauses ({doc.status})
            </label>
          </li>
        ))}
      </ul>
      <button
        className="primary-button"
        disabled={selected.length !== 2}
        onClick={() => onCompare(selected[0], selected[1])}
      >
        Compare Selected
      </button>
    </div>
  );
}
