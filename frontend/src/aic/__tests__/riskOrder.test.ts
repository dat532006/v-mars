import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  compareRisk,
  queryRisk,
  ROUND1_TRUNCATION_RISK,
} from "../riskOrder.ts";
import type { QueryView } from "../workspaceTypes";
import { isTextBearingQuery } from "../ocrGate.ts";

function query(
  queryId: string,
  text: string,
  type: QueryView["query_type"] = "kis",
): QueryView {
  return {
    query_id: queryId,
    query_type: type,
    btc_source_text: text,
    btc_source_sha256: "x",
    search_text_vi: text,
    search_text_en: "",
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
    selected_for_submission: [],
    submission_policy_override: null,
    submission_selection_explicit: true,
    submission_policy_source: "global",
    submission_preview: {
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

describe("risk-first review order", () => {
  it("pins the measured 17 Round-1 truncation ids", () => {
    assert.equal(ROUND1_TRUNCATION_RISK.size, 17);
    assert(ROUND1_TRUNCATION_RISK.has("query-p1-23-kis"));
    assert(!ROUND1_TRUNCATION_RISK.has("query-p1-2-kis"));
  });

  it("puts TRAKE and text-bearing truncation cases ahead of an ordinary query", () => {
    const rows = [
      query("query-p1-2-kis", "cảnh bình thường"),
      query("query-p1-12-kis", "giá được hiển thị"),
      query("query-p1-16-trake", "ba sự kiện", "trake"),
    ].sort(compareRisk);
    assert.deepEqual(
      rows.map((row) => row.query_id),
      ["query-p1-16-trake", "query-p1-12-kis", "query-p1-2-kis"],
    );
    assert.deepEqual(queryRisk(rows[0]).reasons.slice(0, 2), [
      "truncation",
      "TRAKE",
    ]);
  });

  it("uses the exact text-bearing boundary contract", () => {
    assert(isTextBearingQuery("giá được hiển thị trên bảng"));
    assert(!isTextBearingQuery("dùng máy quay ghi hình"));
    assert(!isTextBearingQuery("tình huống nghiêm trọng"));
    assert(!isTextBearingQuery("hình ảnh giáo viên"));
  });
});
