import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  compactRoundMapQueryId,
  roundMapQueryPresentation,
} from "../roundMapPresentation.ts";
import type { AicQueryType } from "../types.ts";
import type { QueryState } from "../workspaceTypes.ts";

function presentation(
  queryId: string,
  queryType: AicQueryType,
  state: QueryState = "not_searched",
  inPack = false,
) {
  return roundMapQueryPresentation({
    query_id: queryId,
    query_type: queryType,
    state,
    blockers: [],
    in_pack: inPack,
  });
}

describe("Round Map presentation", () => {
  it("formats round query ids generically without mutating the full id", () => {
    assert.equal(compactRoundMapQueryId("query-p2-1-kis"), "P2-01");
    assert.equal(compactRoundMapQueryId("query-r12-108-qa"), "R12-108");
    assert.equal(compactRoundMapQueryId("custom-query"), "custom-query");

    const card = presentation("query-p2-1-kis", "kis");
    assert.equal(card.label, "P2-01");
    assert.match(card.title, /query-p2-1-kis/);
    assert.match(card.ariaLabel, /full query ID query-p2-1-kis/);
  });

  it("keeps every query and exposes KIS, QA, and TRAKE consistently", () => {
    const types: AicQueryType[] = ["kis", "qa", "trake"];
    const cards = Array.from({ length: 30 }, (_, index) => {
      const type = types[index % types.length];
      return presentation(`query-p2-${index + 1}-${type}`, type);
    });

    assert.equal(cards.length, 30);
    assert.equal(new Set(cards.map((card) => card.label)).size, 30);
    assert.deepEqual(
      new Set(cards.map((card) => card.typeLabel)),
      new Set(["KIS", "QA", "TRAKE"]),
    );
    cards.forEach((card, index) => {
      assert.match(card.title, new RegExp(`query-p2-${index + 1}-`));
    });
  });

  it("keeps state and pack semantics discoverable", () => {
    const card = presentation("query-p2-8-trake", "trake", "ready", true);

    assert.equal(card.stateLabel, "READY");
    assert.match(card.title, /READY · IN_PACK/);
    assert.match(card.ariaLabel, /state READY; in pack/);
  });
});
