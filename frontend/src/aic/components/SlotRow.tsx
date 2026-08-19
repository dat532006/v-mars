import { aicAssetUrl } from "../api";
import type { ApprovalSource } from "../reviewFrame";
import type { OperatorSlot } from "../types";

interface SlotRowProps {
  slot: OperatorSlot;
  index: number;
  focused: boolean;
  armOrder: string[];
  onFocus: (index: number) => void;
  onPromote: (index: number) => void;
  onToggleRemoved: (index: number) => void;
  /** Pinned rows only: record a decision about this row's frame. */
  onApprove?: (index: number, source: ApprovalSource) => void;
  /** Pinned rows only: withdraw one, putting the engine's frame back. */
  onUnapprove?: (index: number) => void;
}

/**
 * F9 — a pinned row shows all three of its frames, not just the one it submits.
 *
 * Without this the screen shows a single number and an operator cannot tell a
 * frame the engine chose from one centring proposed from one they approved
 * themselves — which is exactly the distinction the whole review turns on. It
 * is also the only place outside a collision group where a suggestion can be
 * accepted, so `original` and `center_suggestion` are reachable at all.
 */
function ReviewCell({
  slot,
  index,
  onApprove,
  onUnapprove,
}: {
  slot: OperatorSlot;
  index: number;
  onApprove?: (index: number, source: ApprovalSource) => void;
  onUnapprove?: (index: number) => void;
}) {
  const machine = slot.machine;
  if (!machine) return null;
  const suggested = slot.centerSuggestedFrameId;
  const approved = slot.approvedFrameId;
  return (
    <span className="flex w-64 shrink-0 items-center gap-1 font-mono text-[11px]">
      <span className="text-slate-500" title="the frame retrieval chose — never changes">
        m{machine.frameId}
      </span>
      <span
        className={suggested == null ? "text-slate-300" : "text-sky-700"}
        title={
          suggested == null
            ? "centring proposed nothing for this row"
            : `centring proposes ${suggested} — advisory until approved`
        }
      >
        {suggested == null ? "s—" : `s${suggested}`}
      </span>
      <span
        className={approved == null ? "text-slate-300" : "font-semibold text-emerald-700"}
        title={approved == null ? "nobody has ruled on this row" : `approved: ${slot.approvalSource}`}
      >
        {approved == null ? "a—" : `a${approved}`}
      </span>
      {onApprove && (
        <>
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onApprove(index, "original");
            }}
            className="rounded border px-1 py-0.5 hover:bg-slate-100"
            style={{ borderColor: "var(--border-subtle)" }}
            title="approve the engine's frame"
          >
            keep
          </button>
          <button
            type="button"
            disabled={suggested == null}
            onClick={(e) => {
              e.stopPropagation();
              onApprove(index, "center_suggestion");
            }}
            className="rounded border px-1 py-0.5 hover:bg-slate-100 disabled:opacity-30"
            style={{ borderColor: "var(--border-subtle)" }}
            title="approve the centring suggestion for this row"
          >
            sug
          </button>
        </>
      )}
      {onUnapprove && approved != null && (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onUnapprove(index);
          }}
          className="rounded border px-1 py-0.5 hover:bg-slate-100"
          style={{ borderColor: "var(--border-subtle)" }}
          title="withdraw the approval — the engine's frame comes back"
        >
          ↺
        </button>
      )}
    </span>
  );
}

const ARM_COLORS: Record<string, string> = {
  arm1: "bg-sky-100 text-sky-800 border-sky-300",
  arm2: "bg-violet-100 text-violet-800 border-violet-300",
  arm3: "bg-amber-100 text-amber-800 border-amber-300",
};

function armChip(arm: string, rank0: number | undefined) {
  const tone = ARM_COLORS[arm] ?? "bg-slate-100 text-slate-700 border-slate-300";
  return (
    <span
      key={arm}
      className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[11px] font-mono ${tone}`}
      title={`${arm} returned this frame at its own rank ${rank0 === undefined ? "?" : rank0 + 1}`}
    >
      {arm}
      <span className="opacity-70">#{rank0 === undefined ? "?" : rank0 + 1}</span>
    </span>
  );
}

function formatTime(seconds: number | null): string {
  if (seconds === null) return "—";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

/**
 * The picture, or an honest placeholder.
 *
 * Plan32GB §2.2: the answer is in the top 100 for 67% of queries but at rank 1
 * for only 22%, and what closes that gap is a human recognising the shot. The
 * row used to carry no image at all, which made "duyệt 100 ô ảnh" a screen of
 * video ids. `keyframe_url` is empty when the JPEG is not on this machine, and
 * the placeholder names the archive path so it can be found in the download.
 */
function Thumbnail({ slot }: { slot: OperatorSlot }) {
  const src = aicAssetUrl(slot.keyframe_url);
  if (!src) {
    return (
      <span
        className="flex h-[54px] w-24 shrink-0 items-center justify-center rounded border bg-slate-50 text-center text-[9px] leading-tight text-slate-400"
        style={{ borderColor: "var(--border-subtle)" }}
        title={
          slot.keyframe_path
            ? `no local image — expected ${slot.keyframe_path}`
            : "no keyframe for this slot"
        }
      >
        no image
      </span>
    );
  }
  return (
    <img
      src={src}
      alt={`keyframe ${slot.n ?? "?"} of ${slot.video_id}`}
      className="h-[54px] w-24 shrink-0 rounded border object-cover"
      style={{ borderColor: "var(--border-subtle)" }}
      loading="lazy"
      decoding="async"
      draggable={false}
    />
  );
}

export default function SlotRow({
  slot,
  index,
  focused,
  armOrder,
  onFocus,
  onPromote,
  onToggleRemoved,
  onApprove,
  onUnapprove,
}: SlotRowProps) {
  const rank = index + 1;
  const moved = slot.originalRank !== rank;
  const consensus = slot.arms.length;

  return (
    <li
      data-testid="aic-slot"
      data-rank={rank}
      data-video={slot.video_id}
      data-frame={slot.frame_id}
      onClick={() => onFocus(index)}
      className={[
        "flex items-center gap-3 border-b px-3 py-2 text-sm cursor-pointer",
        focused ? "bg-blue-50 ring-2 ring-inset ring-blue-500" : "hover:bg-slate-50",
        slot.removed ? "opacity-40 line-through" : "",
      ].join(" ")}
      style={{ borderColor: "var(--border-subtle)" }}
    >
      <span className="w-10 shrink-0 text-right font-mono font-semibold tabular-nums">
        {rank}
      </span>

      <span
        className="w-14 shrink-0 text-center text-[11px] font-mono"
        title={moved ? `engine rank ${slot.originalRank}` : "unchanged"}
      >
        {moved ? (
          <span className="rounded bg-emerald-100 px-1 py-0.5 text-emerald-800">
            ←{slot.originalRank}
          </span>
        ) : (
          <span className="text-slate-300">·</span>
        )}
      </span>

      <Thumbnail slot={slot} />

      <span
        className="w-44 shrink-0 font-mono text-[13px]"
        title={
          slot.frame_ids.length > 1
            ? `${slot.frame_ids.length} event moments: ${slot.frame_ids.join(", ")}`
            : undefined
        }
      >
        {slot.video_id}
        <span className="text-slate-400"> / </span>
        {slot.frame_ids.length > 1 ? (
          // TRAKE: the answer is the whole tuple, so show the whole tuple —
          // an operator judging a sequence needs to see every moment.
          <span className="text-[12px]">{slot.frame_ids.join("·")}</span>
        ) : (
          slot.frame_id
        )}
      </span>

      <span className="w-16 shrink-0 font-mono text-[12px] text-slate-500">
        {formatTime(slot.pts_time)}
      </span>

      <ReviewCell
        slot={slot}
        index={index}
        onApprove={onApprove}
        onUnapprove={onUnapprove}
      />

      {slot.collisionGroupId && (
        <span
          className="shrink-0 rounded bg-amber-100 px-1.5 py-0.5 font-mono text-[10px] text-amber-800"
          title="this row shares an identity with another rank of this query"
        >
          {slot.collisionGroupId}
        </span>
      )}

      <span className="flex w-52 shrink-0 flex-wrap gap-1">
        {armOrder
          .filter((a) => slot.arms.includes(a))
          .map((a) => armChip(a, slot.arm_ranks[a]))}
        {consensus >= 3 && (
          <span className="rounded border border-emerald-300 bg-emerald-100 px-1.5 py-0.5 text-[11px] font-semibold text-emerald-800">
            3/3
          </span>
        )}
      </span>

      <span className="min-w-0 flex-1 truncate text-[12px] text-slate-500" title={slot.title}>
        {slot.title || "—"}
      </span>

      <span className="w-16 shrink-0 text-right font-mono text-[11px] text-slate-400">
        {slot.score.toFixed(4)}
      </span>

      <span className="flex shrink-0 gap-1">
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onPromote(index);
          }}
          className="rounded border px-1.5 py-0.5 text-[11px] hover:bg-slate-100"
          style={{ borderColor: "var(--border-subtle)" }}
          title="Promote to rank 1 (key: t)"
        >
          ⇧top
        </button>
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onToggleRemoved(index);
          }}
          className="rounded border px-1.5 py-0.5 text-[11px] hover:bg-slate-100"
          style={{ borderColor: "var(--border-subtle)" }}
          title="Exclude / restore (key: x)"
        >
          {slot.removed ? "↺" : "✕"}
        </button>
        {slot.youtube_url && (
          <a
            href={slot.youtube_url}
            target="_blank"
            rel="noreferrer"
            onClick={(e) => e.stopPropagation()}
            className="rounded border px-1.5 py-0.5 text-[11px] hover:bg-slate-100"
            style={{ borderColor: "var(--border-subtle)" }}
            title="Open this moment on YouTube (key: o)"
          >
            ▶
          </a>
        )}
      </span>
    </li>
  );
}
