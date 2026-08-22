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
 * Plus the coverage gate, in two rounds: ticking "require complete coverage"
 * with an empty manifest box used to be accepted and silently measured nothing
 * (R3-01), and then measuring against *any* manifest counted as coverage, so a
 * one-query pack passed against a one-query debug manifest (R4-01).
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  OFFICIAL_MANIFEST,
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
    manifestPath: OFFICIAL_MANIFEST,
    debugExport: false,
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

  it("reports identity problems before the manifest one", () => {
    // Both are wrong; the operator should hear about the ranking first, because
    // fixing the manifest would leave a q105-labelled export of q101's work.
    assert.match(
      exportBlockedReason(gate({ stale: true, formQueryId: "q105", manifestPath: "" })),
      /belongs to q101/,
    );
  });

  // -- and it has to be *the* manifest (R4-01) ------------------------------ //

  it("refuses a manifest that is not the official one", () => {
    // Review case B at the UI boundary: this manifest would be perfectly
    // covered by a one-query pack, which is exactly why it cannot be the ruler.
    const reason = exportBlockedReason(gate({ manifestPath: "runs/debug_one.jsonl" }));
    assert.match(reason, /must be measured against data\/eval\/query_manifest_btc\.jsonl/);
    assert.match(reason, /runs\/debug_one\.jsonl/);
    assert.match(reason, /debug export/);
  });

  it("does not let unticking complete coverage rescue a debug manifest", () => {
    // Review case D: `require_complete` was never what stood between a small
    // manifest and an upload-ready verdict.
    assert.match(
      exportBlockedReason(gate({ manifestPath: "runs/debug_one.jsonl", requireComplete: false })),
      /must be measured against/,
    );
    assert.match(manifestBlockedReason(false, "runs/debug_one.jsonl"), /must be measured against/);
  });

  it("refuses an empty manifest box even with the coverage tick off", () => {
    // Before R4-01 this combination was the documented "deliberate partial
    // pack" path. It is still available — it just has to say it is a debug
    // export, because nothing else distinguishes it from a real submission.
    assert.match(
      exportBlockedReason(gate({ manifestPath: "", requireComplete: false })),
      /manifest box is empty/,
    );
    assert.equal(
      exportBlockedReason(gate({ manifestPath: "", requireComplete: false, debugExport: true })),
      "",
    );
  });

  it("keeps demanding a manifest when complete coverage is ticked, debug or not", () => {
    // Server case E: `require_complete` with nothing to measure against is a
    // contradiction, and calling the export a debug one does not resolve it —
    // the tick still claims a coverage check that cannot happen.
    assert.match(
      exportBlockedReason(gate({ manifestPath: "", debugExport: true })),
      /coverage needs a manifest/,
    );
  });

  it("allows any manifest once the export is declared a debug one", () => {
    assert.equal(
      exportBlockedReason(gate({ manifestPath: "runs/debug_one.jsonl", debugExport: true })),
      "",
    );
    assert.equal(manifestBlockedReason(true, "runs/debug_one.jsonl", true), "");
  });

  it("reads ./ and backslash spellings as the same official path", () => {
    // The operator types this box by hand. A Windows paste that blocks export
    // would teach them to tick "debug export" to get on with the evening.
    for (const spelling of [
      OFFICIAL_MANIFEST,
      `./${OFFICIAL_MANIFEST}`,
      OFFICIAL_MANIFEST.replace(/\//g, "\\"),
      `  ${OFFICIAL_MANIFEST}  `,
    ]) {
      assert.equal(manifestBlockedReason(true, spelling), "", spelling);
    }
  });

  // R5-02: before GET /api/aic/config existed, OFFICIAL_MANIFEST was the
  // *only* value this file could compare against — a competition-day
  // AIC_OFFICIAL_MANIFEST override had no way to reach the frontend. These
  // pin the override path so a future change can't quietly drop the
  // parameter and fall back to the compiled-in constant unconditionally.

  it("blocks against the server-reported manifest, not the compiled default", () => {
    const serverManifest = "data/eval/synthetic_query_manifest_qa_trake.jsonl";
    // The box holds the server's current value — allowed.
    assert.equal(manifestBlockedReason(true, serverManifest, false, serverManifest), "");
    // The box still holds the compiled default, but the server has moved on —
    // blocked, and against *that* value, not the stale compiled one.
    assert.match(
      manifestBlockedReason(true, OFFICIAL_MANIFEST, false, serverManifest),
      /coverage must be measured against/,
    );
  });

  it("falls back to OFFICIAL_MANIFEST when no server value is given", () => {
    // The default-parameter contract every existing call site (and every
    // test above) relies on.
    assert.equal(
      manifestBlockedReason(true, OFFICIAL_MANIFEST, false),
      manifestBlockedReason(true, OFFICIAL_MANIFEST, false, OFFICIAL_MANIFEST),
    );
  });

  it("exportBlockedReason threads officialManifest through to the manifest check", () => {
    const serverManifest = "data/eval/synthetic_query_manifest_qa_trake.jsonl";
    assert.equal(
      exportBlockedReason(gate({ manifestPath: serverManifest, officialManifest: serverManifest })),
      "",
    );
    assert.match(
      exportBlockedReason(gate({ manifestPath: OFFICIAL_MANIFEST, officialManifest: serverManifest })),
      /coverage must be measured against/,
    );
  });

  it("normalises the officialManifest side too (./ and backslash spellings)", () => {
    const serverManifest = "data/eval/synthetic_query_manifest_qa_trake.jsonl";
    for (const spelling of [
      serverManifest,
      `./${serverManifest}`,
      serverManifest.replace(/\//g, "\\"),
    ]) {
      assert.equal(manifestBlockedReason(true, serverManifest, false, spelling), "", spelling);
    }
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

/**
 * Phase 3a — a duplicate slot is a property of the *list*, so it is reported
 * before anything about answers or manifests, which are properties of the
 * submission built around it. The rule and its wording live in `collision.ts`;
 * what is checked here is that the gate consults it, and where in the order.
 */
describe("the collision block", () => {
  const collision = "2 slot(s) answer with a frame another rank already answers with";

  it("is silent for an ordinary search — nothing from /search can collide", () => {
    assert.equal(exportBlockedReason(gate()), "");
    assert.equal(exportBlockedReason(gate({ collisionBlocked: "" })), "");
  });

  it("blocks export while a collision is unresolved", () => {
    assert.equal(exportBlockedReason(gate({ collisionBlocked: collision })), collision);
  });

  it("is reported before a missing Q&A answer", () => {
    const reason = exportBlockedReason(
      gate({
        owner: { ...q101, queryType: "qa" },
        formQueryType: "qa",
        ownerAnswer: "   ",
        collisionBlocked: collision,
      }),
    );
    assert.equal(reason, collision);
  });

  it("is reported before the manifest complaint", () => {
    const reason = exportBlockedReason(
      gate({ manifestPath: "data/eval/tiny.jsonl", collisionBlocked: collision }),
    );
    assert.equal(reason, collision);
  });

  it("comes after the identity checks — a stale list is the bigger problem", () => {
    const reason = exportBlockedReason(
      gate({ stale: true, formQueryId: "q105", collisionBlocked: collision }),
    );
    assert.match(reason, /belongs to q101/);
  });
});
