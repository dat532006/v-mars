/**
 * FE-4 — collision groups and the gate that will not let one through.
 *
 * The measured numbers this mirrors, from `aic_collision_report.py` over the
 * Round 1 rehearsal artifact: 44 wasted slots, 43 groups, histogram
 * `{2: 42, 3: 1}`, 28 queries affected. All 43 groups contain at least one row
 * that never moved, which is why the "skip the move when the target is taken"
 * patch only got 44 down to 24 and why nothing here resolves anything.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  assignCollisionGroups,
  canFreeze,
  collisionBlockedReason,
  collisionGroups,
  duplicateSlotCount,
  unresolvedCollisionCount,
} from "../collision.ts";
import {
  approveGroupFrame,
  approveOriginal,
  exportFrameId,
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
    shot_id: 1,
    title: "",
    youtube_url: "",
    thumbnail_url: "",
    keyframe_path: "",
    keyframe_url: "",
    keyframe_available: false,
  };
}

/** Slots already centred onto the frames given, with groups stamped. */
function centred(frames: [number, number, string?][]): OperatorSlot[] {
  const slots = loadMachineSlots(
    frames.map(([rank, frame, video], i) => result(rank ?? i + 1, frame, video)),
  );
  return assignCollisionGroups(slots);
}

describe("counting", () => {
  it("counts wasted slots, not groups", () => {
    // Three ranks on one frame waste two guesses, not one.
    const slots = centred([
      [1, 3010],
      [2, 3010],
      [3, 3010],
    ]);
    assert.equal(duplicateSlotCount(slots), 2);
    assert.equal(collisionGroups(slots).length, 1);
  });

  it("is zero for a clean ranking", () => {
    const slots = centred([
      [1, 10],
      [2, 20],
      [3, 30],
    ]);
    assert.equal(duplicateSlotCount(slots), 0);
    assert.equal(collisionGroups(slots).length, 0);
    assert.equal(collisionBlockedReason(slots), "");
    assert.equal(canFreeze(slots), true);
  });

  it("does not confuse the same frame under two different videos", () => {
    const slots = centred([
      [1, 3010, "L30_V017"],
      [2, 3010, "L21_V001"],
    ]);
    assert.equal(duplicateSlotCount(slots), 0);
    assert.equal(canFreeze(slots), true);
  });
});

describe("grouping", () => {
  it("numbers groups G001… in first-member order, like the CLI report", () => {
    const slots = centred([
      [1, 100],
      [2, 500],
      [3, 500],
      [4, 100],
      [5, 900],
    ]);
    const groups = collisionGroups(slots);
    assert.deepEqual(
      groups.map((group) => group.id),
      ["G001", "G002"],
    );
    // G001 is the group whose first member appears earliest in the file.
    assert.deepEqual(groups[0].members.map((m) => m.rank), [1, 4]);
    assert.deepEqual(groups[1].members.map((m) => m.rank), [2, 3]);
  });

  it("shows every member with machine, suggestion, approval and export frame", () => {
    let slots = loadMachineSlots([result(1, 2986), result(2, 3010)]);
    slots = slots.map((slot, i) =>
      i === 0
        ? { ...slot, centerSuggestedFrameId: 3010, frame_id: 3010, approvedFrameId: 3010,
            approvalSource: "center_suggestion" as const }
        : { ...slot, centerSuggestedFrameId: 3010 },
    );
    slots = assignCollisionGroups(slots);
    const [group] = collisionGroups(slots);

    assert.equal(group.members.length, 2);
    assert.deepEqual(group.members.map((m) => m.machineFrameId), [2986, 3010]);
    assert.deepEqual(group.members.map((m) => m.suggestedFrameId), [3010, 3010]);
    assert.deepEqual(group.members.map((m) => m.exportFrameId), [3010, 3010]);
    assert.equal(group.members[0].approvalSource, "center_suggestion");
    assert.equal(group.videoId, "L30_V017");
  });

  it("leaves non-colliding rows out of every group", () => {
    const slots = centred([
      [1, 100],
      [2, 100],
      [3, 900],
    ]);
    assert.equal(slots[2].collisionGroupId, null);
    assert.equal(collisionGroups(slots)[0].members.length, 2);
  });

  it("skips TRAKE rows — a tuple's identity is the whole tuple", () => {
    const slots = assignCollisionGroups(
      loadMachineSlots([
        { ...result(1, 100), frame_ids: [100, 200] },
        { ...result(2, 100), frame_ids: [100, 300] },
      ]),
    );
    assert.equal(duplicateSlotCount(slots), 0);
    assert.equal(collisionGroups(slots).length, 0);
    assert.equal(canFreeze(slots), true);
  });
});

describe("the gate", () => {
  it("blocks while a group is unresolved, and says how many slots are wasted", () => {
    const slots = centred([
      [1, 3010],
      [2, 3010],
    ]);
    assert.equal(unresolvedCollisionCount(slots), 1);
    assert.equal(canFreeze(slots), false);
    const reason = collisionBlockedReason(slots);
    assert.match(reason, /1 slot\(s\)/);
    assert.match(reason, /1 unresolved group/);
  });

  it("blocks a three-member group that is only half sorted out", () => {
    let slots = centred([
      [1, 3010],
      [2, 3010],
      [3, 3010],
    ]);
    slots = approveGroupFrame(slots, 0, 2986);
    assert.equal(duplicateSlotCount(slots), 1);
    assert.equal(unresolvedCollisionCount(slots), 1);
    assert.equal(canFreeze(slots), false);
  });

  it("passes once every member of the three has its own frame", () => {
    let slots = centred([
      [1, 3010],
      [2, 3010],
      [3, 3010],
    ]);
    slots = approveGroupFrame(slots, 0, 2986);
    slots = approveGroupFrame(slots, 1, 3050);
    slots = approveOriginal(slots, 2);

    assert.deepEqual(slots.map(exportFrameId), [2986, 3050, 3010]);
    assert.equal(duplicateSlotCount(slots), 0);
    assert.equal(unresolvedCollisionCount(slots), 0);
    assert.equal(collisionGroups(slots)[0].resolved, true);
    assert.equal(canFreeze(slots), true);
    assert.equal(collisionBlockedReason(slots), "");
  });

  it("blocks when both members are approved onto the same frame", () => {
    let slots = centred([
      [1, 3010],
      [2, 3010],
    ]);
    slots = approveOriginal(slots, 0);
    slots = approveOriginal(slots, 1);
    // Two decisions were made; neither resolved anything.
    assert.equal(duplicateSlotCount(slots), 1);
    assert.equal(canFreeze(slots), false);
  });

  it("blocks a collision a person creates outside any detected group", () => {
    let slots = centred([
      [1, 100],
      [2, 200],
      [3, 300],
    ]);
    assert.equal(canFreeze(slots), true);
    slots = approveGroupFrame(slots, 2, 100);
    assert.equal(duplicateSlotCount(slots), 1);
    assert.equal(canFreeze(slots), false);
    assert.match(collisionBlockedReason(slots), /already answers with/);
  });

  it("refuses “resolution” by excluding a member — the slot is still spent", () => {
    const slots = centred([
      [1, 3010],
      [2, 3010],
    ]);
    const dropped = slots.map((slot, i) => (i === 1 ? { ...slot, removed: true } : slot));
    // The naive count is now clean...
    assert.equal(duplicateSlotCount(dropped), 0);
    // ...and the gate still says no.
    assert.equal(canFreeze(dropped), false);
    assert.match(collisionBlockedReason(dropped), /excluding a row/);
    assert.match(collisionBlockedReason(dropped), /G001/);
  });
});

describe("q8 — the case that made all of this necessary", () => {
  it("resolves to zero duplicates with rank 1 keeping the centred frame", () => {
    // Machine: r1 2986, r2 3010. Centring sent both to 3010.
    let slots = loadMachineSlots([result(1, 2986), result(2, 3010)]);
    slots = slots.map((slot) => ({ ...slot, centerSuggestedFrameId: 3010 }));
    // Centring applied as a rewrite is the state the rehearsal shipped:
    slots = [
      { ...slots[0], frame_id: 3010, frame_ids: [3010], approvedFrameId: 3010,
        approvalSource: "center_suggestion" as const },
      slots[1],
    ];
    slots = assignCollisionGroups(slots);

    assert.equal(collisionGroups(slots).length, 1);
    assert.equal(duplicateSlotCount(slots), 1);
    assert.equal(canFreeze(slots), false);

    // The human decision: rank 2 takes back 2986.
    slots = approveGroupFrame(slots, 1, 2986);

    assert.deepEqual(slots.map(exportFrameId), [3010, 2986]);
    assert.equal(duplicateSlotCount(slots), 0);
    assert.equal(unresolvedCollisionCount(slots), 0);
    assert.equal(collisionGroups(slots)[0].resolved, true);
    assert.equal(canFreeze(slots), true);
    // rank 1 still holds 3010 — the frame that is the GT hit.
    assert.equal(exportFrameId(slots[0]), 3010);
    // Neither slot was left blank, and the machine frames are untouched.
    assert.equal(slots.length, 2);
    assert.deepEqual(slots.map((s) => s.machine?.frameId), [2986, 3010]);
  });
});
