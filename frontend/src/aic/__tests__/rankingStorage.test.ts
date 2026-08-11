/**
 * R01 regression: cross-query contamination of the reviewed order.
 *
 * Run with the Node test runner (no extra dependency — Node strips the types):
 *     npm --prefix frontend run test
 *
 * The bug these pin down: `useOperatorRanking` used to derive its localStorage
 * key from the *live* query id box and list it as an effect dependency, so
 * typing `q105` while q104's reordered list was dirty wrote q104's slots under
 * `vmars.aic.ranking.q105`. Every write now keys off the owner recorded with
 * the slots.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  RANKING_STORAGE_VERSION,
  clearSavedRanking,
  ownerMatches,
  readSavedRanking,
  storageKeyFor,
  writeSavedRanking,
  type RankingOwner,
  type RankingStore,
} from "../rankingStorage.ts";
import type { OperatorSlot } from "../types.ts";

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

function slot(videoId: string, frameId: number, rank: number): OperatorSlot {
  return {
    rank,
    video_id: videoId,
    frame_id: frameId,
    frame_ids: [frameId],
    score: 1 / rank,
    arms: ["arm1"],
    arm_ranks: { arm1: rank - 1 },
    n: rank,
    pts_time: rank,
    shot_id: 0,
    title: "",
    youtube_url: "",
    thumbnail_url: "",
    keyframe_path: "",
    keyframe_url: "",
    keyframe_available: false,
    originalRank: rank,
    removed: false,
  };
}

const q104Owner: RankingOwner = {
  queryId: "q104",
  queryType: "kis",
  snapshotId: "aaaaaaaaaaaa-bbbbbbbbbbbbbbbbbbbb",
};
const q104Slots = [slot("L01_V001", 10, 1), slot("L01_V002", 20, 2), slot("L01_V003", 30, 3)];

describe("cross-query isolation", () => {
  it("writes under the owner's query id, never the one on screen", () => {
    const store = new MemoryStore();
    // The R01 sequence: q104 is reviewed, then the operator types q105.
    writeSavedRanking(store, q104Owner, q104Slots);

    assert.equal(store.getItem(storageKeyFor("q105")), null);
    assert.notEqual(store.getItem(storageKeyFor("q104")), null);
    assert.deepEqual([...store.items.keys()], [storageKeyFor("q104")]);
  });

  it("refuses to serve one query's saved order to another query", () => {
    const store = new MemoryStore();
    writeSavedRanking(store, q104Owner, q104Slots);
    // Hand-planted contamination: q104's payload sitting under q105's key.
    store.setItem(storageKeyFor("q105"), store.getItem(storageKeyFor("q104")) as string);

    assert.equal(readSavedRanking(store, "q105"), null);
    assert.equal(readSavedRanking(store, "q104")?.slots.length, 3);
  });

  it("round-trips the reviewed order for its own query", () => {
    const store = new MemoryStore();
    const reordered = [q104Slots[2], q104Slots[0], q104Slots[1]];
    assert.equal(writeSavedRanking(store, q104Owner, reordered), true);

    const saved = readSavedRanking(store, "q104");
    assert.equal(saved?.version, RANKING_STORAGE_VERSION);
    assert.equal(saved?.snapshotId, q104Owner.snapshotId);
    assert.deepEqual(
      saved?.slots.map((s) => s.frame_id),
      [30, 10, 20],
    );
  });

  it("keeps two reviewed queries independent", () => {
    const store = new MemoryStore();
    const q105Owner: RankingOwner = {
      queryId: "q105",
      queryType: "kis",
      snapshotId: "cccccccccccc-dddddddddddddddddddd",
    };
    writeSavedRanking(store, q104Owner, q104Slots);
    writeSavedRanking(store, q105Owner, [slot("L23_V007", 2348, 1)]);

    assert.deepEqual(
      readSavedRanking(store, "q104")?.slots.map((s) => s.video_id),
      ["L01_V001", "L01_V002", "L01_V003"],
    );
    assert.deepEqual(
      readSavedRanking(store, "q105")?.slots.map((s) => s.video_id),
      ["L23_V007"],
    );
  });

  it("clears only the owner's entry", () => {
    const store = new MemoryStore();
    writeSavedRanking(store, q104Owner, q104Slots);
    writeSavedRanking(
      store,
      { queryId: "q105", queryType: "kis", snapshotId: "cccccccccccc-dddddddddddddddddddd" },
      [slot("L23_V007", 2348, 1)],
    );
    clearSavedRanking(store, "q104");

    assert.equal(readSavedRanking(store, "q104"), null);
    assert.notEqual(readSavedRanking(store, "q105"), null);
  });
});

describe("payload validation", () => {
  it("rejects the pre-fix v1 blob (a bare slot array proves no identity)", () => {
    const store = new MemoryStore();
    store.setItem(storageKeyFor("q104"), JSON.stringify(q104Slots));
    assert.equal(readSavedRanking(store, "q104"), null);
  });

  it("rejects a payload whose recorded query id disagrees with the key", () => {
    const store = new MemoryStore();
    store.setItem(
      storageKeyFor("q105"),
      JSON.stringify({ ...q104Owner, version: RANKING_STORAGE_VERSION, slots: q104Slots }),
    );
    assert.equal(readSavedRanking(store, "q105"), null);
  });

  it("rejects unparseable, empty and snapshot-less payloads", () => {
    const store = new MemoryStore();
    store.setItem(storageKeyFor("q104"), "{not json");
    assert.equal(readSavedRanking(store, "q104"), null);

    store.setItem(
      storageKeyFor("q104"),
      JSON.stringify({ ...q104Owner, version: RANKING_STORAGE_VERSION, slots: [] }),
    );
    assert.equal(readSavedRanking(store, "q104"), null);

    store.setItem(
      storageKeyFor("q104"),
      JSON.stringify({ ...q104Owner, snapshotId: "", version: RANKING_STORAGE_VERSION, slots: q104Slots }),
    );
    assert.equal(readSavedRanking(store, "q104"), null);
  });

  it("writes nothing when the owner or the list is incomplete", () => {
    const store = new MemoryStore();
    assert.equal(writeSavedRanking(store, { ...q104Owner, snapshotId: "" }, q104Slots), false);
    assert.equal(writeSavedRanking(store, { ...q104Owner, queryId: "" }, q104Slots), false);
    assert.equal(writeSavedRanking(store, q104Owner, []), false);
    assert.equal(store.items.size, 0);
  });

  it("survives a storage that throws (quota / private mode)", () => {
    const throwing: RankingStore = {
      getItem() {
        throw new Error("denied");
      },
      setItem() {
        throw new Error("quota");
      },
      removeItem() {
        throw new Error("denied");
      },
    };
    assert.equal(writeSavedRanking(throwing, q104Owner, q104Slots), false);
    assert.equal(readSavedRanking(throwing, "q104"), null);
    clearSavedRanking(throwing, "q104");
  });
});

describe("ownerMatches — the export gate the UI reads", () => {
  it("is false for a different query id or type, true for an exact match", () => {
    assert.equal(ownerMatches(q104Owner, "q104", "kis"), true);
    assert.equal(ownerMatches(q104Owner, "q105", "kis"), false);
    assert.equal(ownerMatches(q104Owner, "q104", "qa"), false);
    assert.equal(ownerMatches(null, "q104", "kis"), false);
  });
});
