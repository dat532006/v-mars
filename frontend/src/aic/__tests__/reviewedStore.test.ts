/**
 * R02 regression: the pack under construction.
 *
 * The screen could only export the query currently open, so an evening of
 * reviewing could not become one 100-query ZIP. These pin the store behind
 * "add to pack" / "Assemble all": one entry per query, re-review replaces
 * rather than duplicates, and the whole thing survives a reload.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import type { RankingStore } from "../rankingStorage.ts";
import {
  REVIEWED_STORAGE_KEY,
  clearReviewed,
  putReviewed,
  readReviewed,
  removeReviewed,
  toExportQueries,
  type ReviewedQuery,
} from "../reviewedStore.ts";

class MemoryStore implements RankingStore {
  readonly items = new Map<string, string>();
  getItem(key: string): string | null {
    return this.items.has(key) ? (this.items.get(key) as string) : null;
  }
  setItem(key: string, value: string): void {
    this.items.set(key, value);
  }
  removeItem(key: string): void {
    this.items.delete(key);
  }
}

function entry(queryId: string, slots = 2, queryType: ReviewedQuery["queryType"] = "kis"): ReviewedQuery {
  return {
    queryId,
    queryType,
    snapshotId: `${queryId}-snapshot-0000000000`,
    answers: Array.from({ length: slots }, (_, i) => ({
      video_id: "L01_V001",
      frame_id: (i + 1) * 10,
      answer_text: queryType === "qa" ? "mau xanh" : "",
    })),
    reviewedAt: "2026-08-10T00:00:00.000Z",
  };
}

describe("the pack under construction", () => {
  it("keeps one entry per query and orders them like the manifest", () => {
    const store = new MemoryStore();
    putReviewed(store, entry("q103"));
    putReviewed(store, entry("q101"));
    putReviewed(store, entry("q102"));

    assert.deepEqual(
      readReviewed(store).map((q) => q.queryId),
      ["q101", "q102", "q103"],
    );
  });

  it("replaces a re-reviewed query instead of duplicating it", () => {
    const store = new MemoryStore();
    putReviewed(store, entry("q101", 2));
    const after = putReviewed(store, entry("q101", 7));

    assert.equal(after.queries.length, 1);
    assert.equal(after.queries[0].answers.length, 7);
    assert.equal(after.persisted, true);
  });

  it("survives a reload — a second reader sees the same pack", () => {
    const store = new MemoryStore();
    putReviewed(store, entry("q101"));
    putReviewed(store, entry("q140", 3, "qa"));

    const reloaded = readReviewed(store);
    assert.equal(reloaded.length, 2);
    assert.equal(reloaded[1].queryType, "qa");
    assert.equal(reloaded[1].answers[0].answer_text, "mau xanh");
  });

  it("drops one query without touching the others", () => {
    const store = new MemoryStore();
    putReviewed(store, entry("q101"));
    putReviewed(store, entry("q102"));

    assert.deepEqual(
      removeReviewed(store, "q101").queries.map((q) => q.queryId),
      ["q102"],
    );
  });

  it("reports a write that localStorage refused instead of looking saved", () => {
    // Private mode / quota exceeded. The pack still works in memory for this
    // tab; what must not happen is the chip appearing as if it were durable.
    class FullStore extends MemoryStore {
      override setItem(): void {
        throw new DOMException("quota exceeded", "QuotaExceededError");
      }
    }
    const store = new FullStore();
    const written = putReviewed(store, entry("q101"));

    assert.equal(written.persisted, false);
    assert.equal(written.queries.length, 1, "the caller still gets a usable pack");
    assert.deepEqual(readReviewed(store), [], "but nothing reached storage");
  });

  it("builds an /export payload that carries every snapshot", () => {
    const store = new MemoryStore();
    putReviewed(store, entry("q101"));
    putReviewed(store, entry("q140", 1, "qa"));

    const payload = toExportQueries(readReviewed(store));
    assert.deepEqual(
      payload.map((q) => [q.query_id, q.type, q.snapshot_id]),
      [
        ["q101", "kis", "q101-snapshot-0000000000"],
        ["q140", "qa", "q140-snapshot-0000000000"],
      ],
    );
    assert.equal(payload[0].answers.length, 2);
  });

  it("refuses entries that cannot prove their identity", () => {
    const store = new MemoryStore();
    putReviewed(store, { ...entry("q101"), snapshotId: "" });
    putReviewed(store, { ...entry("q102"), answers: [] });
    putReviewed(store, { ...entry(""), queryId: "" });

    assert.deepEqual(readReviewed(store), []);
  });

  it("ignores a corrupt or wrong-version file rather than exporting junk", () => {
    const store = new MemoryStore();
    store.setItem(REVIEWED_STORAGE_KEY, "{not json");
    assert.deepEqual(readReviewed(store), []);

    store.setItem(REVIEWED_STORAGE_KEY, JSON.stringify({ version: 99, queries: [entry("q101")] }));
    assert.deepEqual(readReviewed(store), []);

    // A file with one good and one broken entry keeps the good one.
    store.setItem(
      REVIEWED_STORAGE_KEY,
      JSON.stringify({ version: 1, queries: [entry("q101"), { queryId: "q102" }] }),
    );
    assert.deepEqual(
      readReviewed(store).map((q) => q.queryId),
      ["q101"],
    );
  });

  it("clears the whole pack", () => {
    const store = new MemoryStore();
    putReviewed(store, entry("q101"));
    clearReviewed(store);
    assert.deepEqual(readReviewed(store), []);
  });
});
