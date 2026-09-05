import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  batchCounts,
  initialBatchItems,
  queueBatchItems,
  runSequentialBatch,
  type BatchQueryItem,
} from "../batchSearch.ts";
import type { QueryView, WorkspaceView } from "../workspaceTypes.ts";

it("executes at concurrency one and continues after a request fails", async () => {
  const completed: string[] = [];
  const failures: string[] = [];
  let inFlight = 0;
  let maximum = 0;
  await runSequentialBatch(
    ["q1", "q2", "q3"],
    async (id) => {
      inFlight += 1;
      maximum = Math.max(maximum, inFlight);
      try {
        await new Promise<void>((resolve) => setTimeout(resolve, 1));
        if (id === "q2") throw new Error("simulated request failure");
        completed.push(id);
      } finally {
        inFlight -= 1;
      }
    },
    (id, error) => {
      assert.match(String(error), /simulated request failure/);
      failures.push(id);
    },
  );
  assert.equal(maximum, 1);
  assert.deepEqual(completed, ["q1", "q3"]);
  assert.deepEqual(failures, ["q2"]);
});

function query(patch: Partial<QueryView> = {}): QueryView {
  return {
    query_id: "q1",
    query_type: "kis",
    btc_source_text: "mô tả",
    btc_source_sha256: "a".repeat(64),
    search_text_vi: "mô tả",
    search_text_en: "description",
    events: [],
    n_events: null,
    source_filename: "",
    created_at: "",
    updated_at: "",
    state: "not_searched",
    badges: [],
    blockers: [],
    search_state: "not_searched",
    search_error: "",
    search_meta: {},
    locked: false,
    lock: null,
    slots: [],
    human_touched: false,
    human_review_confirmed: false,
    review_confirmed_at: "",
    review_confirmed_by: "",
    answer: "",
    answer_confirmation: null,
    qa_status: "n/a",
    qa_message: "",
    trake_problems: [],
    duplicate_slots: 0,
    in_pack: false,
    ...patch,
    selected_for_submission: patch.selected_for_submission ?? [],
    submission_policy_override: patch.submission_policy_override ?? null,
    submission_selection_explicit:
      patch.submission_selection_explicit ?? true,
    submission_policy_source: patch.submission_policy_source ?? "global",
    submission_preview: patch.submission_preview ?? {
      mode: "TOP_N",
      depth: 100,
      fill_with_machine_fallback: true,
      selected_count: 0,
      human_selected_rows: 0,
      machine_fallback_rows: 0,
      final_rows: 0,
      mapped_rows: 0,
      intermediate_rows: 0,
      final_order: [],
      errors: [],
      warnings: [],
      ready: false,
    },
  };
}

function workspace(queries: QueryView[]): WorkspaceView {
  return {
    schema_version: 1,
    workspace_id: "ws-test",
    name: "test",
    created_at: "",
    updated_at: "",
    revision: 1,
    operator: "",
    config_snapshot: {},
    queries,
    counts: {} as WorkspaceView["counts"],
    freeze: null,
    submission: null,
    submission_frame_policy: "SAFE_MAPPED_ONLY",
    submission_policy: {
      mode: "TOP_N",
      depth: 100,
      fill_with_machine_fallback: true,
    },
    submission_attempts: [],
    round_policy: {},
    policy_readable: true,
  };
}

describe("bounded Search all planning", () => {
  it("never retries a previous failure after a fresh LOCK or human edit", () => {
    const view = workspace([query({ locked: true, human_touched: true })]);
    const previous: BatchQueryItem[] = [
      {
        queryId: "q1",
        state: "FAILED",
        action: "search",
        stage: "search",
        errorCategory: "X",
        message: "old error",
      },
    ];
    assert.equal(
      queueBatchItems(view, "retry_failed", previous)[0].state,
      "SKIPPED",
    );
  });
  it("queues only untouched not-searched queries and skips protected work", () => {
    const view = workspace([
      query(),
      query({ query_id: "q2", locked: true, state: "needs_review" }),
      query({ query_id: "q3", human_touched: true }),
      query({ query_id: "q4", human_review_confirmed: true }),
      query({ query_id: "q5", in_pack: true }),
    ]);
    const items = queueBatchItems(view, "all");
    assert.equal(items[0].state, "QUEUED");
    assert.deepEqual(
      items.slice(1).map((item) => item.state),
      ["SKIPPED", "SKIPPED", "SKIPPED", "SKIPPED"],
    );
  });

  it("retry failed selects only search and lock failures", () => {
    const view = workspace([
      query(),
      query({ query_id: "q2" }),
      query({ query_id: "q3" }),
    ]);
    const previous: BatchQueryItem[] = [
      {
        queryId: "q1",
        state: "FAILED",
        action: "search",
        stage: "search",
        errorCategory: "X",
        message: "x",
      },
      {
        queryId: "q2",
        state: "NEEDS_REVIEW",
        action: "search",
        stage: "",
        errorCategory: "",
        message: "",
      },
      {
        queryId: "q3",
        state: "SEARCHED_LOCK_FAILED",
        action: "retry_lock",
        stage: "lock",
        errorCategory: "Y",
        message: "y",
      },
    ];
    const items = queueBatchItems(view, "retry_failed", previous);
    assert.deepEqual(
      items.map((item) => [item.queryId, item.state, item.action]),
      [
        ["q1", "QUEUED", "search"],
        ["q2", "SKIPPED", "skip"],
        ["q3", "QUEUED", "retry_lock"],
      ],
    );
  });

  it("reports every progress bucket explicitly", () => {
    const items = initialBatchItems(workspace([query()]));
    items[0] = { ...items[0], state: "SEARCHING" };
    assert.deepEqual(batchCounts(items), {
      total: 1,
      pending: 0,
      running: 1,
      success: 0,
      failed: 0,
      skipped: 0,
      complete: 0,
    });
  });
});
