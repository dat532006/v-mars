/**
 * The gate strip: order, and the difference between "passes" and "cannot fail".
 *
 * The counting rule is the one worth a test of its own. A KIS can never satisfy
 * a Q&A gate; if that light counted, the query would sit at "6 / 7" for ever
 * and the operator would go looking for work that does not exist.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  actionBlockedReason,
  blockingSentence,
  gateLights,
  gateScore,
} from "../queryGates.ts";
import type { GateContext } from "../queryGates.ts";
import type { Blocker, QueryView } from "../workspaceTypes.ts";
import type { OperatorSlot } from "../types.ts";

function slot(rank: number, extra: Partial<OperatorSlot> = {}): OperatorSlot {
  return {
    rank,
    originalRank: rank,
    video_id: "L30_V017",
    frame_id: 3000 + rank,
    frame_ids: [3000 + rank],
    score: 1 / rank,
    arms: ["arm1"],
    arm_ranks: { arm1: rank - 1 },
    n: rank,
    pts_time: rank,
    shot_id: rank,
    title: "",
    youtube_url: "",
    thumbnail_url: "",
    keyframe_path: "",
    keyframe_url: "",
    keyframe_available: false,
    removed: false,
    ...extra,
  };
}

function query(over: Partial<QueryView> = {}): QueryView {
  return {
    query_id: "query-p1-2-kis",
    query_type: "kis",
    btc_source_text: "đàn hổ",
    btc_source_sha256: "abc",
    search_text_vi: "đàn hổ",
    search_text_en: "",
    events: [],
    n_events: null,
    source_filename: "",
    created_at: "",
    updated_at: "",
    state: "needs_review",
    badges: ["LOCKED"],
    blockers: [],
    search_state: "machine_result",
    search_error: "",
    search_meta: {},
    locked: true,
    lock: {
      locked_at: "",
      snapshot_id: "snap-1",
      degraded: false,
      debug_lock: false,
      non_standard: false,
      profile: {},
      operator: "",
      slots: 2,
    },
    slots: [slot(1), slot(2)],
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
      machine_fallback_rows: 2,
      final_rows: 2,
      mapped_rows: 2,
      intermediate_rows: 0,
      final_order: [],
      errors: [],
      warnings: [],
      ready: true,
    },
    ...over,
  };
}

const OK: GateContext = { manifestAuthority: true, mappedOnly: true, exportableCount: 2 };

describe("gate strip", () => {
  it("shows nothing at all before a lock", () => {
    assert.deepEqual(gateLights(query({ locked: false }), OK), []);
  });

  it("orders the lights the way exportBlockedReason reports failures", () => {
    const ids = gateLights(query(), OK).map((light) => light.id);
    assert.deepEqual(ids, [
      "slots",
      "identity",
      "profile",
      "collision",
      "qa",
      "trake",
      "mapped",
      "manifest",
      "reviewed",
    ]);
  });

  it("leaves a gate that cannot apply out of the n/m count", () => {
    // A clean KIS: Q&A and TRAKE do not apply, so seven lights are countable
    // and six of them pass — only "reviewed" is outstanding.
    const lights = gateLights(query(), OK);
    const na = lights.filter((light) => light.state === "na").map((l) => l.id);
    assert.deepEqual(na, ["qa", "trake"]);

    const score = gateScore(lights);
    assert.equal(score.applicable, 7);
    assert.equal(score.passed, 6);
  });

  it("counts every applicable light once the query is confirmed", () => {
    const lights = gateLights(query({ human_review_confirmed: true }), OK);
    const score = gateScore(lights);
    assert.equal(score.passed, score.applicable);
    assert.equal(actionBlockedReason(lights), "");
  });

  it("blocks on a collision and reports the wasted-slot count", () => {
    const blockers: Blocker[] = [
      { code: "collision", message: "4 slot(s) answer with a frame another rank already uses" },
    ];
    const lights = gateLights(query({ blockers, duplicate_slots: 4 }), OK);
    const collision = lights.find((light) => light.id === "collision")!;

    assert.equal(collision.state, "blocked");
    assert.match(collision.label, /4 wasted slot/);
    assert.match(blockingSentence(lights), /another rank already uses/);
  });

  it("marks the collision gate not-applicable for TRAKE by type, not by width", () => {
    // n_events = 1 means single-frame rows, which a `frame_ids.length > 1` rule
    // would send into the KIS domain.
    const lights = gateLights(
      query({ query_type: "trake", n_events: 1, events: ["E1"] }),
      OK,
    );
    const collision = lights.find((light) => light.id === "collision")!;

    assert.equal(collision.state, "na");
    assert.match(collision.detail, /n_events is 1/);
  });

  it("shows the Q&A light for a Q&A query and blocks when stale", () => {
    const lights = gateLights(
      query({
        query_type: "qa",
        qa_status: "stale",
        blockers: [{ code: "qa_stale", message: "Q&A_STALE — rank 1 is now video L30_V017" }],
      }),
      OK,
    );
    const qa = lights.find((light) => light.id === "qa")!;

    assert.equal(qa.state, "blocked");
    assert.equal(qa.label, "Q&A_STALE");
  });

  it("blocks everything when the round policy could not be read", () => {
    const lights = gateLights(query(), { ...OK, mappedOnly: null });
    const mapped = lights.find((light) => light.id === "mapped")!;

    assert.equal(mapped.state, "blocked");
    assert.match(mapped.detail, /nothing here can be called official/);
  });

  it("does not draw an unknown manifest authority as a passing light", () => {
    const lights = gateLights(query(), { ...OK, manifestAuthority: false });
    const manifest = lights.find((light) => light.id === "manifest")!;

    assert.equal(manifest.state, "blocked");
    assert.equal(manifest.label, "MANIFEST AUTHORITY UNKNOWN");
    assert.match(manifest.detail, /diagnostic only/);
  });

  it("counts a mapped-only round that is off as not applicable", () => {
    const lights = gateLights(query(), { ...OK, mappedOnly: false });
    const mapped = lights.find((light) => light.id === "mapped")!;
    assert.equal(mapped.state, "na");
  });

  it("blocks a NON-STANDARD ranking from the official path", () => {
    const lights = gateLights(
      query({
        blockers: [{ code: "non_standard", message: "degraded or non-baseline retrieval" }],
      }),
      OK,
    );
    assert.equal(lights.find((light) => light.id === "profile")!.state, "blocked");
  });

  it("says how many gates are red in the disabled button's title", () => {
    const lights = gateLights(
      query({ blockers: [{ code: "collision", message: "duplicates" }] }),
      OK,
    );
    const reason = actionBlockedReason(lights);
    assert.match(reason, /2 of 7 gate\(s\) still red/);
    assert.match(reason, /duplicate frames/);
    assert.match(reason, /not reviewed yet/);
  });

  it("blocks when every slot has been excluded", () => {
    const lights = gateLights(
      query({ blockers: [{ code: "no_slots", message: "nothing to submit" }] }),
      { ...OK, exportableCount: 0 },
    );
    const slots = lights.find((light) => light.id === "slots")!;
    assert.equal(slots.state, "blocked");
    assert.equal(lights[0].id, "slots", "the list's own problem is reported first");
  });
});
