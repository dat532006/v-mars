/**
 * The pack under construction: every query the operator has finished reviewing.
 *
 * R02: the screen could only ever export the query currently open, so there was
 * no path from "review in the UI" to "one ZIP with all 100 queries" — the only
 * complete pack anyone had ever built came from the CLI, which throws away the
 * human's reordering. (The *API* has always accepted N queries per call; the
 * gap was entirely here.)
 *
 * One entry per query id, each carrying the snapshot it was reviewed under, so
 * "Assemble all" is a single `/export` call whose every entry can prove which
 * search produced it. Pure functions over an injected store, same as
 * `rankingStorage.ts`.
 */

import type { ExportAnswer, ExportQuery } from "./api";
import type { RankingStore } from "./rankingStorage";
import type { AicQueryType } from "./types";

export const REVIEWED_STORAGE_KEY = "vmars.aic.reviewed";
export const REVIEWED_STORAGE_VERSION = 1;

export interface ReviewedQuery {
  queryId: string;
  queryType: AicQueryType;
  snapshotId: string;
  answers: ExportAnswer[];
  /** ISO timestamp, shown in the pack list so a stale entry is visible. */
  reviewedAt: string;
}

interface ReviewedFile {
  version: number;
  queries: ReviewedQuery[];
}

function isReviewedQuery(value: unknown): value is ReviewedQuery {
  if (value === null || typeof value !== "object") return false;
  const q = value as Partial<ReviewedQuery>;
  return (
    typeof q.queryId === "string" &&
    q.queryId !== "" &&
    (q.queryType === "kis" || q.queryType === "qa" || q.queryType === "trake") &&
    typeof q.snapshotId === "string" &&
    q.snapshotId !== "" &&
    Array.isArray(q.answers) &&
    q.answers.length > 0
  );
}

/** Every reviewed query, ordered by query id the way the manifest is. */
export function readReviewed(store: RankingStore): ReviewedQuery[] {
  let raw: string | null;
  try {
    raw = store.getItem(REVIEWED_STORAGE_KEY);
  } catch {
    return [];
  }
  if (!raw) return [];
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return [];
  }
  if (parsed === null || typeof parsed !== "object") return [];
  const file = parsed as Partial<ReviewedFile>;
  if (file.version !== REVIEWED_STORAGE_VERSION || !Array.isArray(file.queries)) return [];
  return file.queries.filter(isReviewedQuery);
}

function writeAll(store: RankingStore, queries: ReviewedQuery[]): boolean {
  const file: ReviewedFile = { version: REVIEWED_STORAGE_VERSION, queries };
  try {
    store.setItem(REVIEWED_STORAGE_KEY, JSON.stringify(file));
    return true;
  } catch {
    return false;
  }
}

/**
 * Outcome of a pack mutation.
 *
 * `persisted` exists because these functions used to return only the new list
 * and drop `writeAll`'s result: in a private window, or with the quota full,
 * the chip appeared, the operator moved on, and the reviewed work was gone on
 * the next reload. An in-memory-only pack is a usable fallback; an in-memory
 * pack that looks saved is not.
 */
export interface ReviewedWrite {
  queries: ReviewedQuery[];
  persisted: boolean;
}

/**
 * Add or replace one query's reviewed answers. Replacing is the common case:
 * an operator who comes back to a query after seeing a better candidate must
 * end up with one entry, not two.
 */
export function putReviewed(store: RankingStore, entry: ReviewedQuery): ReviewedWrite {
  if (!isReviewedQuery(entry)) return { queries: readReviewed(store), persisted: false };
  const others = readReviewed(store).filter((q) => q.queryId !== entry.queryId);
  const next = [...others, entry].sort((a, b) => a.queryId.localeCompare(b.queryId, "en"));
  return { queries: next, persisted: writeAll(store, next) };
}

export function removeReviewed(store: RankingStore, queryId: string): ReviewedWrite {
  const next = readReviewed(store).filter((q) => q.queryId !== queryId);
  return { queries: next, persisted: writeAll(store, next) };
}

export function clearReviewed(store: RankingStore): void {
  try {
    store.removeItem(REVIEWED_STORAGE_KEY);
  } catch {
    /* ignore */
  }
}

/** The `/export` payload for the whole pack, in query id order. */
export function toExportQueries(queries: ReviewedQuery[]): ExportQuery[] {
  return queries.map((q) => ({
    query_id: q.queryId,
    type: q.queryType,
    snapshot_id: q.snapshotId,
    answers: q.answers,
  }));
}
