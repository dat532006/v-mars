/**
 * The three-value frame model (plan §D.1).
 *
 * A reviewed slot holds three different frame ids and they must never be
 * confused:
 *
 * - **machine** — what retrieval chose. Immutable from the moment the ranking
 *   is locked. It is the thing a rerun has to reproduce, and the only value
 *   that can answer "what did the engine actually say".
 * - **center suggestion** — advisory. `aic_center_in_shot` proposes a frame
 *   nearer the middle of the shot. Round 1's rehearsal ran it as a *rewrite*
 *   and it silently produced 44 duplicate slots across 28 queries, because a
 *   per-row rule cannot see that two rows are being sent to the same picture.
 *   Here it is metadata: loading suggestions changes no exported frame at all.
 * - **approved** — what a person chose. `null` until they choose. This is the
 *   only value a human action may write.
 *
 * The exported frame is derived, never stored as a fourth opinion:
 *
 *     export frame = approved ?? machine
 *
 * `frame_id` / `frame_ids` / `n` / `pts_time` / `keyframe_*` on the slot are the
 * *materialisation* of that derivation, kept in step by the functions here so
 * that every existing renderer, `slotsToAnswers`, and the pack file keep working
 * unchanged. `machine` is what they are derived *from*, and is never written.
 */

import type { AicOcrEvidence, AicResultItem, OperatorSlot } from "./types";

/** Where an approved frame came from. Provenance of the *decision*, not of the image. */
export type ApprovalSource =
  | "original"
  | "center_suggestion"
  | "group_reassignment"
  | "decoded_manual"
  | "manual_injection"
  | "manual_keyframe_import"
  | "within_video_search";

export const APPROVAL_SOURCES: ApprovalSource[] = [
  "original",
  "center_suggestion",
  "group_reassignment",
  "decoded_manual",
  "manual_injection",
  "manual_keyframe_import",
  "within_video_search",
];

/** The engine's answer for one slot, frozen at pin time. */
export interface MachineFrame {
  videoId?: string;
  title?: string;
  youtubeUrl?: string;
  thumbnailUrl?: string;
  frameId: number;
  frameIds: number[];
  n: number | null;
  ptsTime: number | null;
  keyframeUrl: string;
  keyframePath: string;
  keyframeAvailable: boolean;
  /** Immutable evidence copied from the server result, never authored here. */
  ocrEvidence?: AicOcrEvidence | null;
}

/** Keyframe metadata for a frame the caller has already looked up. */
export interface FrameMeta {
  n?: number | null;
  ptsTime?: number | null;
  keyframeUrl?: string;
  keyframePath?: string;
}

/** One row of the `moves` list in an `aic_center_in_shot` report. */
export interface CenterMove {
  rank: number;
  videoId: string;
  from: number;
  to: number;
}

export function isReviewSlot(slot: OperatorSlot): boolean {
  return slot.machine != null;
}

/** The engine's frame, or null for a slot that never went through pinning. */
export function machineFrameId(slot: OperatorSlot): number | null {
  return slot.machine ? slot.machine.frameId : null;
}

/**
 * The frame this slot will submit.
 *
 * Falls back to `frame_id` for a legacy (unpinned) slot, which has no machine
 * record — that path is unchanged by this model.
 */
export function exportFrameId(slot: OperatorSlot): number {
  if (slot.approvedFrameId != null) return slot.approvedFrameId;
  if (slot.machine) return slot.machine.frameId;
  return slot.frame_id;
}

/** The video half of the active submission identity. */
export function exportVideoId(slot: OperatorSlot): string {
  if (slot.approvedVideoId) return slot.approvedVideoId;
  if (slot.machine?.videoId) return slot.machine.videoId;
  return slot.video_id;
}

/**
 * Turn a locked ranking into review slots. The one place `machine` is written.
 *
 * No production call site right now: the CLI-pin flow that used to call it was
 * removed with the rest of the `ranked CSV → /review/pin → pinned UI` path, and
 * the UI-only replacement (Search → machine ranking → LOCK) is the next
 * session's work. Kept, exercised by tests, and deliberately left as the seam
 * that replacement attaches to — the three-value model below is unprovable
 * without it, and rebuilding it from scratch is how the distinction between
 * what the engine said and what a person chose gets lost.
 */
export function loadMachineSlots(results: AicResultItem[]): OperatorSlot[] {
  return results.map((r) => ({
    ...r,
    originalRank: r.rank,
    removed: false,
    machine: {
      videoId: r.video_id,
      title: r.title,
      youtubeUrl: r.youtube_url,
      thumbnailUrl: r.thumbnail_url,
      frameId: r.frame_id,
      frameIds: [...r.frame_ids],
      n: r.n,
      ptsTime: r.pts_time,
      keyframeUrl: r.keyframe_url,
      keyframePath: r.keyframe_path,
      keyframeAvailable: r.keyframe_available,
      ocrEvidence: r.ocr_evidence ?? null,
    },
    // The server offers the centring proposal with the ranking, so the slot
    // carries it from the moment it is locked — no second request, and nothing
    // to re-fetch after a reload. Still only a suggestion: `approvedFrameId`
    // stays null until a person clicks it.
    centerSuggestedFrameId: r.center_suggested_frame_id ?? null,
    centerSuggestedMeta:
      r.center_suggested_frame_id == null
        ? null
        : {
            n: r.center_suggested_n ?? null,
            ptsTime: r.center_suggested_pts_time ?? null,
            keyframeUrl: r.center_suggested_keyframe_url ?? "",
            keyframePath: r.center_suggested_keyframe_path ?? "",
          },
    approvedFrameId: null,
    approvedVideoId: null,
    approvalSource: null,
    collisionGroupId: null,
  }));
}

/**
 * Record centring suggestions. Writes `centerSuggestedFrameId` and nothing else.
 *
 * A move whose `from` is not this slot's machine frame is **ignored and
 * counted**, not applied: it means the report was produced from a different
 * ranking than the one pinned, and quietly applying it would move a frame on
 * evidence about some other file.
 */
export function applyCenterSuggestions(
  slots: OperatorSlot[],
  moves: Map<number, CenterMove>,
  metaFor?: Map<string, FrameMeta>,
): { slots: OperatorSlot[]; applied: number; mismatched: number } {
  let applied = 0;
  let mismatched = 0;
  const next = slots.map((slot) => {
    const move = moves.get(slot.originalRank);
    if (!move || !slot.machine) return slot;
    if (move.videoId !== slot.video_id || move.from !== slot.machine.frameId) {
      mismatched += 1;
      return slot;
    }
    applied += 1;
    return {
      ...slot,
      centerSuggestedFrameId: move.to,
      centerSuggestedMeta: metaFor?.get(`${slot.video_id}#${move.to}`) ?? null,
    };
  });
  return { slots: next, applied, mismatched };
}

/**
 * Materialise one approval. The single writer of the derived fields.
 *
 * Keyframe metadata follows the frame: when the approved frame is the machine
 * frame we restore exactly what the server sent, and otherwise we use what the
 * caller looked up — or clear it. Leaving the machine frame's keyframe ordinal
 * beside a different frame id is the confusion this model exists to end.
 */
function withApproval(
  slot: OperatorSlot,
  machine: MachineFrame,
  frameId: number | null,
  source: ApprovalSource | null,
  meta?: FrameMeta,
  videoId?: string,
): OperatorSlot {
  const approved = frameId;
  const active = approved ?? machine.frameId;
  const activeVideo = approved == null ? (machine.videoId ?? slot.video_id) : (videoId ?? machine.videoId ?? slot.video_id);
  const isMachine = active === machine.frameId && activeVideo === (machine.videoId ?? slot.video_id);
  const frameIds =
    machine.frameIds.length > 1
      ? [active, ...machine.frameIds.slice(1)]
      : [active];
  return {
    ...slot,
    pickedFrame: source === "decoded_manual" ? slot.pickedFrame : undefined,
    pickedFrameIds:
      source === "decoded_manual" ? slot.pickedFrameIds : undefined,
    videoBackedProvenance:
      source === "decoded_manual" ? slot.videoBackedProvenance : undefined,
    video_id: activeVideo,
    title: isMachine ? (machine.title ?? (activeVideo === slot.video_id ? slot.title : "")) : (activeVideo === slot.video_id ? slot.title : ""),
    youtube_url: isMachine ? (machine.youtubeUrl ?? "") : (activeVideo === slot.video_id ? slot.youtube_url : ""),
    thumbnail_url: isMachine ? (machine.thumbnailUrl ?? "") : (activeVideo === slot.video_id ? slot.thumbnail_url : ""),
    approvedFrameId: approved,
    approvedVideoId: approved == null ? null : activeVideo,
    approvalSource: approved == null ? null : source,
    frame_id: active,
    frame_ids: frameIds,
    n: isMachine ? machine.n : (meta?.n ?? null),
    pts_time: isMachine ? machine.ptsTime : (meta?.ptsTime ?? null),
    keyframe_url: isMachine ? machine.keyframeUrl : (meta?.keyframeUrl ?? ""),
    keyframe_path: isMachine
      ? machine.keyframePath
      : (meta?.keyframePath ?? ""),
    keyframe_available: isMachine
      ? machine.keyframeAvailable
      : Boolean(meta?.keyframeUrl),
  };
}

function replace(
  slots: OperatorSlot[],
  index: number,
  make: (slot: OperatorSlot, machine: MachineFrame) => OperatorSlot,
): OperatorSlot[] {
  if (index < 0 || index >= slots.length) return slots;
  const slot = slots[index];
  const machine = slot.machine;
  if (!machine) return slots;
  const next = slots.slice();
  next[index] = make(slot, machine);
  return next;
}

/** "The engine was right." Approves the machine frame explicitly. */
export function approveOriginal(
  slots: OperatorSlot[],
  index: number,
): OperatorSlot[] {
  return replace(slots, index, (slot, machine) =>
    withApproval(slot, machine, machine.frameId, "original"),
  );
}

/** Accept the centring suggestion. Refused when there is none to accept. */
export function approveSuggested(
  slots: OperatorSlot[],
  index: number,
  meta?: FrameMeta,
): OperatorSlot[] {
  if (index < 0 || index >= slots.length) return slots;
  const suggested = slots[index].centerSuggestedFrameId;
  if (suggested == null) return slots;
  // The metadata recorded with the suggestion, unless the caller looked up
  // something better. Without it the row would show a picture belonging to the
  // engine's frame beside a different frame id.
  const withMeta = meta ?? slots[index].centerSuggestedMeta ?? undefined;
  return replace(slots, index, (slot, machine) =>
    withApproval(slot, machine, suggested, "center_suggestion", withMeta),
  );
}

/**
 * Approve a frame chosen while resolving a collision group.
 *
 * The frame may be any mapped keyframe — including one that was originally
 * another row's machine frame. That is the q8 shape, and it is exactly what no
 * per-row rule can express: rank 2 takes back 2986, a frame it never "owned",
 * because rank 1 is keeping the 3010 both rows were sent to.
 */
export function approveGroupFrame(
  slots: OperatorSlot[],
  index: number,
  frameId: number,
  meta?: FrameMeta,
): OperatorSlot[] {
  if (!Number.isInteger(frameId) || frameId < 0) return slots;
  return replace(slots, index, (slot, machine) =>
    withApproval(slot, machine, frameId, "group_reassignment", meta),
  );
}

/** A frame the operator decoded from the video and looked at (A4). */
export function approveDecodedFrame(
  slots: OperatorSlot[],
  index: number,
  frameId: number,
): OperatorSlot[] {
  if (!Number.isInteger(frameId) || frameId < 0) return slots;
  return replace(slots, index, (slot, machine) =>
    withApproval(slot, machine, frameId, "decoded_manual", undefined, exportVideoId(slot)),
  );
}

/** Approve an official mapped identity a human previewed. */
export function approveMappedFrame(
  slots: OperatorSlot[],
  index: number,
  videoId: string,
  frameId: number,
  meta: FrameMeta,
  source:
    | "manual_injection"
    | "manual_keyframe_import"
    | "within_video_search",
): OperatorSlot[] {
  if (!videoId || !Number.isInteger(frameId) || frameId < 0) return slots;
  return replace(slots, index, (slot, machine) =>
    withApproval(slot, machine, frameId, source, meta, videoId),
  );
}

/** Insert a previewed mapped identity and preserve the locked list size. */
export function injectMappedFrame(
  slots: OperatorSlot[],
  destination: number,
  videoId: string,
  frameId: number,
  meta: FrameMeta,
): OperatorSlot[] {
  if (slots.length === 0 || destination < 0 || destination >= slots.length)
    return slots;
  if (slots.some((slot) => slot.frame_ids.length > 1)) return slots;
  const carrier = slots[slots.length - 1];
  const approved = approveMappedFrame(
    [carrier],
    0,
    videoId,
    frameId,
    meta,
    "manual_injection",
  )[0];
  if (approved === carrier) return slots;
  const next = slots.slice(0, -1);
  next.splice(destination, 0, approved);
  return next;
}

/** Withdraw an approval. The machine frame comes back, with its own metadata. */
export function unapprove(
  slots: OperatorSlot[],
  index: number,
): OperatorSlot[] {
  return replace(slots, index, (slot, machine) =>
    withApproval(slot, machine, null, null),
  );
}

/** How many slots a person has ruled on, by source. Header material. */
export function approvalCounts(slots: OperatorSlot[]): {
  approved: number;
  suggested: number;
  bySource: Record<ApprovalSource, number>;
} {
  const bySource: Record<ApprovalSource, number> = {
    original: 0,
    center_suggestion: 0,
    group_reassignment: 0,
    decoded_manual: 0,
    manual_injection: 0,
    manual_keyframe_import: 0,
    within_video_search: 0,
  };
  let approved = 0;
  let suggested = 0;
  for (const slot of slots) {
    if (slot.centerSuggestedFrameId != null) suggested += 1;
    if (slot.approvedFrameId == null) continue;
    approved += 1;
    if (slot.approvalSource) bySource[slot.approvalSource] += 1;
  }
  return { approved, suggested, bySource };
}

/**
 * The centring moves for one query, out of a whole `--report` file.
 *
 * The report writes `rank` as a string and the slot holds a number, so the
 * conversion happens here rather than at four call sites.
 */
export function centerMovesFor(
  report: unknown,
  queryId: string,
): Map<number, CenterMove> {
  const out = new Map<number, CenterMove>();
  if (report === null || typeof report !== "object") return out;
  const moves = (report as { moves?: unknown }).moves;
  if (!Array.isArray(moves)) return out;
  for (const raw of moves) {
    if (raw === null || typeof raw !== "object") continue;
    const move = raw as Record<string, unknown>;
    if (String(move.query_id ?? "") !== queryId) continue;
    const rank = Number(move.rank);
    const from = Number(move.from);
    const to = Number(move.to);
    if (
      !Number.isInteger(rank) ||
      !Number.isInteger(from) ||
      !Number.isInteger(to)
    )
      continue;
    out.set(rank, { rank, videoId: String(move.video_id ?? ""), from, to });
  }
  return out;
}
