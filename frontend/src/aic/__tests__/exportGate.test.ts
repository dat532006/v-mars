/**
 * R3-03 regression: what may leave the screen as a submission.
 *
 * Two leaks these pin down, both of which produced a well-formed submission
 * for the wrong query:
 *
 * - the Q&A answer was one string for the whole session, so q101's answer was
 *   still in the box — and still exported — under q102;
 * - the English box held the NMT's output for the *previous* Vietnamese text,
 *   so editing only the Vietnamese searched two of three arms with the old
 *   query's meaning, and the server cached that pair as ground truth.
 *
 * Plus the coverage gate: ticking "require complete coverage" with an empty
 * manifest box used to be accepted and silently measured nothing (R3-01).
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  englishToSend,
  exportBlockedReason,
  isStaleAutoEnglish,
  manifestBlockedReason,
  type ExportGateInput,
} from "../exportGate.ts";
import type { RankingOwner } from "../rankingStorage.ts";

const q101: RankingOwner = {
  queryId: "q101",
  queryType: "kis",
  snapshotId: "aabbccddeeff-0011223344556677889a",
};

function gate(over: Partial<ExportGateInput> = {}): ExportGateInput {
  return {
    exportableCount: 12,
    owner: q101,
    stale: false,
    searchDrift: false,
    formQueryId: "q101",
    formQueryType: "kis",
    ownerAnswer: "",
    requireComplete: true,
    manifestPath: "data/eval/query_manifest_btc.jsonl",
    ...over,
  };
}

describe("the export gate", () => {
  it("allows a reviewed list that still belongs to the query on screen", () => {
    assert.equal(exportBlockedReason(gate()), "");
  });

  it("refuses a list with nothing in it", () => {
    assert.match(exportBlockedReason(gate({ exportableCount: 0 })), /nothing to export/);
  });

  it("refuses a list that cannot prove which search produced it", () => {
    assert.match(exportBlockedReason(gate({ owner: null })), /no search identity/);
  });

  it("names both queries when the list belongs to another one", () => {
    const reason = exportBlockedReason(
      gate({ stale: true, formQueryId: "q105", formQueryType: "qa" }),
    );
    assert.match(reason, /q101 \(kis\)/);
    assert.match(reason, /q105 \(qa\)/);
  });

  it("refuses after the query text changed under the list", () => {
    assert.match(exportBlockedReason(gate({ searchDrift: true })), /run Search again/);
  });

  // -- the Q&A answer belongs to a query, not to the session ---------------- //

  it("refuses a Q&A export whose own answer is blank", () => {
    const owner: RankingOwner = { ...q101, queryId: "q140", queryType: "qa" };
    for (const blank of ["", "   "]) {
      const reason = exportBlockedReason(
        gate({ owner, formQueryId: "q140", formQueryType: "qa", ownerAnswer: blank }),
      );
      assert.match(reason, /empty answer scores 0/);
    }
  });

  it("judges the answer of the query being exported, not the one in the box", () => {
    // q140 is the list on screen and has no answer of its own; the operator
    // typed one for q101 earlier. That string must not unblock this export.
    const owner: RankingOwner = { ...q101, queryId: "q140", queryType: "qa" };
    assert.match(
      exportBlockedReason(
        gate({ owner, formQueryId: "q140", formQueryType: "qa", ownerAnswer: "" }),
      ),
      /empty answer/,
    );
    assert.equal(
      exportBlockedReason(
        gate({
          owner,
          formQueryId: "q140",
          formQueryType: "qa",
          ownerAnswer: "hai người",
        }),
      ),
      "",
    );
  });

  // -- coverage cannot be demanded without something to measure ------------- //

  it("refuses complete coverage with no manifest to measure it against", () => {
    for (const path of ["", "   "]) {
      assert.match(exportBlockedReason(gate({ manifestPath: path })), /coverage needs a manifest/);
      assert.match(manifestBlockedReason(true, path), /coverage needs a manifest/);
    }
  });

  it("allows a deliberate partial pack once the tick is off", () => {
    assert.equal(exportBlockedReason(gate({ manifestPath: "", requireComplete: false })), "");
    assert.equal(manifestBlockedReason(false, ""), "");
  });

  it("reports identity problems before the manifest one", () => {
    // Both are wrong; the operator should hear about the ranking first, because
    // fixing the manifest would leave a q105-labelled export of q101's work.
    assert.match(
      exportBlockedReason(gate({ stale: true, formQueryId: "q105", manifestPath: "" })),
      /belongs to q101/,
    );
  });
});

describe("English that the machine wrote", () => {
  it("is not stale while it matches the Vietnamese it came from", () => {
    assert.equal(isStaleAutoEnglish("một người dẫn chương trình", "một người dẫn chương trình"), false);
    assert.equal(
      englishToSend("a news anchor", "một người dẫn chương trình", "  một người dẫn chương trình  "),
      "a news anchor",
    );
  });

  it("is dropped once the Vietnamese has moved on", () => {
    assert.equal(isStaleAutoEnglish("cảnh biển", "cảnh núi"), true);
    assert.equal(englishToSend("a sea view", "cảnh biển", "cảnh núi"), "");
  });

  it("is never dropped when a human typed it", () => {
    // autoEnFor === null means "typed": the operator's English outlives any
    // edit to the Vietnamese, which is the whole point of the box.
    assert.equal(isStaleAutoEnglish(null, "bất kỳ điều gì"), false);
    assert.equal(englishToSend("my own english", null, "khác hẳn"), "my own english");
  });
});
