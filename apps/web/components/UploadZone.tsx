// Upload flow (presigned PUT to storage) is Phase 4/5 work (spec §15) --
// this establishes the component boundary and file-selection UI only.

"use client";

import { useState } from "react";

export function UploadZone({ onFileSelected }: { onFileSelected?: (file: File) => void }) {
  const [fileName, setFileName] = useState<string | null>(null);

  return (
    <label className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded border border-dashed border-gray-300 p-8 text-sm text-gray-500 hover:border-gray-400">
      <span>{fileName ?? "Click to select a .docx manuscript"}</span>
      <input
        type="file"
        accept=".docx"
        className="hidden"
        onChange={(event) => {
          const file = event.target.files?.[0];
          if (!file) return;
          setFileName(file.name);
          onFileSelected?.(file);
        }}
      />
    </label>
  );
}
