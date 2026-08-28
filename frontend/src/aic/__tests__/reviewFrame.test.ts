/**
 * FE-2 / FE-3 — the three-value frame model, and the q8 case it exists for.
 *
 * The rehearsal ran `aic_center_in_shot` as a rewrite of the ranking and it
 * produced 44 duplicate slots across 28 queries. q8 is the shape that proves no
 * per-row rule can undo that:
 *
 *     rank 1  machine 2986   centring suggests 3010
 *     rank 2  machine 3010   centring suggests 3010   (it was already centred)
 *
 * Both rows end on 3010. "Skip the move when the target is taken" leaves rank 2
 * sitting on 3010 and sends rank 1 nowhere — still a collision — and the
 * correct answer is a *permutation of the group*: rank 1 keeps 3010, rank 2
 * takes 2986, an identity it never owned. Only a group-level decision can say
 * that, which is why a person makes it and why `machine` must survive intact
 * for them to see what they are choosing between.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  applyCenterSuggestions,
  approvalCounts,
  approveDecodedFrame,
  approveGroupFrame,
  approveMappedFrame,
  approveOriginal,
  approveSuggested,
  centerMovesFor,
  exportFrameId,
  exportVideoId,
  injectMappedFrame,
  isReviewSlot,
  loadMachineSlots,
  machineFrameId,
  unapprove,
  type CenterMove,
} from "../reviewFrame.ts";
import type { AicResultItem, OperatorSlot } from "../types.ts";

function result(overrides: Partial<AicResultItem> = {}): AicResultItem {
  return {
    rank: 1,
    video_id: "L30_V017",
    frame_id: 2986,
    frame_ids: [2986],
    score: 0.5,
    arms: ["arm1"],
    arm_ranks: { arm1: 0 },
    n: 120,
    pts_time: 119.44,
    shot_id: 31,
    title: "a video",
    youtube_url: "",
    thumbnail_url: "",
    keyframe_path: "Keyframes/L30_V017/120.jpg",
    keyframe_url: "/api/aic/keyframe/L30_V017/120",
    keyframe_available: true,
    ...overrides,
  };
}

/** The q8 pair, with the real numbers. */
function q8(): OperatorSlot[] {
  return loadMachineSlots([
    result({ rank: 1, frame_id: 2986, frame_ids: [2986] }),
    result({
      rank: 2,
      frame_id: 3010,
      frame_ids: [3010],
      n: 121,
      pts_time: 120.4,
    }),
  ]);
}

/** Centring's proposal for q8: both rows to 3010. */
function q8Moves(): Map<number, CenterMove> {
  return new Map<number, CenterMove>([
    [1, { rank: 1, videoId: "L30_V017", from: 2986, to: 3010 }],
    [2, { rank: 2, videoId: "L30_V017", from: 3010, to: 3010 }],
  ]);
}

describe("loading a pinned ranking", () => {
  it("preserves all 100 X3 rows in their received order and official identity", () => {
    const results = Array.from({ length: 100 }, (_, index) =>
      result({
        rank: index + 1,
        video_id: index % 2 === 0 ? "L21_V001" : "L21_V002",
        frame_id: 900_099 - index,
        frame_ids: [900_099 - index],
        score: index + 1,
        arms: ["phase5", index % 2 === 0 ? "arm2" : "arm3"],
        arm_ranks: {},
        n: null,
        pts_time: null,
      }),
    );

    const slots = loadMachineSlots(results);

    assert.equal(slots.length, 100);
    assert.deepEqual(
      slots.map((slot) => [
        slot.originalRank,
        slot.machine?.videoId,
        slot.machine?.frameId,
      ]),
      results.map((item) => [item.rank, item.video_id, item.frame_id]),
    );
    assert.equal(slots.every((slot) => slot.removed === false), true);
    assert.equal(slots.every((slot) => slot.machine?.n === null), true);
  });

  it("records the engine's frame and approves nothing", () => {
    const [slot] = q8();
    assert.equal(machineFrameId(slot), 2986);
    assert.equal(slot.approvedFrameId, null);
    assert.equal(slot.approvalSource, null);
    assert.equal(slot.centerSuggestedFrameId, null);
    assert.equal(slot.collisionGroupId, null);
    assert.equal(isReviewSlot(slot), true);
  });

  it("exports the machine frame until somebody says otherwise", () => {
    assert.deepEqual(q8().map(exportFrameId), [2986, 3010]);
  });

  it("keeps the engine's keyframe metadata beside the engine's frame", () => {
    const [slot] = q8();
    assert.equal(slot.machine?.n, 120);
    assert.equal(slot.machine?.keyframeUrl, "/api/aic/keyframe/L30_V017/120");
    assert.equal(slot.machine?.keyframeAvailable, true);
  });

  it("freezes optional OCR evidence beside the machine frame", () => {
    const evidence = {
      schema_version: 2 as const,
      candidate_video_id: "L30_V017",
      candidate_frame_idx: 2986,
      visual_score: 0.55,
      ocr_score: 0.75,
      ocr_score_contribution: 0.2,
      ocr_text: "official sign",
      ocr_conf: 0.9,
      ocr_n_boxes: 1,
      ocr_provenance_digest: "a".repeat(64),
      occurrences: [
        {
          source_video_id: "L30_V017",
          source_n: 120,
          resolved_frame_idx: 2986,
          ocr_rank: 1,
          ocr_score: 0.75,
          ocr_score_contribution: 0.2,
          ocr_text: "official sign",
          ocr_conf: 0.9,
          ocr_n_boxes: 1,
          selected_for_candidate_score: true,
        },
      ],
    };
    const [slot] = loadMachineSlots([result({ ocr_evidence: evidence })]);
    assert.deepEqual(slot.machine?.ocrEvidence, evidence);
  });

  it("leaves a legacy slot alone — no machine record, `frame_id` is the answer", () => {
    const legacy: OperatorSlot = {
      ...result(),
      originalRank: 1,
      removed: false,
    };
    assert.equal(isReviewSlot(legacy), false);
    assert.equal(machineFrameId(legacy), null);
    assert.equal(exportFrameId(legacy), 2986);
  });
});

describe("official mapped manual injection", () => {
  it("inserts at rank 1, preserves list size, and leaves every machine record intact", () => {
    const before = loadMachineSlots([
      result({ rank: 1, video_id: "L1_V001", frame_id: 100, frame_ids: [100] }),
      result({ rank: 2, video_id: "L1_V002", frame_id: 200, frame_ids: [200] }),
      result({ rank: 3, video_id: "L1_V003", frame_id: 300, frame_ids: [300] }),
    ]);

    const after = injectMappedFrame(before, 0, "L9_V009", 999, {
      n: 77,
      ptsTime: 12.5,
      keyframeUrl: "/api/aic/keyframe/L9_V009/77",
    });

    assert.equal(after.length, before.length);
    assert.deepEqual(
      after.map((slot) => slot.originalRank),
      [3, 1, 2],
    );
    assert.equal(after[0].machine?.frameId, 300);
    assert.equal(exportVideoId(after[0]), "L9_V009");
    assert.equal(exportFrameId(after[0]), 999);
    assert.equal(after[0].approvalSource, "manual_injection");
    assert.equal(after[0].pickedFrame, undefined);
  });

  it("records a within-video choice without reordering or mutating machine identity", () => {
    const before = loadMachineSlots([
      result({ rank: 1, video_id: "L1_V001", frame_id: 100, frame_ids: [100] }),
      result({ rank: 2, video_id: "L1_V002", frame_id: 200, frame_ids: [200] }),
    ]);

    const after = approveMappedFrame(
      before,
      1,
      "L1_V002",
      225,
      { n: 8, ptsTime: 9.5, keyframePath: "Keyframes/L1_V002/008.jpg" },
      "within_video_search",
    );

    assert.deepEqual(
      after.map((slot) => slot.originalRank),
      [1, 2],
    );
    assert.equal(after[1].machine?.frameId, 200);
    assert.equal(exportFrameId(after[1]), 225);
    assert.equal(after[1].approvalSource, "within_video_search");
    assert.equal(approvalCounts(after).bySource.within_video_search, 1);
  });
});

describe("Case A — loading suggestions changes nothing that gets exported", () => {
  it("records the suggestion and moves no frame at all", () => {
    const before = q8();
    const { slots, applied, mismatched } = applyCenterSuggestions(
      before,
      q8Moves(),
    );

    assert.equal(applied, 2);
    assert.equal(mismatched, 0);
    assert.deepEqual(
      slots.map((s) => s.centerSuggestedFrameId),
      [3010, 3010],
    );
    // The bar: machine, approved and exported frames all unmoved.
    assert.deepEqual(slots.map(machineFrameId), [2986, 3010]);
    assert.deepEqual(
      slots.map((s) => s.approvedFrameId),
      [null, null],
    );
    assert.deepEqual(slots.map(exportFrameId), [2986, 3010]);
    assert.deepEqual(
      slots.map((s) => s.frame_id),
      [2986, 3010],
    );
  });

  it("ignores — and counts — a move built from a different ranking", () => {
    const moves = new Map<number, CenterMove>([
      [1, { rank: 1, videoId: "L30_V017", from: 9999, to: 3010 }],
    ]);
    const { slots, applied, mismatched } = applyCenterSuggestions(q8(), moves);

    assert.equal(applied, 0);
    assert.equal(mismatched, 1);
    assert.equal(slots[0].centerSuggestedFrameId, null);
  });

  it("ignores a move for a different video at the same rank", () => {
    const moves = new Map<number, CenterMove>([
      [1, { rank: 1, videoId: "L21_V001", from: 2986, to: 3010 }],
    ]);
    const { mismatched, slots } = applyCenterSuggestions(q8(), moves);
    assert.equal(mismatched, 1);
    assert.equal(slots[0].centerSuggestedFrameId, null);
  });
});

describe("Case B / C — approving", () => {
  it("Case B: approving the suggestion exports it and keeps the machine frame", () => {
    const { slots } = applyCenterSuggestions(q8(), q8Moves());
    const after = approveSuggested(slots, 0);

    assert.equal(after[0].approvedFrameId, 3010);
    assert.equal(after[0].approvalSource, "center_suggestion");
    assert.equal(exportFrameId(after[0]), 3010);
    assert.equal(after[0].frame_id, 3010);
    // The whole point: 2986 is still recoverable.
    assert.equal(machineFrameId(after[0]), 2986);
  });

  it("refuses to approve a suggestion that does not exist", () => {
    const slots = q8();
    assert.equal(approveSuggested(slots, 0), slots);
  });

  it("Case C: approving the original records the decision without moving anything", () => {
    const after = approveOriginal(q8(), 1);
    assert.equal(after[1].approvedFrameId, 3010);
    assert.equal(after[1].approvalSource, "original");
    assert.equal(exportFrameId(after[1]), 3010);
    // Approving the engine's own frame restores the engine's own metadata.
    assert.equal(after[1].n, 121);
    assert.equal(after[1].keyframe_url, "/api/aic/keyframe/L30_V017/120");
  });

  it("clears keyframe metadata that described a different frame", () => {
    const { slots } = applyCenterSuggestions(q8(), q8Moves());
    const after = approveSuggested(slots, 0);
    assert.equal(after[0].n, null);
    assert.equal(after[0].pts_time, null);
    assert.equal(after[0].keyframe_url, "");
    assert.equal(after[0].keyframe_available, false);
  });

  it("uses the metadata the caller looked up for the frame being approved", () => {
    const { slots } = applyCenterSuggestions(q8(), q8Moves());
    const after = approveSuggested(slots, 0, {
      n: 121,
      ptsTime: 120.4,
      keyframeUrl: "/api/aic/keyframe/L30_V017/121",
      keyframePath: "Keyframes/L30_V017/121.jpg",
    });
    assert.equal(after[0].n, 121);
    assert.equal(after[0].keyframe_url, "/api/aic/keyframe/L30_V017/121");
    assert.equal(after[0].keyframe_available, true);
  });
});

describe("Case D — group reassignment", () => {
  it("accepts a frame that was another row's machine frame", () => {
    const after = approveGroupFrame(q8(), 1, 2986);
    assert.equal(after[1].approvedFrameId, 2986);
    assert.equal(after[1].approvalSource, "group_reassignment");
    assert.equal(exportFrameId(after[1]), 2986);
    // And rank 2's own machine frame is still 3010, unchanged.
    assert.equal(machineFrameId(after[1]), 3010);
  });

  it("refuses a frame id that is not one", () => {
    const slots = q8();
    assert.equal(approveGroupFrame(slots, 0, -1), slots);
    assert.equal(approveGroupFrame(slots, 0, 1.5), slots);
  });

  it("refuses an index outside the list, and a slot with no machine record", () => {
    const slots = q8();
    assert.equal(approveGroupFrame(slots, 9, 2986), slots);
    const legacy: OperatorSlot[] = [
      { ...result(), originalRank: 1, removed: false },
    ];
    assert.equal(approveGroupFrame(legacy, 0, 2986), legacy);
  });
});

describe("Case E — q8 regression", () => {
  it("expresses the group permutation no per-row rule can", () => {
    const { slots } = applyCenterSuggestions(q8(), q8Moves());
    // Rank 1 keeps the centred frame; rank 2 takes back the one rank 1 left.
    let after = approveSuggested(slots, 0);
    after = approveGroupFrame(after, 1, 2986);

    assert.deepEqual(after.map(exportFrameId), [3010, 2986]);
    assert.equal(
      new Set(after.map(exportFrameId)).size,
      2,
      "still a duplicate",
    );
    // Machine frames are exactly what retrieval said, both of them.
    assert.deepEqual(after.map(machineFrameId), [2986, 3010]);
    assert.deepEqual(
      after.map((s) => s.approvalSource),
      ["center_suggestion", "group_reassignment"],
    );
    // Nothing was left blank: every slot still submits a frame.
    assert.equal(after.length, 2);
    assert.ok(after.every((s) => Number.isInteger(exportFrameId(s))));
  });
});

describe("machine immutability", () => {
  const actions: [string, (slots: OperatorSlot[]) => OperatorSlot[]][] = [
    ["approve original", (s) => approveOriginal(s, 0)],
    [
      "approve suggested",
      (s) => approveSuggested(applyCenterSuggestions(s, q8Moves()).slots, 0),
    ],
    ["group reassignment", (s) => approveGroupFrame(s, 0, 3050)],
    ["decoded pick", (s) => approveDecodedFrame(s, 0, 3017)],
    ["unapprove", (s) => unapprove(approveGroupFrame(s, 0, 3050), 0)],
    ["load suggestions", (s) => applyCenterSuggestions(s, q8Moves()).slots],
  ];

  for (const [name, act] of actions) {
    it(`survives: ${name}`, () => {
      const after = act(q8());
      assert.deepEqual(after.map(machineFrameId), [2986, 3010]);
      assert.deepEqual(after[0].machine?.frameIds, [2986]);
    });
  }

  it("unapproving puts the engine's frame and its metadata back", () => {
    const after = unapprove(approveGroupFrame(q8(), 0, 3050), 0);
    assert.equal(after[0].approvedFrameId, null);
    assert.equal(after[0].approvalSource, null);
    assert.equal(exportFrameId(after[0]), 2986);
    assert.equal(after[0].n, 120);
    assert.equal(after[0].keyframe_url, "/api/aic/keyframe/L30_V017/120");
    assert.equal(after[0].keyframe_available, true);
  });

  it("never mutates the array it was given", () => {
    const before = q8();
    const snapshot = JSON.stringify(before);
    approveGroupFrame(before, 0, 3050);
    approveOriginal(before, 1);
    applyCenterSuggestions(before, q8Moves());
    assert.equal(JSON.stringify(before), snapshot);
  });
});

describe("TRAKE tuples", () => {
  it("keeps the tuple width when the head is approved", () => {
    const slots = loadMachineSlots([
      result({ frame_id: 100, frame_ids: [100, 200, 300, 400] }),
    ]);
    const after = approveGroupFrame(slots, 0, 117);
    assert.deepEqual(after[0].frame_ids, [117, 200, 300, 400]);
    assert.equal(after[0].frame_ids.length, 4);
    assert.deepEqual(after[0].machine?.frameIds, [100, 200, 300, 400]);
  });
});

describe("counting what a person has done", () => {
  it("reports approvals by source and suggestions seen", () => {
    const { slots } = applyCenterSuggestions(q8(), q8Moves());
    let after = approveSuggested(slots, 0);
    after = approveGroupFrame(after, 1, 2986);
    const counts = approvalCounts(after);

    assert.equal(counts.approved, 2);
    assert.equal(counts.suggested, 2);
    assert.equal(counts.bySource.center_suggestion, 1);
    assert.equal(counts.bySource.group_reassignment, 1);
    assert.equal(counts.bySource.original, 0);
    assert.equal(counts.bySource.decoded_manual, 0);
  });
});

describe("reading an aic_center_in_shot report", () => {
  const report = {
    moves: [
      { query_id: "q8", rank: "1", video_id: "L30_V017", from: 2986, to: 3010 },
      { query_id: "q8", rank: "2", video_id: "L30_V017", from: 3010, to: 3010 },
      { query_id: "q9", rank: "1", video_id: "L21_V001", from: 10, to: 12 },
    ],
  };

  it("takes only this query's moves and turns the string rank into a number", () => {
    const moves = centerMovesFor(report, "q8");
    assert.equal(moves.size, 2);
    assert.deepEqual(moves.get(1), {
      rank: 1,
      videoId: "L30_V017",
      from: 2986,
      to: 3010,
    });
  });

  it("survives a file that is not a report at all", () => {
    assert.equal(centerMovesFor(null, "q8").size, 0);
    assert.equal(centerMovesFor({}, "q8").size, 0);
    assert.equal(centerMovesFor({ moves: "nope" }, "q8").size, 0);
    assert.equal(centerMovesFor({ moves: [null, 3, "x"] }, "q8").size, 0);
  });

  it("drops a move whose numbers are not numbers", () => {
    const bad = { moves: [{ query_id: "q8", rank: "x", from: 1, to: 2 }] };
    assert.equal(centerMovesFor(bad, "q8").size, 0);
  });
});

/**
 * The suggestion's own keyframe record, carried on the slot.
 *
 * Looked up when the report is loaded rather than when a button is pressed:
 * an approval that had to wait for a network round-trip would land on a list
 * the operator may have changed in the meantime, and the row would show no
 * picture for exactly as long as the request took — which is the moment the
 * picture is most wanted.
 */
describe("suggested-frame metadata", () => {
  const meta = new Map([
    [
      "L30_V017#3010",
      {
        n: 62,
        ptsTime: 120.4,
        keyframeUrl: "/api/aic/keyframe/L30_V017/62",
        keyframePath: "Keyframes/L30_V017/062.jpg",
      },
    ],
  ]);

  it("is recorded with the suggestion, keyed by video and frame", () => {
    const { slots } = applyCenterSuggestions(q8(), q8Moves(), meta);
    assert.equal(
      slots[0].centerSuggestedMeta?.keyframeUrl,
      "/api/aic/keyframe/L30_V017/62",
    );
    assert.equal(slots[0].centerSuggestedMeta?.n, 62);
    // Both rows are sent to the same picture, so both get the same record —
    // which is the whole reason they are about to be a collision group.
    assert.equal(slots[1].centerSuggestedMeta?.n, 62);
    // A frame the lookup did not cover records nothing rather than guessing.
    const other = applyCenterSuggestions(
      q8(),
      new Map<number, CenterMove>([
        [1, { rank: 1, videoId: "L30_V017", from: 2986, to: 3010 }],
      ]),
      new Map([["L21_V001#3010", { n: 7 }]]),
    );
    assert.equal(other.slots[0].centerSuggestedFrameId, 3010);
    assert.equal(other.slots[0].centerSuggestedMeta, null);
    // And it still moves nothing.
    assert.deepEqual(slots.map(exportFrameId), [2986, 3010]);
  });

  it("is what the row shows once the suggestion is approved", () => {
    const { slots } = applyCenterSuggestions(q8(), q8Moves(), meta);
    const after = approveSuggested(slots, 0);
    assert.equal(after[0].n, 62);
    assert.equal(after[0].pts_time, 120.4);
    assert.equal(after[0].keyframe_url, "/api/aic/keyframe/L30_V017/62");
    assert.equal(after[0].keyframe_available, true);
    assert.equal(
      after[0].machine?.n,
      120,
      "the engine's own record is untouched",
    );
  });

  it("is overridden by metadata the caller passes explicitly", () => {
    const { slots } = applyCenterSuggestions(q8(), q8Moves(), meta);
    const after = approveSuggested(slots, 0, { n: 99, keyframeUrl: "/other" });
    assert.equal(after[0].n, 99);
    assert.equal(after[0].keyframe_url, "/other");
  });

  it("leaves the row honest about having no picture when the lookup failed", () => {
    const { slots } = applyCenterSuggestions(q8(), q8Moves());
    const after = approveSuggested(slots, 0);
    assert.equal(after[0].keyframe_url, "");
    assert.equal(after[0].keyframe_available, false);
    assert.equal(after[0].n, null);
  });
});
