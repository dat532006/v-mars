/**
 * Persistence for one query's reviewed order — deliberately pure, deliberately
 * outside the React hook.
 *
 * R01: the previous version keyed the persist effect off the *live* query id
 * box, with `storageKey` in the dependency array. Typing `q105` while q104's
 * reordered list was still dirty re-ran the effect and wrote q104's slots under
 * `vmars.aic.ranking.q105`. Every function here therefore keys off the
 * `query_id` recorded **inside** the payload — the query the slots actually came
 * from — never off whatever the form says right now.
 *
 * Pure functions over an injected `RankingStore` so the isolation rules are
 * testable without a DOM (`frontend/src/aic/__tests__/rankingStorage.test.ts`).
 */

import type { AicQueryType, OperatorSlot } from "./types";

export const STORAGE_PREFIX = "vmars.aic.ranking.";

/**
 * Bumped from the implicit v1 (a bare `OperatorSlot[]`), which recorded nothing
 * about which query it belonged to. A v1 blob is unreadable on purpose: it
 * cannot prove its own identity, and that is the whole bug.
 */
export const RANKING_STORAGE_VERSION = 2;

/** The subset of `Storage` used here — `window.localStorage` satisfies it. */
export interface RankingStore {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

/** Which search a list of slots came from. Travels with the slots everywhere. */
export interface RankingOwner {
  queryId: string;
  queryType: AicQueryType;
  snapshotId: string;
}

export interface SavedRanking extends RankingOwner {
  version: number;
  slots: OperatorSlot[];
}

export function storageKeyFor(queryId: string): string {
  return STORAGE_PREFIX + queryId;
}

function isQueryType(value: unknown): value is AicQueryType {
  return value === "kis" || value === "qa" || value === "trake";
}

/** True when a reviewed list may be exported under the query now on screen. */
export function ownerMatches(
  owner: RankingOwner | null,
  queryId: string,
  queryType: AicQueryType,
): boolean {
  if (owner === null) return false;
  return owner.queryId === queryId && owner.queryType === queryType;
}

/**
 * Read the saved order for `queryId`, or null.
 *
 * Rejects a payload whose recorded `query_id` is not the one being asked for,
 * so a mis-keyed write from any source can never be served as this query's
 * work.
 */
export function readSavedRanking(store: RankingStore, queryId: string): SavedRanking | null {
  let raw: string | null;
  try {
    raw = store.getItem(storageKeyFor(queryId));
  } catch {
    return null;
  }
  if (!raw) return null;
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return null;
  }
  if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) return null;
  const candidate = parsed as Partial<SavedRanking>;
  if (candidate.version !== RANKING_STORAGE_VERSION) return null;
  if (candidate.queryId !== queryId) return null;
  if (!isQueryType(candidate.queryType)) return null;
  if (typeof candidate.snapshotId !== "string" || candidate.snapshotId === "") return null;
  if (!Array.isArray(candidate.slots) || candidate.slots.length === 0) return null;
  return {
    version: RANKING_STORAGE_VERSION,
    queryId,
    queryType: candidate.queryType,
    snapshotId: candidate.snapshotId,
    slots: candidate.slots as OperatorSlot[],
  };
}

/**
 * Persist `slots` under the owner's own query id. Returns false when nothing
 * was written.
 */
export function writeSavedRanking(
  store: RankingStore,
  owner: RankingOwner,
  slots: OperatorSlot[],
): boolean {
  if (!owner.queryId || !owner.snapshotId || slots.length === 0) return false;
  const payload: SavedRanking = {
    version: RANKING_STORAGE_VERSION,
    queryId: owner.queryId,
    queryType: owner.queryType,
    snapshotId: owner.snapshotId,
    slots,
  };
  try {
    store.setItem(storageKeyFor(owner.queryId), JSON.stringify(payload));
    return true;
  } catch {
    // Quota or private mode — reordering still works in memory.
    return false;
  }
}

export function clearSavedRanking(store: RankingStore, queryId: string): void {
  try {
    store.removeItem(storageKeyFor(queryId));
  } catch {
    /* ignore */
  }
}
