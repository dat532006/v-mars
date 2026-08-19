/**
 * FE-1 — the Search gate.
 *
 * `AicOperatorApp.runSearch` calls `ranking.load(...)` with nothing in front of
 * it, so Search replaces the list unconditionally. That is fine when the list
 * came from Search. It is not fine when the list came from the CLI run that
 * will be scored: one keystroke swaps the submitted ranking for a different one
 * and nothing on screen says so.
 *
 * These are the rules the component may only render. Nothing here touches the
 * DOM, which is the point — the gate is provable and the button is not.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  canRunSearch,
  discardPinned,
  isPinned,
  searchBlockedReason,
  shortSha,
  type PinnedSource,
} from "../pinnedSource.ts";

const SHA = "5b028211c4e0a4b7d3f19c8a77e2b6104fd3a9c05e8b1477aa20d6f39c1b0e42";

function source(overrides: Partial<PinnedSource> = {}): PinnedSource {
  return {
    sourceSha256: SHA,
    sourcePath: "runs/r1_final_rehearsal/reviewed_FINAL.csv",
    queryLayout: "standalone",
    pinnedAt: "2026-08-19T21:00:00.000Z",
    ...overrides,
  };
}

describe("pinned mode — the one gate that protects the CLI ranking", () => {
  it("lets Search run when nothing is pinned", () => {
    assert.equal(isPinned(null), false);
    assert.equal(canRunSearch(null), true);
    assert.equal(searchBlockedReason(null), "");
    assert.equal(canRunSearch(undefined), true);
  });

  it("blocks Search hard while a CLI ranking is pinned", () => {
    const pinned = source();
    assert.equal(isPinned(pinned), true);
    assert.equal(canRunSearch(pinned), false);
    assert.notEqual(searchBlockedReason(pinned), "");
  });

  it("names the file, the hash and the way out", () => {
    const reason = searchBlockedReason(source());
    assert.match(reason, /reviewed_FINAL\.csv/);
    assert.match(reason, /5b028211c4e0/);
    assert.match(reason, /Discard pinned ranking/);
  });

  it("lets Search run again after an explicit discard", () => {
    assert.equal(canRunSearch(discardPinned()), true);
  });

  it("treats a source with no hash as not pinned — a pin with no identity is none", () => {
    assert.equal(isPinned(source({ sourceSha256: "" })), false);
    assert.equal(canRunSearch(source({ sourceSha256: "" })), true);
  });

  it("shows twelve characters of hash — enough to match the CLI's own output by eye", () => {
    assert.equal(shortSha(SHA), "5b028211c4e0");
    assert.equal(shortSha(SHA).length, 12);
    assert.equal(shortSha(""), "");
  });
});
