import { useEffect, useState } from "react";
import { aicFrame } from "../api";
import type { AicFrameContext, OperatorSlot } from "../types";

interface FrameReviewPanelProps {
  slot: OperatorSlot | undefined;
  neighbors: number;
  onJumpFrame: (videoId: string, frameId: number) => void;
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

/**
 * Review surface for the focused candidate.
 *
 * BTC keyframe images are not in this checkout (`data/keyframes` missing), so
 * there is no local thumbnail to show. Rather than render broken <img> tags,
 * the panel reviews through what *does* exist for all 873 videos: the
 * `media-info` YouTube `watch_url` plus the keyframe's `pts_time`, which
 * together deep-link to the exact second. `keyframe_available` drives this —
 * once the images land, the same panel shows them.
 */
export default function FrameReviewPanel({
  slot,
  neighbors,
  onJumpFrame,
}: FrameReviewPanelProps) {
  // Keyed cache of the last fetch. Storing the key with the payload means a
  // stale response for a previously focused slot can never be rendered against
  // the current one, and the effect never has to setState synchronously to
  // clear it (which React 19's lint rightly flags as a cascading render).
  const [entry, setEntry] = useState<{
    key: string;
    data: AicFrameContext | null;
    error: string;
  } | null>(null);

  const slotKey = slot ? `${slot.video_id}:${slot.frame_id}:${neighbors}` : "";

  useEffect(() => {
    if (!slot) return;
    let cancelled = false;
    aicFrame(slot.video_id, slot.frame_id, neighbors)
      .then((data) => {
        if (!cancelled) setEntry({ key: slotKey, data, error: "" });
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          const message = (err as Error)?.message ?? "frame lookup failed";
          setEntry({ key: slotKey, data: null, error: message });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [slot, slotKey, neighbors]);

  const current = entry?.key === slotKey ? entry : null;
  const context = current?.data ?? null;
  const error = current?.error ?? "";
  const loading = Boolean(slot) && current === null;

  if (!slot) {
    return (
      <div className="p-4 text-sm text-slate-400">
        No candidate focused. Use <kbd className="rounded border px-1">j</kbd>/
        <kbd className="rounded border px-1">k</kbd> to move through the list.
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col overflow-y-auto p-4 text-sm">
      <div className="mb-3">
        <div className="font-mono text-base font-semibold">
          {slot.video_id} / {slot.frame_id}
        </div>
        <div className="text-xs text-slate-500">
          rank {slot.rank} from engine · shot {slot.shot_id ?? "—"} · keyframe n=
          {slot.n ?? "—"}
        </div>
      </div>

      {loading && <div className="text-slate-400">loading frame context…</div>}
      {error && (
        <div
          className="mb-3 rounded p-2 text-xs"
          style={{
            background: "var(--danger-bg)",
            border: "1px solid var(--danger-border)",
            color: "var(--danger-text)",
          }}
        >
          {error}
        </div>
      )}

      {context && (
        <>
          {!context.target.keyframe_available && (
            <div className="mb-3 rounded border border-amber-300 bg-amber-50 p-2 text-[12px] text-amber-900">
              <strong>No local keyframe image.</strong> <code>data/keyframes</code> is
              not present in this checkout, so review runs on the YouTube deep link
              below. Expected path:{" "}
              <code className="break-all">{context.target.keyframe_path}</code>
            </div>
          )}

          {context.media.thumbnail_url && (
            <img
              src={context.media.thumbnail_url}
              alt={`thumbnail for ${context.video_id}`}
              className="mb-3 w-full rounded"
              loading="lazy"
              referrerPolicy="no-referrer"
            />
          )}

          <div className="mb-3">
            <div className="font-medium">{context.media.title || "(no title)"}</div>
            <div className="text-xs text-slate-500">
              {context.media.author} · {context.media.publish_date} ·{" "}
              {context.media.length ? `${context.media.length}s` : "—"}
            </div>
          </div>

          {context.target.youtube_url && (
            <a
              href={context.target.youtube_url}
              target="_blank"
              rel="noreferrer"
              className="mb-3 inline-block rounded px-3 py-1.5 text-center text-white"
              style={{ background: "var(--color-tertiary)" }}
            >
              ▶ Open at {formatTime(context.target.pts_time)}
            </a>
          )}

          <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Temporal neighbours
          </div>
          <ul className="mb-3">
            {context.neighbors.map((n) => (
              <li
                key={`${n.video_id}-${n.frame_id}`}
                className={`flex items-center justify-between gap-2 border-b py-1 text-[12px] ${
                  n.is_target ? "font-semibold text-slate-900" : "text-slate-600"
                }`}
                style={{ borderColor: "var(--border-subtle)" }}
              >
                <button
                  type="button"
                  className="font-mono hover:underline"
                  onClick={() => onJumpFrame(n.video_id, n.frame_id)}
                  title="Look at this neighbouring keyframe"
                >
                  {n.is_target ? "▶ " : "   "}
                  {n.frame_id}
                </button>
                <span className="font-mono text-slate-400">
                  n={n.n} shot={n.shot_id} {formatTime(n.pts_time)}
                </span>
                {n.youtube_url && (
                  <a
                    href={n.youtube_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-blue-600 hover:underline"
                  >
                    yt
                  </a>
                )}
              </li>
            ))}
          </ul>

          {context.media.description && (
            <details className="text-[12px] text-slate-600">
              <summary className="cursor-pointer text-slate-500">Description</summary>
              <p className="mt-1 whitespace-pre-wrap">{context.media.description}</p>
            </details>
          )}
        </>
      )}
    </div>
  );
}
