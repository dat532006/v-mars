import type { ObjectInstance } from "../types";

interface ObjectPanelProps {
  objects?: ObjectInstance[];
  warnings?: string[];
}

function normalizeLabel(label: string): string {
  return label.trim().toLowerCase() || "unknown";
}

export default function ObjectPanel({
  objects = [],
  warnings = [],
}: ObjectPanelProps) {
  const hasDataMissing = warnings.includes("object_data_not_available");
  const hasQueryFailed = warnings.includes("objects_table_query_failed");

  const grouped = objects.reduce(
    (acc, obj) => {
      const norm = normalizeLabel(obj.label);
      if (!acc[norm]) acc[norm] = [];
      acc[norm].push(obj);
      return acc;
    },
    {} as Record<string, ObjectInstance[]>,
  );

  const groupKeys = Object.keys(grouped).sort();

  return (
    <details
      className="group border border-zinc-800 bg-zinc-900 rounded-md overflow-hidden"
      open
    >
      <summary className="cursor-pointer bg-zinc-800/50 px-4 py-3 text-sm font-semibold text-zinc-200 select-none hover:bg-zinc-800 transition-colors list-none flex items-center justify-between">
        <span>
          OBJECTS ({objects.length} instances / {groupKeys.length} groups)
        </span>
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
            Khong the tai object do loi du lieu
          </div>
        ) : hasDataMissing && objects.length === 0 ? (
          <div
            role="status"
            className="text-sm text-amber-400 bg-amber-400/10 p-3 rounded"
          >
            Object data chua san sang cho frame
          </div>
        ) : objects.length === 0 ? (
          <div className="text-sm text-zinc-500 italic">
            Khong phat hien doi tuong trong frame
          </div>
        ) : null}

        {groupKeys.length > 0 && (
          <div className="space-y-4">
            {groupKeys.map((key) => {
              const instances = grouped[key];
              // use the label from the first instance for display, since casing might be different
              const displayLabel = instances[0].label || "unknown";

              return (
                <div key={key} className="space-y-2">
                  <div className="flex items-center gap-2 text-sm text-zinc-300 font-medium">
                    <span className="capitalize">{displayLabel}</span>
                    <span className="text-xs text-zinc-500 px-1.5 py-0.5 bg-zinc-800 rounded-full">
                      {instances.length}
                    </span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {instances.map((inst, idx) => {
                      // F-15: contract requires 0-1 range. Values >1 are out-of-range —
                      // do NOT silently divide by 100; show flagged "N/A (raw: X)" instead.
                      const confOutOfRange =
                        inst.confidence != null && inst.confidence > 1;
                      const confDisplay =
                        inst.confidence == null
                          ? "N/A"
                          : confOutOfRange
                            ? `N/A (raw:${inst.confidence})`
                            : `${Math.round(inst.confidence * 100)}%`;
                      const isHighConfidence =
                        inst.confidence == null ||
                        (!confOutOfRange && inst.confidence >= 0.8);

                      return (
                        <div
                          key={`${key}-${idx}`}
                          className="bg-zinc-800/30 p-2 rounded flex flex-col gap-1 text-xs border border-zinc-800/50"
                        >
                          <div className="flex items-center justify-between">
                            <span className="text-zinc-400">
                              Instance #{idx + 1}
                            </span>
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

                          {(inst.color_primary ||
                            inst.position ||
                            inst.area_ratio != null) && (
                            <div className="flex flex-wrap gap-2 text-zinc-500 mt-1">
                              {inst.color_primary && (
                                <div
                                  className="flex items-center gap-1"
                                  aria-label={`Color: ${inst.color_primary}`}
                                >
                                  <div
                                    className="w-2 h-2 rounded-full ring-1 ring-zinc-700"
                                    style={{
                                      backgroundColor: inst.color_primary,
                                    }}
                                    aria-hidden="true"
                                  />
                                  <span>{inst.color_primary}</span>
                                </div>
                              )}
                              {inst.position && (
                                <span>Pos: {inst.position}</span>
                              )}
                              {inst.area_ratio != null && (
                                <span>
                                  Area: {Math.round(inst.area_ratio * 100)}%
                                </span>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </details>
  );
}
