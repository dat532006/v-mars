import assert from "node:assert/strict";
import { it } from "node:test";
import { approveMappedFrame, exportVideoId, unapprove } from "../reviewFrame.ts";
import { qaReviewFrame } from "../qaReviewFrame.ts";
import { freezeBlockedReason } from "../packageEligibility.ts";
import type { OperatorSlot } from "../types.ts";
import type { QueryView, WorkspaceView } from "../workspaceTypes.ts";

it("cross-video import with the same frame number cannot reuse carrier image/title", () => {
  const original = { originalRank: 100, video_id: "L21_V001", frame_id: 25, frame_ids: [25], title: "Video A", machine: {
    videoId: "L21_V001", frameId: 25, frameIds: [25], n: 1, ptsTime: 1,
    keyframePath: "Keyframes/L21_V001/001.jpg", keyframeUrl: "/a.jpg", keyframeAvailable: true,
    title: "Video A",
  }} as OperatorSlot;
  const imported = approveMappedFrame([original], 0, "L21_V002", 25, {
    n: 9, ptsTime: 2, keyframePath: "Keyframes/L21_V002/009.jpg", keyframeUrl: "/b.jpg",
  }, "manual_injection")[0];
  assert.equal(imported.video_id, exportVideoId(imported));
  assert.equal(imported.approvedVideoId, "L21_V002");
  assert.equal(imported.title, ""); // backend resolves B's title before persistence
  assert.equal(imported.keyframe_url, "/b.jpg");
  assert.equal(imported.n, 9);
  assert.deepEqual(imported.machine, original.machine);
  const restored = unapprove([imported], 0)[0];
  assert.equal(restored.video_id, "L21_V001");
  assert.equal(restored.title, "Video A");
});

it("QA picture follows submission order and never silently falls back to machine pool", () => {
  const slots = [{ originalRank: 1, video_id: "L21_V001" }, { originalRank: 97, video_id: "L21_V002" }] as OperatorSlot[];
  const query = { slots, submission_preview: { final_order: [{ machine_rank: 97 }] } } as QueryView;
  assert.equal(qaReviewFrame(query), slots[1]);
  query.submission_preview.final_order = [];
  assert.equal(qaReviewFrame(query), undefined);
});

it("Final UI honors bound manifest errors even when the legacy count matches", () => {
  const view = { queries: [{ query_id: "q1", locked: true, in_pack: true, blockers: [], human_review_confirmed: true }],
    config_snapshot: { expected_queries: 1 }, manifest_status: { coverage_ok: false, errors: ["wrong hash"], expected_query_count: 1 },
  } as unknown as WorkspaceView;
  assert.match(freezeBlockedReason(view, true, false), /wrong hash/);
  assert.equal(freezeBlockedReason(view, true, true), "");
});
