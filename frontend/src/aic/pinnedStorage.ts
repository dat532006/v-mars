/**
 * Persistence for a pinned review — its own key namespace, deliberately.
 *
 * The plan's first sketch bumped `RANKING_STORAGE_VERSION` 2 → 3 in
 * `rankingStorage.ts`. That is the single most dangerous edit available here:
 * it is the one change with no "don't pass the flag" off switch, it makes every
 * blob the ordinary review path already wrote unreadable the moment the app
 * loads, and it puts the rollback for a *frontend experiment* inside the file
 * the working Round 1 screen depends on.
 *
 * A separate namespace buys the same guarantee for a smaller price:
 *
 *     legacy   vmars.aic.ranking.<query_id>        version 2, untouched
 *     pinned   vmars.aic.pinned.v3.<query_id>      version 3, this file
 *
 * A v2 blob can therefore never be served as a pinned review — not because a
 * version check catches it, but because it is not under the key that is read.
 * The version check is here anyway, along with a check that every slot carries
 * a `machine` record, so that a hand-edited or half-written payload is refused
 * rather than restored as a review whose machine frames are gone. Nothing is
 * ever migrated: a payload that cannot prove what it is gets ignored, and the
 * operator pins again, which costs seconds and is honest.
 */

import type { PinnedSource } from "./pinnedSource";
import type { AicQueryType, OperatorSlot } from "./types";

export const PINNED_STORAGE_PREFIX = "vmars.aic.pinned.v3.";

/**
 * Bumped past the legacy 2 so that the two schemes can never be confused even
 * if a payload is copied between keys by hand.
 */
export const PINNED_STORAGE_VERSION = 3;

/** The subset of `Storage` used here — `window.localStorage` satisfies it. */
export interface PinnedStore {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

export interface SavedPinnedReview {
  version: number;
  queryId: string;
  queryType: AicQueryType;
  snapshotId: string;
  source: PinnedSource;
  slots: OperatorSlot[];
}

export function pinnedKeyFor(queryId: string): string {
  return PINNED_STORAGE_PREFIX + queryId;
}

function isQueryType(value: unknown): value is AicQueryType {
  return value === "kis" || value === "qa" || value === "trake";
}

function isPinnedSource(value: unknown): value is PinnedSource {
  if (value === null || typeof value !== "object") return false;
  const source = value as Partial<PinnedSource>;
  return (
    typeof source.sourceSha256 === "string" &&
    source.sourceSha256 !== "" &&
    typeof source.sourcePath === "string" &&
    typeof source.queryLayout === "string"
  );
}

/**
 * Every slot must still know what the engine said.
 *
 * This is the check that makes "no silent migration" real: a payload written by
 * the legacy path has slots with a `frame_id` and no `machine`, so restoring it
 * would produce a review in which the machine frame is whatever the last human
 * action left behind — the exact state the three-value model exists to prevent.
 */
function slotsCarryMachineFrames(slots: unknown): slots is OperatorSlot[] {
  if (!Array.isArray(slots) || slots.length === 0) return false;
  return slots.every((slot) => {
    if (slot === null || typeof slot !== "object") return false;
    const machine = (slot as OperatorSlot).machine;
    return (
      machine != null &&
      typeof machine.frameId === "number" &&
      Array.isArray(machine.frameIds)
    );
  });
}

/**
 * Read the saved pinned review for `queryId`, or null.
 *
 * Rejects — never repairs — a payload of the wrong version, for another query,
 * without a source hash, or whose slots have lost their machine frames.
 */
export function readPinnedReview(
  store: PinnedStore,
  queryId: string,
): SavedPinnedReview | null {
  let raw: string | null;
  try {
    raw = store.getItem(pinnedKeyFor(queryId));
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
  const candidate = parsed as Partial<SavedPinnedReview>;
  if (candidate.version !== PINNED_STORAGE_VERSION) return null;
  if (candidate.queryId !== queryId) return null;
  if (!isQueryType(candidate.queryType)) return null;
  if (typeof candidate.snapshotId !== "string" || candidate.snapshotId === "") return null;
  if (!isPinnedSource(candidate.source)) return null;
  if (!slotsCarryMachineFrames(candidate.slots)) return null;
  return {
    version: PINNED_STORAGE_VERSION,
    queryId,
    queryType: candidate.queryType,
    snapshotId: candidate.snapshotId,
    source: candidate.source,
    slots: candidate.slots,
  };
}

/**
 * Persist a pinned review under its own query id. Returns false when nothing
 * was written — quota, private mode, or a payload with nothing to save.
 */
export function writePinnedReview(
  store: PinnedStore,
  review: Omit<SavedPinnedReview, "version">,
): boolean {
  if (!review.queryId || !review.snapshotId || review.slots.length === 0) return false;
  if (!isPinnedSource(review.source)) return false;
  const payload: SavedPinnedReview = { version: PINNED_STORAGE_VERSION, ...review };
  try {
    store.setItem(pinnedKeyFor(review.queryId), JSON.stringify(payload));
    return true;
  } catch {
    return false;
  }
}

export function clearPinnedReview(store: PinnedStore, queryId: string): void {
  try {
    store.removeItem(pinnedKeyFor(queryId));
  } catch {
    /* ignore */
  }
}
