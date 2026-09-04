import { exportVideoId } from "./reviewFrame.ts";
import type { OperatorSlot } from "./types.ts";

/** Titles belong to videos, not to the immutable carrier of a human edit. */
export function reviewVideoTitle(
  slot: OperatorSlot,
  slots: readonly OperatorSlot[],
): string {
  const videoId = exportVideoId(slot);
  if (slot.video_id === videoId && slot.title.trim()) return slot.title;
  return (
    slots.find(
      (candidate) => candidate.video_id === videoId && candidate.title.trim(),
    )?.title ?? ""
  );
}
