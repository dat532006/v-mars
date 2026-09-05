/**
 * Turning "the operator looked at a real frame" into "the submission carries
 * that frame id" (A4).
 *
 * Every slot on the review screen starts life as a BTC *keyframe*: one of the
 * 177,321 pictures on a grid whose median spacing is 2.16 s. The scored answer
 * is an original-video frame index inside a window that is "thường dưới 10
 * frame" for TRAKE — 0.40 s at 25 fps. So for the two task types that are worth
 * the most per query, the engine's slot is usually near the answer and almost
 * never *is* the answer, and no amount of reordering fixes that.
 *
 * `/api/aic/filmstrip` decodes the real frames; these functions are what
 * happens after the human clicks one. They are plain functions over plain
 * arrays on purpose — the export path is the thing that must be provable, and
 * `slotsToAnswers` is the exact mapping the app hands to `/export`, so a test
 * can follow a picked frame all the way to the payload without a DOM.
 */

import {
  approveDecodedFrame,
  exportFrameId,
  exportVideoId,
} from "./reviewFrame.ts";
import type { ExportAnswer } from "./api";
import type {
  AicQueryType,
  OperatorSlot,
  VideoBackedProvenance,
} from "./types";

/**
 * Replace one slot's frame with a frame the operator decoded and chose.
 *
 * Returns the original array unchanged when the request cannot be honoured, so
 * a stray keystroke cannot quietly corrupt a reviewed list. For TRAKE,
 * `eventIndex` says which moment of the tuple is being replaced; the tuple's
 * width is fixed by the manifest and is never changed here — a row with the
 * wrong number of frames scores zero for the whole query.
 */
export function pickFrame(
  slots: OperatorSlot[],
  index: number,
  frameId: number,
  eventIndex = 0,
  provenance?: VideoBackedProvenance,
): OperatorSlot[] {
  if (index < 0 || index >= slots.length) return slots;
  if (!Number.isInteger(frameId) || frameId < 0) return slots;
  const slot = slots[index];
  // A pinned slot goes through the review model instead, which records the
  // decision as `approvedFrameId` + `decoded_manual` and leaves the engine's
  // frame intact. Below, the pick overwrites `frame_id` outright and the
  // machine's answer is gone for good — unrecoverable without pinning again.
  //
  // Only the head moment takes this branch: `approvedFrameId` is one number,
  // and a TRAKE tuple's later moments are not identities the collision gate
  // scores. Those keep the path below, which spreads the slot and so carries
  // `machine` through untouched.
  if (slot.machine && (slot.frame_ids.length === 1 || eventIndex === 0)) {
    const next = approveDecodedFrame(slots, index, frameId);
    if (next === slots) return slots;
    const picked = next[index];
    const pickedFrameIds = [
      ...(slot.pickedFrameIds ?? []).filter(
        (f) => picked.frame_ids.includes(f) && f !== frameId,
      ),
      frameId,
    ];
    next[index] = {
      ...picked,
      pickedFrameIds,
      pickedFrame: true,
      videoBackedProvenance: provenance,
    };
    return next;
  }
  const isTrake = slot.frame_ids.length > 1;
  if (isTrake && (eventIndex < 0 || eventIndex >= slot.frame_ids.length))
    return slots;

  const frameIds = isTrake
    ? slot.frame_ids.map((f, i) => (i === eventIndex ? frameId : f))
    : [frameId];
  // Provenance follows the frame that was replaced, and only that one. Any
  // previously picked frame of this tuple keeps its claim as long as it is still
  // in the row — replacing moment 2 does not un-pick moment 1, and it does not
  // pick moments 3 and 4 either (F-PROV-002).
  const pickedFrameIds = [
    ...(slot.pickedFrameIds ?? []).filter(
      (f) => frameIds.includes(f) && f !== frameId,
    ),
    frameId,
  ];
  const next = slots.slice();
  next[index] = {
    ...slot,
    // KIS/Q&A submit `frame_id`; TRAKE submits the tuple and shows its head.
    frame_id: frameIds[0],
    frame_ids: frameIds,
    pickedFrameIds,
    // The keyframe metadata described the *old* frame. Keeping `n`/`pts_time`
    // would leave the panel showing a keyframe ordinal for a frame that has no
    // keyframe, which is precisely the confusion this feature exists to end.
    n: null,
    pts_time: null,
    keyframe_url: "",
    keyframe_available: false,
    pickedFrame: true,
    videoBackedProvenance: provenance,
  };
  return next;
}

/**
 * The `/export` rows for a reviewed order — the single mapping from screen to
 * submission.
 *
 * `answerText` is the answer recorded for the query that *owns* this list, not
 * whatever is in the live box; the two differ exactly when the list on screen
 * belongs to another query, which is when it matters.
 */
export function slotsToAnswers(
  slots: OperatorSlot[],
  queryType: AicQueryType,
  answerText: string,
): ExportAnswer[] {
  return slots.map((slot) => ({
    video_id: exportVideoId(slot),
    // Derived, never the machine frame: `approved ?? machine` for a pinned
    // slot, and plain `frame_id` for a legacy one. The engine's own answer
    // travels nowhere near the submission — it exists so a rerun can be
    // compared against it, not so it can be sent by accident.
    frame_id: exportFrameId(slot),
    frame_ids: slot.frame_ids,
    answer_text: queryType === "qa" ? answerText : "",
    // Carries the one signal that distinguishes this frame from a --density
    // guess: a human decoded it and looked at it. Dropping it here is what
    // made --allow-decoded-frames unable to tell the two apart.
    picked_frame: slot.pickedFrame === true,
    // Per frame. The server rejects a multi-frame row that sets the boolean
    // without naming frames, so sending the list is not optional for TRAKE.
    picked_frame_ids: slot.pickedFrameIds ?? [],
  }));
}

/** How many slots hold a human-picked, decoded frame rather than a keyframe. */
export function pickedFrameCount(slots: OperatorSlot[]): number {
  return slots.filter((slot) => slot.pickedFrame === true).length;
}
