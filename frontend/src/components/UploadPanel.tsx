import { useRef } from "react";

export function UploadPanel({
  onFileSelected,
  disabled,
}: {
  onFileSelected: (file: File) => void;
  disabled: boolean;
}) {
  const inputRef = useRef<HTMLInputElement>(null);

  return (
    <div className="upload-panel">
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.docx"
        disabled={disabled}
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) onFileSelected(file);
        }}
      />
      <p className="upload-hint">Upload a contract (PDF or DOCX) to classify its clauses.</p>
    </div>
  );
}
