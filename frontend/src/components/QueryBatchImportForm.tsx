import { useState } from "react";
import { FiUpload } from "react-icons/fi";
import type { QueryBatch } from "../types";

interface QueryBatchImportFormProps {
  batchId: string;
  setBatchId: (id: string) => void;
  displayBatch: QueryBatch;
  batchLoading: boolean;
  batchError: string | null;
  importBatch: (
    sourceType: string,
    sourcePath: string,
    batchId: string,
    scopeId: string,
  ) => void;
}

export default function QueryBatchImportForm({
  batchId,
  setBatchId,
  displayBatch,
  batchLoading,
  batchError,
  importBatch,
}: QueryBatchImportFormProps) {
  const [sourcePath, setSourcePath] = useState(
    "data/eval/sample_queries.jsonl",
  );
  const [sourceType, setSourceType] = useState("jsonl");

  const handleImport = () => {
    importBatch(
      sourceType,
      sourcePath,
      batchId,
      displayBatch.scope_id ?? "all",
    );
  };

  return (
    <div className="grid gap-2 mb-4">
      <input
        value={batchId}
        onChange={(event) => setBatchId(event.target.value)}
        className="px-3 py-2 text-xs"
        aria-label="batch_id"
      />
      <input
        value={sourcePath}
        onChange={(event) => setSourcePath(event.target.value)}
        className="px-3 py-2 text-xs"
        aria-label="source_path"
      />
      <div className="flex gap-2">
        <select
          value={sourceType}
          onChange={(event) => setSourceType(event.target.value)}
          className="px-3 py-2 text-xs flex-1"
          aria-label="source_type"
        >
          <option value="csv">csv</option>
          <option value="json">json</option>
          <option value="jsonl">jsonl</option>
        </select>
        <button
          type="button"
          onClick={handleImport}
          disabled={batchLoading}
          className="flex items-center gap-2 px-3 py-2 text-xs cursor-pointer disabled:opacity-40"
          style={{ border: "1px solid var(--border-subtle)" }}
        >
          <FiUpload size={13} />
          Import
        </button>
      </div>
      {batchError && (
        <p className="text-[10px] text-amber-700">
          {batchError}. Đang dùng fallback mock.
        </p>
      )}
    </div>
  );
}
