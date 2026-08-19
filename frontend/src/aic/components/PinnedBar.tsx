/**
 * FE-1 / FE-7 — where a CLI ranking is adopted, and what it says once it is.
 *
 * Three things live here because an operator at 2 a.m. needs them in one place:
 * which file the list came from and its hash, whether the pictures for that
 * list actually exist on this machine, and the way back out. The badge is not
 * decoration — while it is showing, Search is refused, and the only thing that
 * lifts the refusal is the Discard button beside it.
 */

import type { PinnedSource } from "../pinnedSource.ts";
import { shortSha } from "../pinnedSource.ts";

export interface PinnedBarProps {
  pinnedSource: PinnedSource | null;
  sourcePath: string;
  onSourcePathChange: (value: string) => void;
  onPin: () => void;
  onDiscard: () => void;
  pinning: boolean;
  note: string;
  /** Rows on screen whose keyframe image really exists on this server. */
  imagesAvailable: number;
  rowsShown: number;
  onLoadCenterReport: (file: File) => void;
  centerNote: string;
  approvedCount: number;
  suggestedCount: number;
}

export default function PinnedBar({
  pinnedSource,
  sourcePath,
  onSourcePathChange,
  onPin,
  onDiscard,
  pinning,
  note,
  imagesAvailable,
  rowsShown,
  onLoadCenterReport,
  centerNote,
  approvedCount,
  suggestedCount,
}: PinnedBarProps) {
  return (
    <section
      className="flex flex-wrap items-center gap-3 border-b px-4 py-2 text-[12px]"
      style={{ background: "var(--color-surface)", borderColor: "var(--border-subtle)" }}
    >
      {pinnedSource ? (
        <>
          <span
            className="rounded bg-emerald-100 px-2 py-0.5 font-semibold text-emerald-900"
            title="this ranking came from the CLI; Search is blocked while it is showing"
          >
            PINNED
          </span>
          <span className="font-mono" title={pinnedSource.sourcePath}>
            {pinnedSource.sourcePath}
          </span>
          <span
            className="font-mono text-slate-500"
            title={`sha256 ${pinnedSource.sourceSha256}`}
          >
            {shortSha(pinnedSource.sourceSha256)}
          </span>
          <span className="text-slate-500">layout {pinnedSource.queryLayout}</span>
          <button
            type="button"
            onClick={onDiscard}
            className="rounded border px-2 py-0.5"
            style={{ borderColor: "var(--border-subtle)" }}
            title="leave pinned mode and clear the list — the only way to re-enable Search"
          >
            Discard pinned ranking
          </button>

          <span className="ml-2 text-slate-500">
            {approvedCount} approved · {suggestedCount} with a suggestion
          </span>

          <label
            className="ml-auto flex items-center gap-2"
            title="aic_center_in_shot --suggest-only --report <file>"
          >
            <span className="text-slate-500">center report</span>
            <input
              type="file"
              accept="application/json,.json"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) onLoadCenterReport(file);
                event.target.value = "";
              }}
              className="w-56 text-[11px]"
            />
          </label>
        </>
      ) : (
        <>
          <span className="font-semibold text-slate-500">PIN A CLI RANKING</span>
          <input
            value={sourcePath}
            onChange={(event) => onSourcePathChange(event.target.value)}
            placeholder="runs/…/reviewed_FINAL.csv (repo-relative)"
            className="w-96 rounded border px-2 py-0.5 font-mono"
            style={{ borderColor: "var(--border-subtle)" }}
          />
          <span
            className="text-slate-500"
            title="a ranking built from a merged EN+VI query file is a different configuration and the server refuses it"
          >
            layout <code>standalone</code>
          </span>
          <button
            type="button"
            onClick={onPin}
            disabled={pinning || !sourcePath.trim()}
            className="rounded px-2 py-1 text-white disabled:opacity-50"
            style={{ background: "var(--color-tertiary)" }}
          >
            {pinning ? "pinning…" : "Pin"}
          </button>
          <span className="text-slate-500">
            loads the CSV the CLI produced — retrieval does not run
          </span>
        </>
      )}

      {/* F7: never silent about the pictures. */}
      {rowsShown > 0 && (
        <span
          className={
            imagesAvailable === 0
              ? "w-full text-amber-800"
              : "w-full text-slate-500"
          }
        >
          keyframe images: {imagesAvailable}/{rowsShown} rows on screen have one on this
          server
          {imagesAvailable === 0 && (
            <>
              {" "}
              — this review is text-only. Point <code>AIC_KEYFRAME_DIR</code> at the
              keyframe archive and restart the API; <code>scripts/aic_env_check.py</code>{" "}
              prints the root that is actually active.
            </>
          )}
        </span>
      )}

      {note && <span className="w-full text-slate-600">{note}</span>}
      {centerNote && <span className="w-full text-slate-600">{centerNote}</span>}
    </section>
  );
}
