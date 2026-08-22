/**
 * The drawer under the focused row: the large picture, the candidates, and the
 * four approval actions.
 *
 * The four actions map one-to-one onto `reviewFrame.ts` — there is no fifth
 * gesture that writes a frame, and no gesture that writes `machine`:
 *
 *   "Engine đúng (M …)"      → approveOriginal        → `original`
 *   "Nhận centring (S …)"    → approveSuggested       → `center_suggestion`
 *   "Lấy identity của rank N"→ approveGroupFrame      → `group_reassignment`
 *   pick a decoded frame     → pickFrame/setSlotFrame → `decoded_manual`
 *   "Rút approval"           → unapprove              → machine frame returns
 *
 * The decoded action is the one a round policy can forbid. When the round is
 * mapped-only — or when the server could not tell us what the round is — the
 * control is disabled with the reason on it rather than offered and refused
 * eight hours later at the provenance gate.
 *
 * Opening the drawer must not move the page. It renders in a row of its own
 * inside the same table, at a fixed height, so the rows below do not jump under
 * the cursor and nothing calls `scrollIntoView`.
 */

import { useCallback, useEffect, useState } from "react";
import { aicAssetUrl, aicFilmstrip, aicFrame } from "../api";
import type { AicFilmstrip, AicFrameContext, OperatorSlot } from "../types";
import { exportFrameId } from "../reviewFrame";
import { BlockedButton, Icon } from "./ConsoleBits";
import { ICONS } from "./icons";

const FILMSTRIP_RADIUS_S = 2.0;

export interface FrameDrawerProps {
  slot: OperatorSlot;
  index: number;
  /** Frames other members of this slot's collision group have vacated. */
  groupCandidates: { frameId: number; fromRank: number; keyframeUrl: string }[];
  /** `true` blocks decoded picks; `null` means the policy is unknown — also blocks. */
  mappedOnly: boolean | null;
  onApproveOriginal: (index: number) => void;
  onApproveSuggested: (index: number) => void;
  onApproveGroupFrame: (index: number, frameId: number) => void;
  onPickDecoded: (index: number, frameId: number, eventIndex: number) => void;
  onUnapprove: (index: number) => void;
  onReason: (reason: string) => void;
  /** TRAKE: which moment of the tuple a pick replaces. */
  eventIndex: number;
  onEventIndex: (index: number) => void;
}

export default function FrameDrawer({
  slot,
  index,
  groupCandidates,
  mappedOnly,
  onApproveOriginal,
  onApproveSuggested,
  onApproveGroupFrame,
  onPickDecoded,
  onUnapprove,
  onReason,
  eventIndex,
  onEventIndex,
}: FrameDrawerProps) {
  /**
   * Everything fetched here is stamped with the row it belongs to.
   *
   * Clearing it in an effect when the focus moves would paint the previous
   * row's picture for one frame and, worse, leave a slow response free to land
   * on the wrong row. Keyed state cannot: what does not match the row on screen
   * simply is not shown.
   */
  const [context, setContext] = useState<{ key: string; data: AicFrameContext | null }>({
    key: "",
    data: null,
  });
  const [strip, setStrip] = useState<{ key: string; data: AicFilmstrip | null; error: string }>({
    key: "",
    data: null,
    error: "",
  });
  const [stripLoading, setStripLoading] = useState("");
  const [reason, setReason] = useState("");

  const key = `${slot.video_id}:${slot.frame_id}`;

  useEffect(() => {
    let cancelled = false;
    aicFrame(slot.video_id, slot.frame_id, 4)
      .then((data) => {
        if (!cancelled) setContext({ key, data });
      })
      .catch(() => {
        if (!cancelled) setContext({ key, data: null });
      });
    return () => {
      cancelled = true;
    };
  }, [key, slot.video_id, slot.frame_id]);

  // The filmstrip opens the video and seeks, so it is asked for on demand
  // rather than on every focus move.
  const loadStrip = useCallback(async () => {
    setStripLoading(key);
    try {
      const data = await aicFilmstrip(slot.video_id, slot.frame_id, FILMSTRIP_RADIUS_S);
      setStrip({ key, data, error: "" });
    } catch (err) {
      setStrip({ key, data: null, error: (err as Error)?.message ?? "filmstrip failed" });
    } finally {
      setStripLoading("");
    }
  }, [key, slot.video_id, slot.frame_id]);

  const frameContext = context.key === key ? context.data : null;
  const filmstrip = strip.key === key ? strip.data : null;
  const filmstripError = strip.key === key ? strip.error : "";
  const loading = stripLoading === key;

  const machine = slot.machine;
  const suggested = slot.centerSuggestedFrameId;
  const submitted = exportFrameId(slot);
  const isTrake = slot.frame_ids.length > 1;

  const decodedBlocked =
    mappedOnly === null
      ? "the round policy could not be read — decoded frames are unavailable until /api/aic/config answers"
      : mappedOnly
        ? "this round is mapped-only: only BTC keyframes may be submitted"
        : "";

  const commitReason = useCallback(
    (action: () => void) => {
      action();
      if (reason.trim()) {
        onReason(reason.trim());
        setReason("");
      }
    },
    [reason, onReason],
  );

  return (
    <div className="aic-drawer" style={{ display: "flex", gap: 16, height: 260 }}>
      <div style={{ flex: "none", width: 320 }}>
        {slot.keyframe_url ? (
          <img
            src={aicAssetUrl(slot.keyframe_url)}
            alt={`${slot.video_id} frame ${submitted}`}
            style={{
              width: 320,
              aspectRatio: "16 / 9",
              objectFit: "cover",
              borderRadius: "var(--radius-sm)",
              display: "block",
            }}
          />
        ) : (
          <div
            style={{
              width: 320,
              aspectRatio: "16 / 9",
              borderRadius: "var(--radius-sm)",
              background: "var(--color-neutral-900)",
              display: "grid",
              placeItems: "center",
              fontSize: 11,
              color: "var(--color-neutral-500)",
              textAlign: "center",
              padding: 8,
            }}
          >
            no image on this machine
            <br />
            <span className="mono" style={{ fontSize: 10 }}>
              {slot.keyframe_path || "(no archive path)"}
            </span>
          </div>
        )}
        <div className="mono" style={{ fontSize: 11, marginTop: 6, color: "var(--color-accent-100)" }}>
          A {submitted} · {slot.video_id}
          {slot.shot_id !== null && ` · shot ${slot.shot_id}`}
          {slot.n !== null && ` · n=${slot.n}`}
        </div>
        {frameContext && !frameContext.exact_match && (
          <div style={{ fontSize: 10, color: "var(--color-accent-200)", marginTop: 3 }}>
            nearest mapped keyframe shown — {submitted} is not itself on the grid
          </div>
        )}
      </div>

      <div style={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column", gap: 8 }}>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          <BlockedButton
            small
            blockedReason={machine ? "" : "this slot has no machine record — lock the ranking first"}
            onClick={() => commitReason(() => onApproveOriginal(index))}
            title="the engine was right — approve its own frame"
          >
            Engine đúng (M {machine?.frameId ?? "—"})
          </BlockedButton>
          <BlockedButton
            small
            blockedReason={suggested == null ? "centring proposed nothing for this row" : ""}
            onClick={() => commitReason(() => onApproveSuggested(index))}
            title="accept the centring proposal for this row"
          >
            Nhận centring (S {suggested ?? "—"})
          </BlockedButton>
          <BlockedButton
            small
            blockedReason={slot.approvedFrameId == null ? "nothing has been approved on this row" : ""}
            onClick={() => commitReason(() => onUnapprove(index))}
            title="withdraw the approval; the engine's frame comes back with its own metadata"
          >
            Rút approval
          </BlockedButton>
        </div>

        {groupCandidates.length > 0 && (
          <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
            <span style={{ fontSize: 10, color: "var(--color-neutral-500)" }}>
              Lấy identity của:
            </span>
            {groupCandidates.map((candidate) => (
              <BlockedButton
                key={candidate.frameId}
                small
                blockedReason={candidate.frameId === submitted ? "this row already submits that frame" : ""}
                onClick={() => commitReason(() => onApproveGroupFrame(index, candidate.frameId))}
                title={`take ${candidate.frameId}, rank ${candidate.fromRank}'s machine frame`}
              >
                rank {candidate.fromRank} → <span className="mono">{candidate.frameId}</span>
              </BlockedButton>
            ))}
          </div>
        )}

        {isTrake && (
          <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
            <span style={{ fontSize: 10, color: "var(--color-neutral-500)" }}>Sửa moment:</span>
            <div className="aic-seg">
              {slot.frame_ids.map((frameId, i) => (
                <button
                  key={i}
                  type="button"
                  aria-pressed={eventIndex === i}
                  onClick={() => onEventIndex(i)}
                  title={`E${i + 1} — currently frame ${frameId}`}
                >
                  E{i + 1} <span className="mono">{frameId}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <BlockedButton
            small
            blockedReason={decodedBlocked}
            onClick={() => void loadStrip()}
            title="decode real frames around this keyframe and pick one"
          >
            <Icon path={ICONS.image} size={12} /> Giải mã ±{FILMSTRIP_RADIUS_S}s
          </BlockedButton>
          {loading && <span className="aic-spin" />}
          {decodedBlocked && (
            <span style={{ fontSize: 10, color: "var(--color-accent-200)" }}>{decodedBlocked}</span>
          )}
          {filmstripError && (
            <span style={{ fontSize: 10, color: "var(--color-accent-200)" }}>{filmstripError}</span>
          )}
        </div>

        {filmstrip && !filmstrip.available && (
          <div style={{ fontSize: 11, color: "var(--color-neutral-400)" }}>{filmstrip.reason}</div>
        )}
        {filmstrip?.available && (
          <div style={{ display: "flex", gap: 4, overflowX: "auto", paddingBottom: 4 }}>
            {filmstrip.frames.map((frame) => (
              <button
                key={frame.frame_idx}
                type="button"
                onClick={() => commitReason(() => onPickDecoded(index, frame.frame_idx, eventIndex))}
                disabled={decodedBlocked !== ""}
                title={
                  decodedBlocked ||
                  `frame ${frame.frame_idx} at ${frame.pts_time.toFixed(2)}s — picking this records decoded provenance`
                }
                style={{
                  border: 0,
                  padding: 0,
                  background: "transparent",
                  cursor: decodedBlocked ? "not-allowed" : "pointer",
                  opacity: decodedBlocked ? 0.4 : 1,
                }}
              >
                <img
                  src={aicAssetUrl(frame.image_url)}
                  alt={`frame ${frame.frame_idx}`}
                  style={{
                    width: 84,
                    aspectRatio: "16 / 9",
                    objectFit: "cover",
                    borderRadius: "var(--radius-sm)",
                    boxShadow: frame.is_center ? "0 0 0 1px var(--color-accent)" : undefined,
                    display: "block",
                  }}
                />
                <span className="mono" style={{ fontSize: 9, color: "var(--color-neutral-500)" }}>
                  {frame.frame_idx}
                </span>
              </button>
            ))}
          </div>
        )}

        <div className="aic-field" style={{ marginTop: "auto" }}>
          <label htmlFor="aic-reason">Lý do (ghi vào ledger cùng hành động tiếp theo)</label>
          <input
            id="aic-reason"
            className="aic-input"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="vì sao đổi frame này…"
          />
        </div>
      </div>
    </div>
  );
}
