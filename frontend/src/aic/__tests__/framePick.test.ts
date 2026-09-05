/**
 * A4 export parity: a frame the operator picked out of the video must arrive in
 * the `/export` payload unchanged.
 *
 * The failure this guards against is silent by construction. A slot carries an
 * engine keyframe id *and* the metadata describing it (`n`, `pts_time`,
 * `keyframe_url`); replacing the id without replacing the rest leaves a row
 * that looks reviewed and submits a frame nobody looked at. And for TRAKE the
 * tuple's width is fixed by the manifest — a pick that grew or shrank it would
 * score zero for the whole query, so width is asserted on every path here.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { pickFrame, pickedFrameCount, slotsToAnswers } from "../framePick.ts";
import { loadMachineSlots } from "../reviewFrame.ts";
import type { OperatorSlot } from "../types.ts";

function slot(overrides: Partial<OperatorSlot> = {}): OperatorSlot {
  return {
    rank: 1,
    video_id: "L21_V001",
    frame_id: 3000,
    frame_ids: [3000],
    score: 0.5,
    arms: ["arm1"],
    arm_ranks: { arm1: 0 },
    n: 42,
    pts_time: 100.0,
    shot_id: 7,
    title: "a video",
    youtube_url: "https://youtu.be/x?t=100s",
    thumbnail_url: "",
    keyframe_path: "Keyframes/L21_V001/042.jpg",
    keyframe_url: "/api/aic/keyframe/L21_V001/42",
    keyframe_available: true,
    originalRank: 1,
    removed: false,
    ...overrides,
  };
}

describe("pickFrame", () => {
  it("puts the decoded frame id in the slot that gets exported", () => {
    const before = [slot(), slot({ rank: 2, frame_id: 9000, frame_ids: [9000] })];
    const after = pickFrame(before, 0, 3017);

    assert.equal(after[0].frame_id, 3017);
    assert.deepEqual(after[0].frame_ids, [3017]);
    assert.equal(after[0].pickedFrame, true);
    // Untouched slots keep their identity, including the array reference rule
    // that React re-render correctness leans on.
    assert.equal(after[1].frame_id, 9000);
    assert.notEqual(after, before);
  });

  it("drops the keyframe metadata that described the old frame", () => {
    const after = pickFrame([slot()], 0, 3017);
    assert.equal(after[0].n, null);
    assert.equal(after[0].pts_time, null);
    assert.equal(after[0].keyframe_url, "");
    assert.equal(after[0].keyframe_available, false);
  });

  it("keeps the exact video-backed metadata until the server replaces it", () => {
    const after = pickFrame([slot()], 0, 3017, 0, {
      decoder_ordinal: 3017,
      serialized_frame_id: 3017,
      decoded_pts_time: 120.68,
      source_video: "L21_V001",
      pixel_sha256: "abc",
      serialization_rule: "DECODER_ORDINAL_N",
      numbering_evidence_class: "VIDEO_BACKED_N_OR_N_PLUS_1",
    });
    assert.equal(after[0].videoBackedProvenance?.decoder_ordinal, 3017);
    assert.equal(after[0].videoBackedProvenance?.serialized_frame_id, 3017);
    assert.equal(after[0].videoBackedProvenance?.pixel_sha256, "abc");
  });

  it("replaces only the named TRAKE moment and keeps the tuple width", () => {
    const trake = slot({ frame_id: 100, frame_ids: [100, 200, 300, 400] });
    const after = pickFrame([trake], 0, 217, 1);

    assert.deepEqual(after[0].frame_ids, [100, 217, 300, 400]);
    assert.equal(after[0].frame_ids.length, 4);
    // The head of the tuple is what the row shows and what fusion keyed on.
    assert.equal(after[0].frame_id, 100);
  });

  it("claims provenance only for the moment that was picked (F-PROV-002)", () => {
    // The bug: one boolean covered the whole row, so picking moment 2 told the
    // server all four frames had been decoded and looked at. Three of them had
    // not, and the export path wrote all four into the provenance log.
    const trake = slot({ frame_id: 100, frame_ids: [100, 200, 300, 400] });
    const after = pickFrame([trake], 0, 217, 1);

    assert.deepEqual(after[0].pickedFrameIds, [217]);
  });

  it("accumulates one claim per picked moment, and drops replaced ones", () => {
    let slots = [slot({ frame_id: 100, frame_ids: [100, 200, 300] })];
    slots = pickFrame(slots, 0, 105, 0);
    slots = pickFrame(slots, 0, 311, 2);
    assert.deepEqual(slots[0].pickedFrameIds, [105, 311]);

    // Re-picking moment 0 replaces its claim rather than leaving a stale frame
    // id claiming provenance it no longer has a row to sit in.
    slots = pickFrame(slots, 0, 106, 0);
    assert.deepEqual(slots[0].pickedFrameIds, [311, 106]);
    assert.deepEqual(slots[0].frame_ids, [106, 200, 311]);
  });

  it("moves frame_id when the first TRAKE moment is the one replaced", () => {
    const trake = slot({ frame_id: 100, frame_ids: [100, 200] });
    const after = pickFrame([trake], 0, 111, 0);
    assert.deepEqual(after[0].frame_ids, [111, 200]);
    assert.equal(after[0].frame_id, 111);
  });

  it("refuses an event index outside the tuple rather than growing it", () => {
    const trake = slot({ frame_ids: [100, 200] });
    const before = [trake];
    assert.equal(pickFrame(before, 0, 999, 2), before);
    assert.equal(pickFrame(before, 0, 999, -1), before);
  });

  it("refuses a slot index that does not exist", () => {
    const before = [slot()];
    assert.equal(pickFrame(before, 5, 100), before);
    assert.equal(pickFrame(before, -1, 100), before);
  });

  it("refuses a frame id that is not a non-negative integer", () => {
    const before = [slot()];
    assert.equal(pickFrame(before, 0, -1), before);
    assert.equal(pickFrame(before, 0, 12.5), before);
    assert.equal(pickFrame(before, 0, Number.NaN), before);
  });
});

describe("export parity", () => {
  it("carries the picked frame into the /export rows for KIS", () => {
    const answers = slotsToAnswers(pickFrame([slot()], 0, 3017), "kis", "");
    assert.deepEqual(answers, [
      {
        video_id: "L21_V001",
        frame_id: 3017,
        frame_ids: [3017],
        answer_text: "",
        picked_frame: true,
        picked_frame_ids: [3017],
      },
    ]);
  });

  it("sends per-frame provenance claims for a TRAKE tuple, not one boolean", () => {
    let slots = [slot({ frame_id: 100, frame_ids: [100, 200, 300, 400] })];
    slots = pickFrame(slots, 0, 217, 1);
    const answers = slotsToAnswers(slots, "trake", "");

    assert.deepEqual(answers[0].frame_ids, [100, 217, 300, 400]);
    // The server refuses picked_frame=true on a multi-frame row that does not
    // name its frames, so this list is what makes a TRAKE pick exportable.
    assert.deepEqual(answers[0].picked_frame_ids, [217]);
  });

  it("carries the picked frame and the answer text for Q&A", () => {
    const answers = slotsToAnswers(pickFrame([slot()], 0, 3017), "qa", "5");
    assert.equal(answers[0].frame_id, 3017);
    assert.equal(answers[0].answer_text, "5");
  });

  it("carries the whole picked TRAKE tuple in order", () => {
    let slots = [slot({ frame_id: 100, frame_ids: [100, 200, 300] })];
    slots = pickFrame(slots, 0, 105, 0);
    slots = pickFrame(slots, 0, 311, 2);
    const answers = slotsToAnswers(slots, "trake", "ignored");

    assert.deepEqual(answers[0].frame_ids, [105, 200, 311]);
    // Only Q&A rows carry an answer; a stray one on TRAKE changes the CSV shape.
    assert.equal(answers[0].answer_text, "");
  });

  it("exports the engine's frame untouched when nothing was picked", () => {
    const answers = slotsToAnswers([slot()], "kis", "");
    assert.equal(answers[0].frame_id, 3000);
    assert.equal(answers[0].picked_frame, false);
    assert.deepEqual(answers[0].picked_frame_ids, []);
  });
});

describe("pickedFrameCount", () => {
  it("counts only the slots holding a decoded frame", () => {
    const slots = pickFrame([slot(), slot({ rank: 2 }), slot({ rank: 3 })], 1, 7000);
    assert.equal(pickedFrameCount(slots), 1);
    assert.equal(pickedFrameCount([slot()]), 0);
  });
});

/**
 * U15 / U7 — the same gesture on a *pinned* slot.
 *
 * On the legacy path a pick overwrites `frame_id` and the engine's answer is
 * gone: nothing on the screen or in the export can say what retrieval had
 * chosen. A pinned slot keeps it, and records the pick as an approval with a
 * source, so the row can answer "who moved this frame, from what, and why"
 * without reopening the browser.
 */
describe("picking a decoded frame on a pinned slot", () => {
  function pinned(overrides: Partial<OperatorSlot> = {}): OperatorSlot[] {
    return loadMachineSlots([{ ...slot(), ...overrides }]);
  }

  it("keeps the machine frame and records an approval instead of overwriting", () => {
    const after = pickFrame(pinned(), 0, 3017);

    assert.equal(after[0].machine?.frameId, 3000, "the engine's frame must survive");
    assert.equal(after[0].approvedFrameId, 3017);
    assert.equal(after[0].approvalSource, "decoded_manual");
    assert.equal(after[0].frame_id, 3017);
    assert.deepEqual(after[0].frame_ids, [3017]);
    assert.equal(after[0].pickedFrame, true);
    assert.deepEqual(after[0].pickedFrameIds, [3017]);
  });

  it("still drops the keyframe metadata that described the engine's frame", () => {
    const after = pickFrame(pinned(), 0, 3017);
    assert.equal(after[0].n, null);
    assert.equal(after[0].pts_time, null);
    assert.equal(after[0].keyframe_url, "");
    assert.equal(after[0].keyframe_available, false);
    // ...but it is still on the machine record, for the panel to show.
    assert.equal(after[0].machine?.n, 42);
    assert.equal(after[0].machine?.keyframeUrl, "/api/aic/keyframe/L21_V001/42");
  });

  it("exports the approved frame, never the machine frame", () => {
    const after = pickFrame(pinned(), 0, 3017);
    const answers = slotsToAnswers(after, "kis", "");
    assert.equal(answers[0].frame_id, 3017);
    assert.equal(answers[0].picked_frame, true);
    // The engine's frame appears nowhere in the payload.
    assert.equal(JSON.stringify(answers).includes("3000"), false);
  });

  it("exports the machine frame while nothing is approved", () => {
    const answers = slotsToAnswers(pinned(), "kis", "");
    assert.equal(answers[0].frame_id, 3000);
    assert.equal(answers[0].picked_frame, false);
  });

  it("leaves a later TRAKE moment on the legacy path, machine record intact", () => {
    const after = pickFrame(pinned({ frame_id: 100, frame_ids: [100, 200, 300] }), 0, 217, 1);
    assert.deepEqual(after[0].frame_ids, [100, 217, 300]);
    assert.equal(after[0].machine?.frameId, 100);
    assert.deepEqual(after[0].machine?.frameIds, [100, 200, 300]);
    // The head is unchanged, so nothing was approved.
    assert.equal(after[0].approvedFrameId ?? null, null);
  });
});
