import type { AsrSegment } from "../types";
import { formatTime } from "../utils/time";

interface AsrPanelProps {
  segments?: AsrSegment[];
  warnings?: string[];
}

export default function AsrPanel({
  segments = [],
  warnings = [],
}: AsrPanelProps) {
  const hasDataMissing = warnings.includes("asr_data_not_available");
  const hasQueryFailed = warnings.includes("asr_table_query_failed");

  const sortedSegments = [...segments].sort(
    (a, b) => a.start_time - b.start_time,
  );

  return (
    <details
      className="group border border-zinc-800 bg-zinc-900 rounded-md overflow-hidden"
      open
    >
      <summary className="cursor-pointer bg-zinc-800/50 px-4 py-3 text-sm font-semibold text-zinc-200 select-none hover:bg-zinc-800 transition-colors list-none flex items-center justify-between">
        <span>ASR TRANSCRIPT ({segments.length})</span>
        <svg
          className="w-4 h-4 transform transition-transform group-open:rotate-180 text-zinc-500"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M19 9l-7 7-7-7"
          />
        </svg>
      </summary>

      <div className="px-4 py-3 max-h-60 overflow-y-auto space-y-3">
        {hasQueryFailed ? (
          <div
            role="alert"
            className="text-sm text-red-400 bg-red-400/10 p-3 rounded"
          >
            Khong the tai ASR do loi du lieu
          </div>
        ) : hasDataMissing && segments.length === 0 ? (
          <div
            role="status"
            className="text-sm text-amber-400 bg-amber-400/10 p-3 rounded"
          >
            ASR chua san sang cho video nay
          </div>
        ) : segments.length === 0 ? (
          <div className="text-sm text-zinc-500 italic">
            Khung hinh nay khong co loi thoai phu timestamp
          </div>
        ) : null}

        {sortedSegments.length > 0 && (
          <div className="space-y-2 text-sm text-zinc-300">
            {sortedSegments.map((seg, idx) => {
              const key = `${seg.start_time}-${seg.end_time}-${idx}`;
              // F-15: contract requires 0-1 range. Values >1 are out-of-range —
              // do NOT silently divide by 100; show flagged "N/A (raw: X)" instead.
              const confOutOfRange =
                seg.confidence != null && seg.confidence > 1;
              const confDisplay =
                seg.confidence == null
                  ? "N/A"
                  : confOutOfRange
                    ? `N/A (raw:${seg.confidence})`
                    : `${Math.round(seg.confidence * 100)}%`;

              const isHighConfidence =
                seg.confidence == null ||
                (!confOutOfRange && seg.confidence >= 0.8);

              return (
                <div
                  key={key}
                  className="bg-zinc-800/30 p-2 rounded flex flex-col gap-1 border-l-2 border-indigo-500"
                >
                  <div className="flex items-center justify-between text-xs text-zinc-500">
                    <span>
                      {formatTime(seg.start_time)} &rarr;{" "}
                      {formatTime(seg.end_time)}
                    </span>
                    <div className="flex items-center gap-2">
                      {seg.language && (
                        <span className="uppercase text-indigo-400 font-mono">
                          {seg.language}
                        </span>
                      )}
                      <span
                        className={
                          isHighConfidence
                            ? "text-emerald-400"
                            : "text-amber-400"
                        }
                      >
                        {confDisplay}
                      </span>
                    </div>
                  </div>
                  <p className="whitespace-pre-wrap">{seg.transcript}</p>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </details>
  );
}
