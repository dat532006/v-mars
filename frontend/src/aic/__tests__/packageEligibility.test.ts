import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { freezeBlockedReason, packageBlockedReason, testZipWarning } from "../packageEligibility.ts";
import type { QueryView, WorkspaceView } from "../workspaceTypes.ts";

function view(): WorkspaceView {
  return {
    queries: [{ query_id: "q1", in_pack: true, locked: true, human_review_confirmed: false, blockers: [] } as unknown as QueryView],
    config_snapshot: { expected_queries: 30 }, revision: 4,
    freeze: { revision: 4, incomplete: true, rehearsal: true, unreviewed: ["q1"] },
  } as WorkspaceView;
}

describe("explicit rehearsal and final eligibility", () => {
  it("waives review and coverage for rehearsal, never for final", () => {
    assert.equal(freezeBlockedReason(view(), true, true), "");
    assert.match(freezeBlockedReason(view(), true, false), /REVIEWED/);
    const reviewed = view(); reviewed.queries[0].human_review_confirmed = true;
    assert.match(freezeBlockedReason(reviewed, true, false), /Coverage/);
  });
  it("never waives missing lock, policy or per-query blockers", () => {
    const blocked = view(); blocked.queries[0].blockers = [{ code: "qa", message: "missing answer" }];
    assert.match(freezeBlockedReason(blocked, true, true), /blocker/);
    assert.match(freezeBlockedReason(view(), null, true), /policy/);
    const unlocked = view(); unlocked.queries[0].locked = false;
    assert.match(freezeBlockedReason(unlocked, true, true), /blocker/);
  });
  it("allows test ZIP from unreviewed freeze but refuses final and stale state", () => {
    assert.equal(packageBlockedReason(view(), "test"), "");
    assert.match(packageBlockedReason(view(), "final"), /Final freeze/);
    const stale = view(); stale.revision += 1;
    assert.match(packageBlockedReason(stale, "test"), /đã đổi/);
  });
  it("warns about exact unreviewed count and non-uploadable test artifact", () => {
    assert.match(testZipWarning(12, 30), /12\/30/);
    assert.match(testZipWarning(12, 30), /TEST_DO_NOT_UPLOAD/);
  });
});
