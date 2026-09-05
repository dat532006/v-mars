import assert from "node:assert/strict";
import test from "node:test";

import {
  coverageState,
  effectiveSubmissionPolicy,
  modeLabel,
  policyWith,
  previewStatus,
  selectedPosition,
  TOP_N_PRESETS,
  validDepth,
} from "../submissionSelection.ts";
import type {
  QueryView,
  SubmissionPolicy,
  SubmissionPreview,
} from "../workspaceTypes.ts";

const globalPolicy: SubmissionPolicy = {
  mode: "TOP_N",
  depth: 20,
  fill_with_machine_fallback: true,
};

function query(patch: Partial<QueryView> = {}): QueryView {
  return {
    selected_for_submission: [17, 4, 1],
    submission_policy_override: null,
    submission_selection_explicit: true,
    ...patch,
  } as QueryView;
}

test("required Top-N presets and custom depths use the same 1..100 contract", () => {
  assert.deepEqual(TOP_N_PRESETS, [1, 5, 10, 20, 50, 100]);
  for (const depth of [...TOP_N_PRESETS, 17, 73]) assert.equal(validDepth(depth), true);
  for (const depth of [0, 101, 1.5, Number.NaN]) assert.equal(validDepth(depth), false);
});

test("per-query override is visibly distinct from the global default", () => {
  assert.equal(effectiveSubmissionPolicy(query(), globalPolicy), globalPolicy);
  const override: SubmissionPolicy = {
    mode: "SELECTED_ONLY",
    depth: 3,
    fill_with_machine_fallback: false,
  };
  assert.equal(
    effectiveSubmissionPolicy(query({ submission_policy_override: override }), globalPolicy),
    override,
  );
});

test("explicit membership order is independent of reviewed or touched state", () => {
  const item = query({ human_review_confirmed: false, human_touched: false });
  assert.equal(selectedPosition(item, 17), 1);
  assert.equal(selectedPosition(item, 4), 2);
  assert.equal(selectedPosition(item, 2), 0);
});

test("policy edits preserve unrelated fields", () => {
  assert.deepEqual(policyWith(globalPolicy, { depth: 50 }), {
    mode: "TOP_N",
    depth: 50,
    fill_with_machine_fallback: true,
  });
  assert.equal(modeLabel("HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL"), "Human first + fallback");
});

test("coverage indicator never predicts score", () => {
  assert.equal(coverageState(7, 1), "covered");
  assert.equal(coverageState(7, 5), "covered");
  assert.equal(coverageState(7, 20), "partial");
  assert.equal(coverageState(0, 100), "none");
});

test("preview status respects final row validation", () => {
  const preview = {
    ready: true,
    final_rows: 3,
  } as SubmissionPreview;
  assert.equal(previewStatus(preview), "READY");
  assert.equal(previewStatus({ ...preview, ready: false }), "BLOCKED");
  assert.equal(previewStatus({ ...preview, final_rows: 0 }), "BLOCKED");
});
