/**
 * Collision groups: two ranks of one query answering with the same picture.
 *
 * A query gets 100 guesses. Two rows holding the same `(video_id, frame_id)`
 * spend two of them on one identity, so the second is worth nothing — and the
 * submission still looks full. Round 1's rehearsal shipped 44 such rows across
 * 28 queries before anyone counted them, because retrieval never produces the
 * state: centring does, one row at a time, with no view of the others.
 *
 * Two things this module deliberately does **not** do:
 *
 * - It does not resolve anything. Every resolution is a human decision recorded
 *   through `reviewFrame`. The one automatic rule anybody proposed — "skip the
 *   move when the target is taken" — was measured against the real artifact and
 *   took 44 duplicates down to 24, because in all 43 groups at least one member
 *   never moved and therefore has no move to skip.
 * - It does not drop members. Excluding one row of a colliding pair makes the
 *   duplicate count fall while still wasting the slot, so that is reported as a
 *   block of its own rather than accepted as a fix.
 *
 * Mirrors `scripts/aic_collision_report.py` — same grouping, same ordering, same
 * refusal to choose.
 */

import { exportFrameId, exportVideoId } from "./reviewFrame.ts";
import type { ApprovalSource } from "./reviewFrame";
import type { OperatorSlot } from "./types";

export interface CollisionMember {
  /** Position in the slot array — what the approval functions take. */
  index: number;
  rank: number;
  videoId: string;
  machineFrameId: number | null;
  suggestedFrameId: number | null;
  approvedFrameId: number | null;
  approvalSource: ApprovalSource | null;
  /** What this member would submit right now. */
  exportFrameId: number;
  removed: boolean;
  /**
   * Enough of the engine's keyframe record to put a picture on the screen and
   * to hand back as metadata when another member is reassigned onto this frame.
   *
   * Carried here rather than fetched: every candidate a person can choose while
   * resolving a group is some member's machine frame, and the server already
   * sent the image URL for each of those with the pinned ranking. A panel that
   * had to call `/api/aic/frame` per candidate would be showing pictures one
   * network round-trip after the button they belong to.
   */
  machineKeyframeUrl: string;
  machineKeyframePath: string;
  machineN: number | null;
  machinePtsTime: number | null;
  /** The image for what this member submits right now — "" when there is none. */
  currentKeyframeUrl: string;
}

export interface CollisionGroup {
  id: string;
  videoId: string;
  /** The identity the members originally shared — what made them a group. */
  collidingFrameId: number;
  members: CollisionMember[];
  /** Every member now submits a distinct identity, and none was dropped. */
  resolved: boolean;
}

function identity(slot: OperatorSlot): string {
  return `${exportVideoId(slot)}#${exportFrameId(slot)}`;
}

/**
 * Slots that would actually be written *and* whose identity is a single frame.
 *
 * Excluded rows submit nothing. TRAKE rows are skipped for the same reason the
 * server's gate skips them: a TRAKE answer's identity is its whole event tuple,
 * not its first moment, and centring never touches a TRAKE row — so the state
 * this module exists to catch cannot arise there.
 */
function holdsOneIdentity(slot: OperatorSlot): boolean {
  return !slot.removed && slot.frame_ids.length <= 1;
}

function exportable(slots: OperatorSlot[]): OperatorSlot[] {
  return slots.filter(holdsOneIdentity);
}

function identityCounts(slots: OperatorSlot[]): Map<string, number> {
  const counts = new Map<string, number>();
  for (const slot of exportable(slots)) {
    const key = identity(slot);
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  return counts;
}

/**
 * Wasted slots, not groups.
 *
 * Three rows on one frame waste two slots, not one. This is the number the
 * validator warns about and the number that must reach zero.
 */
export function duplicateSlotCount(slots: OperatorSlot[]): number {
  let wasted = 0;
  for (const count of identityCounts(slots).values()) {
    if (count > 1) wasted += count - 1;
  }
  return wasted;
}

/**
 * Stamp `collisionGroupId` on every row that currently shares an identity.
 *
 * Run once, after suggestions are loaded — the group ids then stay put while a
 * person works through them, instead of vanishing from under the panel as each
 * decision lands. Ids are `G001…` in first-member order, exactly as
 * `aic_collision_report.py` numbers them, so the two can be read side by side.
 */
export function assignCollisionGroups(slots: OperatorSlot[]): OperatorSlot[] {
  const first = new Map<string, number>();
  const order: string[] = [];
  const counts = identityCounts(slots);
  slots.forEach((slot, index) => {
    if (!holdsOneIdentity(slot)) return;
    const key = identity(slot);
    if ((counts.get(key) ?? 0) < 2) return;
    if (!first.has(key)) {
      first.set(key, index);
      order.push(key);
    }
  });
  order.sort((a, b) => (first.get(a) ?? 0) - (first.get(b) ?? 0));
  const groupOf = new Map<string, string>();
  order.forEach((key, i) => {
    groupOf.set(key, `G${String(i + 1).padStart(3, "0")}`);
  });
  return slots.map((slot) => {
    const id = holdsOneIdentity(slot) ? groupOf.get(identity(slot)) : undefined;
    return { ...slot, collisionGroupId: id ?? null };
  });
}

/**
 * The groups as the panel shows them, in id order.
 *
 * `resolved` is recomputed from the *current* export identities every time, so
 * it answers "is this group finished" rather than "did somebody press a
 * button" — approving two members onto the same frame is not resolution.
 */
export function collisionGroups(slots: OperatorSlot[]): CollisionGroup[] {
  const counts = identityCounts(slots);
  const byId = new Map<
    string,
    { videoId: string; members: CollisionMember[] }
  >();
  slots.forEach((slot, index) => {
    const id = slot.collisionGroupId;
    if (!id) return;
    let group = byId.get(id);
    if (!group) {
      group = { videoId: exportVideoId(slot), members: [] };
      byId.set(id, group);
    }
    group.members.push({
      index,
      rank: slot.originalRank,
      videoId: exportVideoId(slot),
      machineFrameId: slot.machine ? slot.machine.frameId : null,
      suggestedFrameId: slot.centerSuggestedFrameId ?? null,
      approvedFrameId: slot.approvedFrameId ?? null,
      approvalSource: slot.approvalSource ?? null,
      exportFrameId: exportFrameId(slot),
      removed: slot.removed,
      machineKeyframeUrl: slot.machine ? slot.machine.keyframeUrl : "",
      machineKeyframePath: slot.machine ? slot.machine.keyframePath : "",
      machineN: slot.machine ? slot.machine.n : null,
      machinePtsTime: slot.machine ? slot.machine.ptsTime : null,
      currentKeyframeUrl: slot.keyframe_url,
    });
  });
  return [...byId.entries()]
    .sort((a, b) => (a[0] < b[0] ? -1 : 1))
    .map(([id, group]) => {
      const dropped = group.members.some((member) => member.removed);
      const clean = group.members.every(
        (member) =>
          (counts.get(`${member.videoId}#${member.exportFrameId}`) ?? 0) === 1,
      );
      return {
        id,
        videoId: group.videoId,
        // Whatever the members were sent to; for a resolved group this is
        // simply the first member's current frame, which is harmless.
        collidingFrameId: group.members[0]?.exportFrameId ?? 0,
        members: group.members.sort((a, b) => a.rank - b.rank),
        resolved: clean && !dropped,
      };
    });
}

export function unresolvedCollisionCount(slots: OperatorSlot[]): number {
  return collisionGroups(slots).filter((group) => !group.resolved).length;
}

/**
 * Why the collision state blocks freeze/export. Empty string means it does not.
 *
 * Checks the raw duplicate count too, so a collision a person *creates* — by
 * approving a frame that another rank already holds — blocks just as hard as
 * one centring produced, even though it belongs to no detected group.
 */
export function collisionBlockedReason(slots: OperatorSlot[]): string {
  const dropped = collisionGroups(slots).filter((group) =>
    group.members.some((member) => member.removed),
  );
  if (dropped.length > 0) {
    return (
      `${dropped.length} collision group(s) were “resolved” by excluding a row ` +
      `(${dropped.map((group) => group.id).join(", ")}) — that still spends the slot. ` +
      `Give every member its own frame instead.`
    );
  }
  const wasted = duplicateSlotCount(slots);
  if (wasted > 0) {
    const groups = unresolvedCollisionCount(slots);
    return (
      `${wasted} slot(s) answer with a frame another rank already answers with ` +
      `(${groups} unresolved group(s)) — each one spends a guess on an identity ` +
      `that is already submitted. Resolve every group before exporting.`
    );
  }
  return "";
}

/** The freeze gate: nothing leaves while a slot is still wasted. */
export function canFreeze(slots: OperatorSlot[]): boolean {
  return collisionBlockedReason(slots) === "";
}
