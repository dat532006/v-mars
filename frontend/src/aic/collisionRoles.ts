/**
 * Who in a collision group is still where the engine put them.
 *
 * `collision.ts` groups the rows and refuses to choose between them; this adds
 * the one label a person resolving a group actually needs — *which member
 * never moved*. That member is the reason the group exists: centring walks
 * each row to a safer frame independently, and a group forms when one row is
 * walked onto an identity another row already held. The one that never moved
 * has no move to undo, which is why the "skip the move when the target is
 * taken" rule measured 44 duplicates down to only 24.
 *
 * **The label is derived from identity, never from rank.** A member is a
 * STAYER when what it would submit right now is still its own machine
 * identity — the pair `(video_id, machine.frameId)`. Dragging it to rank 12
 * does not change that, and neither does dragging something else above it.
 *
 * The earlier design derived this as `rank === originalRank`, which is a
 * different question with the same answer most of the time: it says "nobody
 * reordered this row", not "this row still holds the engine's frame". The two
 * come apart in both directions — reorder a member whose frame is untouched and
 * it stops looking like a STAYER; approve a different frame on a member nobody
 * moved and it keeps looking like one — and the second of those is the reading
 * that sends an operator to resolve a group that is already resolved.
 *
 * A group with no STAYER, or with several, is reported as exactly that. Both
 * are legitimate: every member may have been moved, or two members may have
 * been approved back onto their own machine frames while a third collides with
 * one of them. Forcing the label onto exactly one member would invent a fact.
 */

import type { CollisionGroup, CollisionMember } from "./collision";

/** `STAYER` — still submitting its own machine identity. `MOVER` — not. */
export type CollisionRole = "STAYER" | "MOVER" | "UNKNOWN";

export interface RoledMember extends CollisionMember {
  role: CollisionRole;
}

export interface RoledGroup extends Omit<CollisionGroup, "members"> {
  members: RoledMember[];
  /** How many members still hold their own machine identity. Often 1, not always. */
  stayerCount: number;
}

/**
 * The role of one member.
 *
 * `UNKNOWN` is for a member with no machine record at all — a slot that never
 * went through a lock. It cannot be a STAYER (there is no machine identity to
 * still be holding) and calling it a MOVER would claim a person moved it.
 */
export function memberRole(member: CollisionMember): CollisionRole {
  if (member.machineFrameId === null) return "UNKNOWN";
  // `exportFrameId` already resolves `approved ?? machine`; the video id cannot
  // change on a slot, so the pair reduces to comparing the frame — but the
  // comparison is written as the pair it is, because "identity is a pair" is
  // the rule that keeps being got wrong elsewhere (Q&A confirmation, F3).
  return member.exportFrameId === member.machineFrameId ? "STAYER" : "MOVER";
}

export function withRoles(group: CollisionGroup): RoledGroup {
  const members = group.members.map((member) => ({
    ...member,
    role: memberRole(member),
  }));
  return {
    ...group,
    members,
    stayerCount: members.filter((m) => m.role === "STAYER").length,
  };
}

export function groupsWithRoles(groups: CollisionGroup[]): RoledGroup[] {
  return groups.map(withRoles);
}

/**
 * The sentence under a group panel, when there is one worth saying.
 *
 * Empty for the ordinary shape (exactly one STAYER) — the labels on the cards
 * already say it. The two unusual shapes get named, because an operator
 * looking for "the one that did not move" needs to be told when there is not
 * exactly one rather than left to count.
 */
export function stayerNote(group: RoledGroup): string {
  if (group.stayerCount === 1) return "";
  if (group.stayerCount === 0) {
    return (
      "No member of this group still holds its own machine frame — every one of " +
      "them was moved onto this identity. There is no row here to leave alone; " +
      "each needs a frame of its own."
    );
  }
  return (
    `${group.stayerCount} members still hold their own machine frame. That is ` +
    `legitimate — they were different frames to begin with, and something else ` +
    `was approved onto one of them — but it means "keep the one that did not ` +
    `move" does not name a single row here.`
  );
}

/** The next group still worth opening, or null. Drives "jump to next unresolved". */
export function nextUnresolved(
  groups: RoledGroup[],
  afterId: string | null,
): RoledGroup | null {
  const unresolved = groups.filter((group) => !group.resolved);
  if (unresolved.length === 0) return null;
  if (afterId === null) return unresolved[0];
  const index = unresolved.findIndex((group) => group.id === afterId);
  // Wraps: an operator working through groups should not have to scroll back
  // to the top to reach the two they skipped.
  return unresolved[(index + 1) % unresolved.length] ?? unresolved[0];
}
