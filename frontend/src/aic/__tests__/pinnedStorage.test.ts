/**
 * FE-8 — a pinned review has to survive a reload exactly, or not at all.
 *
 * The state at risk is the most expensive on the screen: machine frames that
 * only a pin can produce, and approvals that only a person can. Half of it is
 * worse than none — a review whose machine frames are gone still renders, still
 * exports, and quietly claims the engine said whatever the last human action
 * left behind.
 *
 * So the reader here rejects; it never repairs and never migrates. The legacy
 * v2 blob lives under a different key entirely (`vmars.aic.ranking.*`), which
 * is the real isolation — these tests check that the version and shape gates
 * hold even for a payload that somehow lands under the pinned key anyway.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  PINNED_STORAGE_PREFIX,
  PINNED_STORAGE_VERSION,
  clearPinnedReview,
  pinnedKeyFor,
  readPinnedReview,
  writePinnedReview,
  type PinnedStore,
} from "../pinnedStorage.ts";
import { RANKING_STORAGE_VERSION, storageKeyFor } from "../rankingStorage.ts";
import { approveGroupFrame, loadMachineSlots } from "../reviewFrame.ts";
import type { PinnedSource } from "../pinnedSource.ts";
import type { AicResultItem, OperatorSlot } from "../types.ts";

class MemoryStore implements PinnedStore {
  readonly items = new Map<string, string>();
  getItem(key: string): string | null {
    return this.items.get(key) ?? null;
  }
  setItem(key: string, value: string): void {
    this.items.set(key, value);
  }
  removeItem(key: string): void {
    this.items.delete(key);
  }
}

class FullStore extends MemoryStore {
  override setItem(): void {
    throw new Error("QuotaExceededError");
  }
}

class BrokenStore extends MemoryStore {
  override getItem(): string {
    throw new Error("storage disabled");
  }
}

const SOURCE: PinnedSource = {
  sourceSha256: "5b028211c4e0a4b7d3f19c8a77e2b6104fd3a9c05e8b1477aa20d6f39c1b0e42",
  sourcePath: "runs/r1_final_rehearsal/reviewed_FINAL.csv",
  queryLayout: "standalone",
  pinnedAt: "2026-08-19T21:00:00.000Z",
};

function result(rank: number, frameId: number): AicResultItem {
  return {
    rank,
    video_id: "L30_V017",
    frame_id: frameId,
    frame_ids: [frameId],
    score: 1,
    arms: ["arm1"],
    arm_ranks: { arm1: 0 },
    n: 120,
    pts_time: 119.44,
    shot_id: 31,
    title: "",
    youtube_url: "",
    thumbnail_url: "",
    keyframe_path: "Keyframes/L30_V017/120.jpg",
    keyframe_url: "/api/aic/keyframe/L30_V017/120",
    keyframe_available: true,
  };
}

/** A q8-shaped review with a suggestion, an approval and a group id on it. */
function review(): OperatorSlot[] {
  let slots = loadMachineSlots([result(1, 2986), result(2, 3010)]);
  slots = slots.map((slot) => ({
    ...slot,
    centerSuggestedFrameId: 3010,
    collisionGroupId: "G001",
  }));
  return approveGroupFrame(slots, 1, 2986);
}

function save(store: PinnedStore, slots = review()): boolean {
  return writePinnedReview(store, {
    queryId: "q8",
    queryType: "kis",
    snapshotId: "abc123def456-0011223344556677889a",
    source: SOURCE,
    slots,
  });
}

describe("a pinned review survives a reload", () => {
  it("brings back the source hash, the machine frames and the approvals", () => {
    const store = new MemoryStore();
    assert.equal(save(store), true);

    const restored = readPinnedReview(store, "q8");
    assert.ok(restored);
    assert.equal(restored.version, PINNED_STORAGE_VERSION);
    assert.equal(restored.queryId, "q8");
    assert.equal(restored.queryType, "kis");
    assert.equal(restored.snapshotId, "abc123def456-0011223344556677889a");
    assert.equal(restored.source.sourceSha256, SOURCE.sourceSha256);
    assert.equal(restored.source.sourcePath, SOURCE.sourcePath);
    assert.equal(restored.source.queryLayout, "standalone");

    assert.deepEqual(restored.slots.map((s) => s.machine?.frameId), [2986, 3010]);
    assert.deepEqual(restored.slots.map((s) => s.centerSuggestedFrameId), [3010, 3010]);
    assert.deepEqual(restored.slots.map((s) => s.approvedFrameId), [null, 2986]);
    assert.deepEqual(restored.slots.map((s) => s.approvalSource), [
      null,
      "group_reassignment",
    ]);
    assert.deepEqual(restored.slots.map((s) => s.collisionGroupId), ["G001", "G001"]);
    assert.deepEqual(restored.slots.map((s) => s.frame_id), [2986, 2986]);
  });

  it("round-trips byte-for-byte through JSON", () => {
    const store = new MemoryStore();
    const slots = review();
    save(store, slots);
    const restored = readPinnedReview(store, "q8");
    assert.deepEqual(restored?.slots, JSON.parse(JSON.stringify(slots)));
  });

  it("writes under its own namespace, away from the legacy key", () => {
    const store = new MemoryStore();
    save(store);
    assert.equal(pinnedKeyFor("q8"), `${PINNED_STORAGE_PREFIX}q8`);
    assert.ok(store.items.has("vmars.aic.pinned.v3.q8"));
    assert.equal(store.items.has(storageKeyFor("q8")), false);
  });

  it("clears", () => {
    const store = new MemoryStore();
    save(store);
    clearPinnedReview(store, "q8");
    assert.equal(readPinnedReview(store, "q8"), null);
  });
});

describe("what it refuses, rather than repairs", () => {
  it("refuses a legacy v2 blob — it has no machine frames to review against", () => {
    const store = new MemoryStore();
    // Exactly what `writeSavedRanking` produces, parked under the pinned key.
    store.setItem(
      pinnedKeyFor("q8"),
      JSON.stringify({
        version: RANKING_STORAGE_VERSION,
        queryId: "q8",
        queryType: "kis",
        snapshotId: "abc123def456-0011223344556677889a",
        slots: [{ ...result(1, 2986), originalRank: 1, removed: false }],
      }),
    );
    assert.equal(readPinnedReview(store, "q8"), null);
  });

  it("refuses a v3 payload whose slots lost their machine record", () => {
    const store = new MemoryStore();
    save(store);
    const payload = JSON.parse(store.getItem(pinnedKeyFor("q8")) as string);
    delete payload.slots[0].machine;
    store.setItem(pinnedKeyFor("q8"), JSON.stringify(payload));
    assert.equal(readPinnedReview(store, "q8"), null);
  });

  it("refuses a payload recorded for a different query", () => {
    const store = new MemoryStore();
    save(store);
    store.setItem(pinnedKeyFor("q9"), store.getItem(pinnedKeyFor("q8")) as string);
    assert.equal(readPinnedReview(store, "q9"), null);
  });

  it("refuses a payload with no source hash — a pin with no identity is none", () => {
    const store = new MemoryStore();
    save(store);
    const payload = JSON.parse(store.getItem(pinnedKeyFor("q8")) as string);
    payload.source.sourceSha256 = "";
    store.setItem(pinnedKeyFor("q8"), JSON.stringify(payload));
    assert.equal(readPinnedReview(store, "q8"), null);
  });

  it("refuses a payload with no source at all", () => {
    const store = new MemoryStore();
    save(store);
    const payload = JSON.parse(store.getItem(pinnedKeyFor("q8")) as string);
    delete payload.source;
    store.setItem(pinnedKeyFor("q8"), JSON.stringify(payload));
    assert.equal(readPinnedReview(store, "q8"), null);
  });

  it("refuses an unknown version rather than guessing at it", () => {
    const store = new MemoryStore();
    save(store);
    const payload = JSON.parse(store.getItem(pinnedKeyFor("q8")) as string);
    payload.version = 4;
    store.setItem(pinnedKeyFor("q8"), JSON.stringify(payload));
    assert.equal(readPinnedReview(store, "q8"), null);
  });

  it("refuses junk, an array, and an empty slot list", () => {
    const store = new MemoryStore();
    store.setItem(pinnedKeyFor("q8"), "not json");
    assert.equal(readPinnedReview(store, "q8"), null);
    store.setItem(pinnedKeyFor("q8"), "[]");
    assert.equal(readPinnedReview(store, "q8"), null);
    assert.equal(save(store, []), false);
  });

  it("refuses to write a review with no owner", () => {
    const store = new MemoryStore();
    assert.equal(
      writePinnedReview(store, {
        queryId: "",
        queryType: "kis",
        snapshotId: "abc",
        source: SOURCE,
        slots: review(),
      }),
      false,
    );
    assert.equal(
      writePinnedReview(store, {
        queryId: "q8",
        queryType: "kis",
        snapshotId: "",
        source: SOURCE,
        slots: review(),
      }),
      false,
    );
  });
});

describe("a storage that will not cooperate", () => {
  it("reports a refused write instead of looking saved", () => {
    assert.equal(save(new FullStore()), false);
  });

  it("survives a read that throws", () => {
    assert.equal(readPinnedReview(new BrokenStore(), "q8"), null);
  });

  it("is a different version number from the legacy scheme", () => {
    assert.notEqual(PINNED_STORAGE_VERSION, RANKING_STORAGE_VERSION);
    assert.equal(PINNED_STORAGE_VERSION, 3);
  });
});
