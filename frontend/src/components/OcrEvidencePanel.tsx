import type { OcrMatch } from "../types";

interface OcrEvidencePanelProps {
  ocrMatches?: OcrMatch[];
  warnings?: string[];
}

export default function OcrEvidencePanel({
  ocrMatches,
  warnings,
}: OcrEvidencePanelProps) {
  const hasOcr = ocrMatches && ocrMatches.length > 0;
  // api_contract.md §3 (line 208-209) + §5 (line 279-280) — 4 OCR warnings thật
  const OCR_WARN = [
    "ocr_engine_not_available",
    "ocr_engine_failed",
    "ocr_data_not_available",
    "ocr_table_query_failed",
  ];
  const hasOcrNotAvailable = warnings?.some((w) =>
    OCR_WARN.some((t) => w.toLowerCase().includes(t)),
  );

  const formatConfidence = (conf?: number | null) => {
    if (conf === undefined || conf === null) return "N/A";
    if (conf <= 1.0) {
      return `${Math.round(conf * 100)}%`;
    }
    return `${Math.round(conf)}%`;
  };

  const getConfidenceStyle = (conf?: number | null) => {
    if (conf === undefined || conf === null) {
      return { color: "var(--text-muted)", background: "var(--color-neutral)" };
    }
    const val = conf <= 1.0 ? conf * 100 : conf;
    if (val >= 80) {
      return { color: "#16A34A", background: "#F0FFF4" };
    }
    return { color: "#D97706", background: "#FFFBEB" };
  };

  return (
    <div
      className="p-4 mt-4 text-left"
      style={{
        background: "var(--color-surface)",
        border: "1px solid var(--border-subtle)",
        borderRadius: "var(--rounded-md)",
      }}
    >
      <h4
        className="text-[11px] font-bold uppercase font-label tracking-wider mb-2 text-left"
        style={{ color: "var(--color-secondary)" }}
      >
        Bằng chứng OCR (OCR Evidence)
      </h4>

      {/* Case 1: Có kết quả OCR */}
      {hasOcr && (
        <details open className="group text-left">
          <summary
            className="text-xs font-semibold cursor-pointer list-none flex items-center justify-between pb-1 text-left"
            style={{ color: "var(--color-tertiary)" }}
          >
            <span>Xem chi tiết OCR ({ocrMatches.length})</span>
            <span className="text-[10px] transition-transform group-open:rotate-180">
              ▼
            </span>
          </summary>

          <div
            className="mt-2 space-y-2 overflow-y-auto max-h-[180px] pr-1 text-left"
            style={{ scrollbarWidth: "thin" }}
          >
            {ocrMatches.map((match, idx) => {
              const confStyle = getConfidenceStyle(match.confidence);
              const bboxStr = match.bbox
                ? `[${match.bbox.map((v) => (v !== null ? Math.round(v) : "N/A")).join(", ")}]`
                : "N/A";

              return (
                <div
                  key={`ocr-${idx}`}
                  className="p-2 flex flex-col gap-1 text-left"
                  style={{
                    background: "var(--color-neutral)",
                    borderRadius: "var(--rounded-sm)",
                    border: "1px solid var(--border-subtle)",
                  }}
                >
                  <p
                    className="text-xs font-semibold text-left"
                    style={{ color: "var(--color-primary)" }}
                  >
                    {match.text}
                  </p>

                  <div
                    className="flex flex-wrap items-center gap-3 text-[10px] font-label text-left mt-0.5"
                    style={{ color: "var(--text-muted)" }}
                  >
                    <span className="flex items-center gap-1">
                      Độ tin cậy:
                      <span
                        className="px-1.5 py-0.5 rounded text-[9px] font-bold"
                        style={confStyle}
                      >
                        {formatConfidence(match.confidence)}
                      </span>
                    </span>

                    <span>|</span>

                    <span>
                      Khung (BBox): <code className="font-mono">{bboxStr}</code>
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </details>
      )}

      {/* Case 2: Không có OCR + có warning ocr_not_available */}
      {!hasOcr && hasOcrNotAvailable && (
        <div
          className="p-3 text-xs text-left"
          style={{
            background: "var(--danger-bg)",
            border: "1px solid var(--danger-border)",
            borderRadius: "var(--rounded-sm)",
            color: "var(--danger-text)",
          }}
        >
          ⚠️ <strong>OCR KHÔNG SẴN SÀNG:</strong> Tính năng OCR tạm thời không
          khả dụng cho khung hình này.
        </div>
      )}

      {/* Case 3: Không có OCR + KHÔNG cảnh báo */}
      {!hasOcr && !hasOcrNotAvailable && (
        <p className="text-xs text-left" style={{ color: "var(--text-muted)" }}>
          Không phát hiện văn bản (OCR) trong khung hình này.
        </p>
      )}
    </div>
  );
}
