import { useMemo, useState } from "react";
import { FiDownload, FiShield } from "react-icons/fi";
import useSubmissionExport from "../hooks/useSubmissionExport";
import type { QueryBatch } from "../types";
import ScoreLogPanel from "./ScoreLogPanel";

interface ExportPanelProps {
  batch: QueryBatch | null;
  configVersion: string;
  indexVersion: string;
}

// Score log moved to ScoreLogPanel

export default function ExportPanel({
  batch,
  configVersion,
  indexVersion,
}: ExportPanelProps) {
  const {
    exportSubmission,
    validateSubmission,
    exporting,
    validating,
    exportError,
    exportPath,
    validateResult,
  } = useSubmissionExport();
  const [outputPath, setOutputPath] = useState("submissions/w4_submission.csv");

  const warnings = useMemo(() => {
    if (!batch) return ["Chưa có batch để export"];
    const messages: string[] = [];
    const todo = batch.status_counts.todo ?? 0;
    if (todo > 0) messages.push(`Còn ${todo} query chưa trả lời`);
    const missingScope = batch.queries.filter(
      (query) => !query.scope_id,
    ).length;
    if (missingScope > 0) messages.push(`${missingScope} query thiếu scope_id`);

    const incompleteKis = batch.queries.filter(
      (q) =>
        q.query_type === "kis" &&
        q.status !== "todo" &&
        (!q.selected_answer?.video_id ||
          (!q.selected_answer?.frame_id &&
            q.selected_answer?.timestamp === undefined)),
    );
    if (incompleteKis.length > 0)
      messages.push(`${incompleteKis.length} query kis thiếu data`);

    const incompleteQa = batch.queries.filter(
      (q) =>
        q.query_type === "qa" &&
        q.status !== "todo" &&
        (!q.selected_answer?.answer_text ||
          !q.selected_answer?.evidence_frame_id),
    );
    if (incompleteQa.length > 0)
      messages.push(`${incompleteQa.length} query qa thiếu data`);

    const incompleteTemporal = batch.queries.filter(
      (q) =>
        q.query_type === "temporal" &&
        q.status !== "todo" &&
        (!q.selected_answer?.video_id ||
          q.selected_answer?.start_time === undefined ||
          q.selected_answer?.end_time === undefined),
    );
    if (incompleteTemporal.length > 0)
      messages.push(`${incompleteTemporal.length} query temporal thiếu data`);

    return messages;
  }, [batch]);

  const handleExport = () => {
    if (!batch) return;
    exportSubmission({
      batch_id: batch.batch_id,
      adapter: "generic_csv",
      output_path: outputPath,
      include_confidence: true,
    });
  };

  const handleValidate = () => {
    if (!batch) return;
    validateSubmission("generic_csv", exportPath ?? outputPath, batch.batch_id);
  };

  return (
    <section
      className="mt-4 p-4 text-left"
      style={{
        background: "var(--color-surface)",
        borderRadius: "var(--rounded-lg)",
        border: "1px solid var(--border-subtle)",
      }}
    >
      <h3 className="text-xs font-bold uppercase mb-3 flex items-center gap-2">
        <FiShield size={14} />
        Export & Validate
      </h3>
      <div className="space-y-2">
        <select
          className="w-full px-3 py-2 text-xs"
          value="generic_csv"
          aria-label="Submission adapter"
          style={{ border: "1px solid var(--border-subtle)" }}
        >
          <option value="generic_csv">generic_csv</option>
          <option value="generic_jsonl" disabled>
            generic_jsonl - Chưa hỗ trợ
          </option>
        </select>
        <input
          value={outputPath}
          onChange={(event) => setOutputPath(event.target.value)}
          className="w-full px-3 py-2 text-xs"
          style={{ border: "1px solid var(--border-subtle)" }}
          aria-label="Output path"
        />
        {warnings.length > 0 && (
          <p className="text-[10px] text-amber-700">{warnings.join("; ")}</p>
        )}
        <div className="flex gap-2">
          <button
            type="button"
            onClick={handleExport}
            disabled={!batch || exporting || warnings.length > 0}
            className="flex items-center gap-2 px-3 py-2 text-xs font-semibold cursor-pointer disabled:opacity-40"
            style={{ background: "var(--color-tertiary)", color: "white" }}
          >
            <FiDownload size={13} />
            {exporting ? "Exporting" : "Export"}
          </button>
          <button
            type="button"
            onClick={handleValidate}
            disabled={!batch || validating}
            className="flex items-center gap-2 px-3 py-2 text-xs font-semibold cursor-pointer disabled:opacity-40"
            style={{ border: "1px solid var(--border-subtle)" }}
          >
            <FiShield size={13} />
            {validating ? "Validating" : "Validate"}
          </button>
        </div>
        {exportPath && <p className="text-[10px]">Exported: {exportPath}</p>}
        {exportError && (
          <p className="text-[10px] text-red-600">{exportError}</p>
        )}
        {validateResult && (
          <p className="text-[10px]">
            Validate: {validateResult.valid ? "valid" : "invalid"} | errors{" "}
            {validateResult.errors.length} | warnings{" "}
            {validateResult.warnings.length}
          </p>
        )}
      </div>

      <ScoreLogPanel
        configVersion={configVersion}
        indexVersion={indexVersion}
      />
    </section>
  );
}
