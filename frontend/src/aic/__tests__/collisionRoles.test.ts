/**
 * STAYER / MOVER — derived from identity, not from position.
 *
 * The shape under test is q8's, the one measured in the Round 1 rehearsal:
 * rank 1 and rank 2 both end up on `L30_V017/3010` because centring walked
 * rank 2 there from 2986, while rank 1 never moved. Rank 1 is the STAYER and
 * the reason the group cannot be resolved by "skip the move" — there is no
 * move on it to skip.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { assignCollisionGroups, collisionGroups } from "../collision.ts";
import {
  groupsWithRoles,
  memberRole,
  nextUnresolved,
  stayerNote,
  withRoles,
} from "../collisionRoles.ts";
import {
  approveGroupFrame,
  approveSuggested,
  loadMachineSlots,
} from "../reviewFrame.ts";
import type { AicResultItem, OperatorSlot } from "../types.ts";

function result(rank: number, frameId: number, videoId = "L30_V017"): AicResultItem {
  return {
    rank,
    video_id: videoId,
    frame_id: frameId,
    frame_ids: [frameId],
    score: 1 / rank,
    arms: ["arm1"],
    arm_ranks: { arm1: rank - 1 },
    n: frameId,
    pts_time: frameId / 25,
    shot_id: 38,
    title: "",
    youtube_url: "",
    thumbnail_url: "",
    keyframe_path: "",
    keyframe_url: "",
    keyframe_available: false,
  };
}

/** rank 1 on 3010 (untouched), rank 2 suggested from 2986 onto 3010. */
function q8Shape(): OperatorSlot[] {
  let slots = loadMachineSlots([result(1, 3010), result(2, 2986), result(3, 4100)]);
  slots = slots.map((slot, i) =>
    i === 1 ? { ...slot, centerSuggestedFrameId: 3010 } : slot,
  );
  slots = approveSuggested(slots, 1);
  return assignCollisionGroups(slots);
}

describe("collision roles", () => {
  it("labels the member that never left its own machine frame a STAYER", () => {
    const groups = groupsWithRoles(collisionGroups(q8Shape()));
    assert.equal(groups.length, 1);

    const byRank = Object.fromEntries(groups[0].members.map((m) => [m.rank, m.role]));
    assert.equal(byRank[1], "STAYER");
    assert.equal(byRank[2], "MOVER");
    assert.equal(groups[0].stayerCount, 1);
  });

  it("keeps the label when the STAYER is dragged to another rank", () => {
    // The bug this rules out: `rank === originalRank` would relabel rank 1 the
    // moment somebody moved it, even though its frame never changed.
    const slots = q8Shape();
    const reordered = [slots[2], slots[1], slots[0]];
    const groups = groupsWithRoles(collisionGroups(assignCollisionGroups(reordered)));

    const stayer = groups[0].members.find((m) => m.role === "STAYER");
    assert.equal(stayer?.rank, 1, "identity did not change, so neither does the label");
  });

  it("calls a member a MOVER once a person approves a different frame on it", () => {
    // Nobody reordered anything. Rank 1 is approved onto rank 3's frame, which
    // makes a *new* group out of ranks 1 and 3 — and rank 1, which had been the
    // STAYER a moment ago, is now the one that moved.
    const slots = assignCollisionGroups(approveGroupFrame(q8Shape(), 0, 4100));
    const groups = groupsWithRoles(collisionGroups(slots));

    const group = groups.find((g) => g.members.some((m) => m.rank === 3));
    assert.ok(group, "ranks 1 and 3 now answer with the same identity");
    const byRank = Object.fromEntries(group.members.map((m) => [m.rank, m.role]));
    assert.equal(byRank[1], "MOVER");
    assert.equal(byRank[3], "STAYER");
  });

  it("reports zero STAYERs rather than picking one", () => {
    let slots = loadMachineSlots([result(1, 3010), result(2, 2986)]);
    slots = slots.map((slot) => ({ ...slot, centerSuggestedFrameId: 4444 }));
    slots = approveSuggested(slots, 0);
    slots = approveSuggested(slots, 1);
    const group = withRoles(collisionGroups(assignCollisionGroups(slots))[0]);

    assert.equal(group.stayerCount, 0);
    assert.match(stayerNote(group), /No member of this group/);
  });

  it("reports more than one STAYER rather than picking one", () => {
    // Two ranks whose *machine* frames were already the same identity. Nothing
    // moved, so both are STAYERs, and "keep the one that did not move" names
    // neither — which the panel has to say rather than guess at.
    const slots = assignCollisionGroups(
      loadMachineSlots([result(1, 3010), result(2, 3010)]),
    );
    const group = withRoles(collisionGroups(slots)[0]);

    assert.equal(group.stayerCount, 2);
    assert.match(stayerNote(group), /2 members still hold/);
  });

  it("counts a three-wide group with one stayer as exactly that", () => {
    let slots = loadMachineSlots([result(1, 3010), result(2, 2986), result(3, 4100)]);
    slots = approveGroupFrame(slots, 1, 3010);
    slots = approveGroupFrame(slots, 2, 3010);
    const group = withRoles(collisionGroups(assignCollisionGroups(slots))[0]);

    assert.equal(group.members.length, 3);
    assert.equal(group.stayerCount, 1);
    assert.equal(stayerNote(group), "");
  });

  it("says UNKNOWN for a slot that never went through a lock", () => {
    assert.equal(
      memberRole({
        index: 0,
        rank: 1,
        videoId: "L30_V017",
        machineFrameId: null,
        suggestedFrameId: null,
        approvedFrameId: null,
        approvalSource: null,
        exportFrameId: 3010,
        removed: false,
        machineKeyframeUrl: "",
        machineKeyframePath: "",
        machineN: null,
        machinePtsTime: null,
        currentKeyframeUrl: "",
      }),
      "UNKNOWN",
    );
  });

  it("says nothing extra for the ordinary one-stayer group", () => {
    const group = withRoles(collisionGroups(q8Shape())[0]);
    assert.equal(stayerNote(group), "");
  });

  it("walks unresolved groups and wraps at the end", () => {
    let slots = loadMachineSlots([
      result(1, 10),
      result(2, 10),
      result(3, 20),
      result(4, 20),
    ]);
    slots = assignCollisionGroups(slots);
    const groups = groupsWithRoles(collisionGroups(slots));
    assert.deepEqual(
      groups.map((g) => g.id),
      ["G001", "G002"],
    );

    assert.equal(nextUnresolved(groups, null)?.id, "G001");
    assert.equal(nextUnresolved(groups, "G001")?.id, "G002");
    assert.equal(nextUnresolved(groups, "G002")?.id, "G001");
  });

  it("has no next group once every one is resolved", () => {
    let slots = loadMachineSlots([result(1, 10), result(2, 10)]);
    slots = assignCollisionGroups(slots);
    slots = approveGroupFrame(slots, 1, 99);
    const groups = groupsWithRoles(collisionGroups(slots));

    assert.equal(groups[0].resolved, true);
    assert.equal(nextUnresolved(groups, null), null);
  });
});
